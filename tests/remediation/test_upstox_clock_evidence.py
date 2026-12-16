"""Manufactured HTTP responses and virtual clocks; no provider credentials or network."""

import base64
import json
import stat
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError

import pytest

from data.live.capture import read_capture, verify_capture
from data.live.reader import line_hash
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper
from markets.lane import DataProvenance
from tools import upstox_clock_evidence as evidence

OPEN = datetime(2026, 12, 14, 3, 45, tzinfo=UTC)
KEY = "NSE_EQ|INE044A01036"
TOKEN = "TEST-ONLY-NOT-A-CREDENTIAL"


class VirtualTime:
    def __init__(self, seconds=61):
        self.ns = seconds * 10**9

    def wall(self):
        return OPEN + timedelta(microseconds=self.ns // 1000)

    def mono(self):
        return self.ns

    def sleep(self, seconds):
        self.ns += round(seconds * 10**9)


def plan(**changes):
    return replace(
        evidence.CapturePlan(KEY, "SUNPHARMA", OPEN, 3, 2, 2, 65536, 1048576, 100000),
        **changes,
    )


def candle(minute=0, close=100):
    return [(OPEN + timedelta(minutes=minute)).isoformat(), 100, max(101, close), 99, close, 10, 0]


def provider(clock, *, rows=None, quote_key=KEY, cas="NORMAL_OPEN"):
    count = 0

    def fetch(route, key, token, timeout, limit):
        nonlocal count
        cycle = count // 3
        count += 1
        assert key == KEY and token == TOKEN
        clock.ns += 100000000
        if route == "MARKET_STATUS":
            data = {
                "exchange": "NSE",
                "status": "NORMAL_OPEN",
                "last_updated": 1797227700000,
                "cas_eligible_status": {"status": cas, "last_updated": 1797227700000},
            }
        elif route == "FULL_QUOTES":
            data = {
                "NSE_EQ:SUNPHARMA": {
                    "instrument_token": quote_key,
                    "timestamp": clock.wall().isoformat(),
                    "last_trade_time": "1797227700000",
                    "depth": {"buy": [], "sell": []},
                }
            }
        else:
            data = {"candles": rows(cycle) if rows else [candle()]}
        return 200, json.dumps({"status": "success", "data": data}).encode()

    return fetch


def retain(tmp_path, *, p=None, clock=None, fetch=None):
    clock = clock or VirtualTime()
    path = tmp_path / "TEST-ONLY-rest.ndjson"
    result = evidence.capture(
        path,
        p or plan(),
        TOKEN,
        permission_sha256="a" * 64,
        fetch=fetch or provider(clock),
        clock=clock.wall,
        monotonic_ns=clock.mono,
        sleep=clock.sleep,
    )
    return path, result


def rewrite(path, change):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    change(rows)
    previous = "GENESIS"
    for row in rows:
        row["prev"] = previous
        row["hash"] = line_hash(previous, row["body"])
        previous = row["hash"]
    path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))


def change_envelope(rows, index, change):
    body = rows[index]["body"]
    payload = json.loads(base64.b64decode(body["payload_b64"]))
    change(payload)
    raw = json.dumps(payload).encode()
    body["payload_b64"] = base64.b64encode(raw).decode()
    body["payload_sha256"] = evidence.hashlib.sha256(raw).hexdigest()


def test_closed_minute_versions_keep_first_availability_and_asof_prefix(tmp_path):
    clock = VirtualTime()
    path, result = retain(
        tmp_path,
        clock=clock,
        fetch=provider(clock, rows=lambda cycle: [candle(close=101 if cycle == 2 else 100)]),
    )
    assert result["status"] == "COMPLETE"
    assert verify_capture(path).ok and len(list(read_capture(path))) == 11
    report = evidence.inspect_capture(path)
    versions = report["observed_closed_minute_versions"]
    assert len(versions) == 2 and [v["revision"] for v in versions] == [0, 1]
    assert versions[0]["first_observed_at"] == (OPEN + timedelta(seconds=61.3)).isoformat()
    assert versions[1]["first_observed_at"] == (OPEN + timedelta(seconds=65.3)).isoformat()
    earlier = evidence.inspect_capture(path, as_of=OPEN + timedelta(seconds=64))
    assert earlier["observed_closed_minute_versions"] == versions[:1]
    assert not report["execution_allowed"] and not report["actual_feed_qualified"]
    assert report["qualified_source_book_times"] == report["qualified_finalized_minutes"] == 0
    assert all(
        v["source_publication_time"] is None
        and not v["source_finalization_established"]
        and v["source_adjustment_status"] == "UNKNOWN"
        for v in versions
    )


def test_future_changes_do_not_change_already_observed_prefix(tmp_path):
    reports = []
    for index, future in enumerate((102, 800)):
        root = tmp_path / str(index)
        root.mkdir()
        clock = VirtualTime()
        path, _ = retain(
            root,
            clock=clock,
            fetch=provider(
                clock,
                rows=lambda cycle, future=future: [candle(close=100 if cycle < 2 else future)],
            ),
        )
        reports.append(evidence.inspect_capture(path, as_of=OPEN + timedelta(seconds=64)))
    for field in (
        "observed_closed_minute_versions",
        "excluded_minute_observations",
        "clock_inventory",
        "responses_in_prefix",
    ):
        # Frame hashes include per-run raw metadata; compare information and clocks.
        if field == "observed_closed_minute_versions":
            for report in reports:
                for item in report[field]:
                    item.pop("raw_frame_sha256")
        assert reports[0][field] == reports[1][field]


@pytest.mark.parametrize("start", [59.7, 59.8, 60])
def test_cross_boundary_request_cannot_close_an_unfinished_minute(tmp_path, start):
    clock = VirtualTime(0)
    clock.ns = round(start * 1e9)
    path, _ = retain(tmp_path, p=plan(cycles=1), clock=clock)
    report = evidence.inspect_capture(path)
    # Candle request begins 0.2s after cycle start. Exactly closed is permitted.
    expected = 1 if start + 0.2 >= 60 else 0
    assert len(report["observed_closed_minute_versions"]) == expected


def test_forming_and_future_minutes_remain_raw_but_unavailable(tmp_path):
    clock = VirtualTime()
    path, _ = retain(
        tmp_path, clock=clock, fetch=provider(clock, rows=lambda cycle: [candle(1), candle(2)])
    )
    report = evidence.inspect_capture(path)
    assert report["observed_closed_minute_versions"] == []
    assert {v["reason"] for v in report["excluded_minute_observations"]} == {
        "INTERVAL_NOT_CLOSED_AT_REQUEST"
    }


def test_afternoon_first_observation_never_backfills_opening_range(tmp_path):
    clock = VirtualTime(3600)
    path, _ = retain(tmp_path, p=plan(cycles=1), clock=clock)
    before = evidence.inspect_capture(path, as_of=OPEN + timedelta(minutes=16))
    assert before["observed_closed_minute_versions"] == []
    version = evidence.inspect_capture(path)["observed_closed_minute_versions"][0]
    assert version["observed_lag_after_close_us"] > 3500 * 1000000


@pytest.mark.parametrize("status", [401, 403, 429, 500, 302])
def test_error_response_bodies_are_never_retained_or_retried(tmp_path, status):
    calls = []

    def fail(*args):
        calls.append(1)
        return status, ("Bearer " + TOKEN).encode()

    path, result = retain(tmp_path, fetch=fail)
    assert len(calls) == 1 and result["status"] == "BLOCKED"
    assert TOKEN.encode() not in path.read_bytes()
    assert evidence.inspect_capture(path)["responses_in_prefix"] == 0


@pytest.mark.parametrize(
    "body",
    [
        {"status": "success", "data": {"access_token": TOKEN}},
        {"status": "success", "data": {"reflected": TOKEN}},
        {"status": "success", "data": {"reflected": "Bearer " + TOKEN}},
    ],
)
def test_even_successful_credential_like_payloads_are_not_persisted(tmp_path, body):
    path, result = retain(tmp_path, fetch=lambda *args: (200, json.dumps(body).encode()))
    assert result["status"] == "BLOCKED" and result["responses"] == 0
    assert TOKEN.encode() not in path.read_bytes()
    assert TOKEN not in json.dumps(result)
    assert len(list(read_capture(path))) == 2  # header/footer only, no encoded source body


@pytest.mark.parametrize("exception", [RuntimeError, evidence.ClockEvidenceError])
def test_exception_details_are_redacted(tmp_path, exception):
    def fail(*args):
        raise exception("Authorization: Bearer " + TOKEN)

    path, result = retain(tmp_path, fetch=fail)
    assert TOKEN.encode() not in path.read_bytes()
    assert result["error_code"] == "REQUEST_OR_RECORDING_FAILED"


def test_raw_rest_records_cannot_become_websocket_execution_inputs(tmp_path):
    path, _ = retain(tmp_path)
    mapper = UpstoxV3Mapper({KEY: InstrumentRef("SUNPHARMA", "NSE")}, DataProvenance.REPLAY)
    for frame in read_capture(path):
        result = mapper.map_frame(frame)
        assert result.quotes == []


def test_local_ingestion_time_is_required_even_after_network_receipt(tmp_path):
    class IngestionDelay(VirtualTime):
        phase = 0

        def wall(self):
            if self.phase == 1:
                self.phase = 2
            elif self.phase == 2:
                self.phase = 0
                self.ns += 600000000
            return super().wall()

    clock = IngestionDelay()
    normal = provider(clock)

    def delayed(*args):
        result = normal(*args)
        clock.phase = 1
        return result

    path, _ = retain(tmp_path, p=plan(cycles=1), clock=clock, fetch=delayed)
    version = evidence.inspect_capture(path)["observed_closed_minute_versions"][0]
    received = datetime.fromisoformat(version["first_observed_at"])
    ingested = datetime.fromisoformat(version["available_to_local_processing_at"])
    assert ingested - received == timedelta(seconds=0.6)
    assert (
        evidence.inspect_capture(path, as_of=received + timedelta(seconds=0.1))[
            "observed_closed_minute_versions"
        ]
        == []
    )


def test_fresh_process_inspection_is_read_only_and_cannot_overwrite_report(tmp_path):
    path, _ = retain(tmp_path)
    before = path.read_bytes()
    report = tmp_path / "TEST-ONLY-inspection.json"
    command = [
        sys.executable,
        "-m",
        "tools.upstox_clock_evidence",
        "inspect",
        "--capture",
        str(path),
        "--report",
        str(report),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert result.returncode == 2
    assert json.loads(report.read_text()) == evidence.inspect_capture(path)
    assert stat.S_IMODE(report.stat().st_mode) == 0o600
    original = report.read_bytes()
    assert subprocess.run(command, capture_output=True, timeout=10).returncode == 2
    assert report.read_bytes() == original and path.read_bytes() == before


def test_cas_close_is_retained_separately_from_normal_open(tmp_path):
    clock = VirtualTime()
    path, _ = retain(tmp_path, clock=clock, fetch=provider(clock, cas="CTS_CLOSE"))
    report = evidence.inspect_capture(path)
    statuses = [r for r in report["clock_inventory"] if r["route"] == "MARKET_STATUS"]
    assert all(
        r["status"] == "NORMAL_OPEN"
        and r["cas_eligible_status"]["status"] == "CTS_CLOSE"
        and r["CAS_or_closed_status_present"]
        for r in statuses
    )
    assert report["execution_allowed"] is False


def test_wall_monotonic_divergence_retains_fault_and_refuses_qualification(tmp_path):
    class DivergingTime(VirtualTime):
        offset = 0

        def wall(self):
            return super().wall() + timedelta(seconds=self.offset)

    clock = DivergingTime()
    normal = provider(clock)

    def divergent(*args):
        result = normal(*args)
        clock.offset += 1
        return result

    path, result = retain(tmp_path, clock=clock, fetch=divergent)
    assert result["status"] == "BLOCKED" and result["error_code"] == "WALL_MONOTONIC_DIVERGENCE"
    assert len(list(read_capture(path))) == 3  # fault retained, no fabricated continuation
    with pytest.raises(evidence.ClockEvidenceError, match="WALL_MONOTONIC_DIVERGENCE"):
        evidence.inspect_capture(path)


def test_existing_capture_never_overwritten(tmp_path):
    path, _ = retain(tmp_path)
    before = path.read_bytes()
    with pytest.raises(FileExistsError):
        retain(tmp_path)
    assert path.read_bytes() == before


def test_symlink_capture_refused_before_writing(tmp_path):
    target = tmp_path / "existing"
    target.write_bytes(b"preserve")
    (tmp_path / "TEST-ONLY-rest.ndjson").symlink_to(target)
    with pytest.raises(evidence.ClockEvidenceError):
        retain(tmp_path)
    assert target.read_bytes() == b"preserve"


@pytest.mark.parametrize(
    "field,value",
    [
        ("cycles", 601),
        ("interval_seconds", 1),
        ("timeout_seconds", 0),
        ("max_response_bytes", True),
        ("max_capture_bytes", 129 * 1024 * 1024),
    ],
)
def test_explicit_capture_bounds(field, value):
    with pytest.raises(evidence.ClockEvidenceError):
        plan(**{field: value})


def test_time_shifted_opening_range_is_refused():
    with pytest.raises(evidence.ClockEvidenceError, match="TIME_SHIFTED"):
        plan(session_open=OPEN + timedelta(hours=1))


def test_truncated_container_does_not_qualify_even_when_prefix_chain_is_valid(tmp_path):
    path, _ = retain(tmp_path)
    lines = path.read_bytes().splitlines(keepends=True)
    path.write_bytes(b"".join(lines[:-1]))
    assert verify_capture(path).ok
    with pytest.raises(evidence.ClockEvidenceError, match="COMPLETE_CONTAINER"):
        evidence.inspect_capture(path)


@pytest.mark.parametrize("mutation", ["sequence", "route", "clock", "digest", "footer"])
def test_rechaining_cannot_hide_structural_or_clock_inconsistency(tmp_path, mutation):
    path, _ = retain(tmp_path)

    def alter(rows):
        if mutation == "sequence":
            rows[1]["body"]["seq"] = 99
        elif mutation == "route":
            change_envelope(rows, 1, lambda e: e.update(route="FULL_QUOTES"))
        elif mutation == "clock":
            change_envelope(rows, 1, lambda e: e.update(monotonic_end_ns=0))
        elif mutation == "digest":
            change_envelope(rows, 1, lambda e: e.update(response_sha256="0" * 64))
        else:
            change_envelope(rows, -1, lambda e: e.update(responses=99))

    rewrite(path, alter)
    assert verify_capture(path).ok
    with pytest.raises(evidence.ClockEvidenceError):
        evidence.inspect_capture(path)


def test_wrong_instrument_quote_is_not_accepted(tmp_path):
    clock = VirtualTime()
    path, _ = retain(tmp_path, clock=clock, fetch=provider(clock, quote_key="NSE_EQ|INE002A01018"))
    with pytest.raises(evidence.ClockEvidenceError, match="INSTRUMENT_MISMATCH"):
        evidence.inspect_capture(path)


def test_size_bound_leaves_a_valid_blocked_footer_without_sequence_gap(tmp_path):
    clock = VirtualTime()
    normal = provider(clock)

    def large(route, *args):
        status, raw = normal(route, *args)
        if route == "FULL_QUOTES":
            obj = json.loads(raw)
            obj["padding"] = "x" * 50000
            raw = json.dumps(obj).encode()
        return status, raw

    path, result = retain(
        tmp_path, p=plan(cycles=1, max_capture_bytes=65536), clock=clock, fetch=large
    )
    assert result["error_code"] == "CAPTURE_SIZE_BOUND"
    assert path.stat().st_size <= 65536 and verify_capture(path).ok
    assert evidence.inspect_capture(path)["container_status"] == "BLOCKED"


def test_missing_token_cli_creates_no_capture(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("UPSTOX_ANALYTICS_TOKEN", raising=False)
    target = tmp_path / "no-output.ndjson"
    args = [
        "capture",
        "--out",
        str(target),
        "--project-root",
        str(Path(__file__).resolve().parents[2]),
        "--instrument-key",
        KEY,
        "--instrument-id",
        "SUNPHARMA",
        "--session-open",
        OPEN.isoformat(),
        "--cycles",
        "1",
        "--interval-seconds",
        "2",
        "--timeout-seconds",
        "2",
        "--max-response-bytes",
        "65536",
        "--max-capture-bytes",
        "1048576",
        "--max-clock-divergence-us",
        "100000",
    ]
    assert evidence.main(args) == 2
    assert (
        json.loads(capsys.readouterr().out)["error_code"] == "ANALYTICS_TOKEN_ENVIRONMENT_REQUIRED"
    )
    assert not target.exists()


def test_fixed_get_routes_and_no_redirect_forwarding(monkeypatch):
    seen = []

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, limit):
            return b"{}"

    class Opener:
        def open(self, request, timeout):
            seen.append(request)
            return Response()

    monkeypatch.setattr(evidence, "build_opener", lambda handler: Opener())
    for route in evidence.ROUTES:
        assert evidence.fetch_response(route, KEY, TOKEN, 2, 1024) == (200, b"{}")
    assert all(r.method == "GET" and r.full_url.startswith("https://api.upstox.com/") for r in seen)
    assert all(TOKEN not in r.full_url for r in seen)
    assert (
        evidence._NoRedirect().redirect_request(
            None, None, 302, "", {}, "https://elsewhere.invalid"
        )
        is None
    )
    with pytest.raises(evidence.ClockEvidenceError):
        evidence.route_url("ORDERS", KEY)


def test_http_error_body_not_read(monkeypatch):
    class ForbiddenBody:
        def read(self, *args):
            raise AssertionError("error body must not be read")

        def close(self):
            pass

    class Opener:
        def open(self, *args, **kwargs):
            raise HTTPError("https://api.upstox.com", 401, "Bearer " + TOKEN, {}, ForbiddenBody())

    monkeypatch.setattr(evidence, "build_opener", lambda handler: Opener())
    assert evidence.fetch_response("FULL_QUOTES", KEY, TOKEN, 2, 1024) == (401, b"")
