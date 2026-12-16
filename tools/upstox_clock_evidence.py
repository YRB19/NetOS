"""Prospective, read-only REST clock evidence; never emits executable feed inputs.

Raw responses use the existing hash-chained frame container. A distinct envelope
keeps request, receipt, ingestion, server-response and last-trade clocks separate.
Observed closed-minute versions retain their actual first-seen availability;
they are not FinalizedMinuteBar declarations or provider publication timestamps.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import stat
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

from data.live.capture import FrameCaptureWriter, _check_clean
from data.live.feed_contract import FeedFrame
from data.live.observation import _utc
from data.live.reader import line_hash
from tools.paper_rehearsal_readiness import _permission

SCHEMA = "upstox-rest-clock-observation-v1"
ROUTES = ("MARKET_STATUS", "FULL_QUOTES", "MINUTE_CANDLES")
MAX_FILE_BYTES = 128 * 1024 * 1024
FOOTER_RESERVE = 16384
MAX_VERSIONS = 4096
STATUS_LABELS = frozenset(
    {
        "NORMAL_OPEN",
        "NORMAL_CLOSE",
        "PRE_OPEN_START",
        "PRE_OPEN_END",
        "PRE_OPEN_M_END",
        "CLOSING_START",
        "CLOSING_END",
        "CTS_CLOSE",
        "CAS_LM_START",
        "CAS_M_STOP",
        "CAS_STOP",
    }
)


class ClockEvidenceError(ValueError):
    pass


def _require(condition, code):
    if not condition:
        raise ClockEvidenceError(code)


def _pairs(items):
    result = {}
    for key, value in items:
        _require(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _bad_constant(value):
    raise ClockEvidenceError("NONFINITE_JSON_NUMBER")


def _json(raw):
    try:
        return json.loads(
            raw, object_pairs_hook=_pairs, parse_float=Decimal, parse_constant=_bad_constant
        )
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ClockEvidenceError("INVALID_JSON_RESPONSE") from exc


def _time(value):
    result = datetime.fromisoformat(value)
    _require(result.tzinfo is not None, "AWARE_TIME_REQUIRED")
    return result.astimezone(UTC)


@dataclass(frozen=True)
class CapturePlan:
    instrument_key: str
    instrument_id: str
    session_open: datetime
    cycles: int
    interval_seconds: int
    timeout_seconds: int
    max_response_bytes: int
    max_capture_bytes: int
    max_clock_divergence_us: int

    def __post_init__(self):
        _utc("session_open", self.session_open)
        local = self.session_open.astimezone(ZoneInfo("Asia/Kolkata"))
        _require(
            (local.hour, local.minute, local.second, local.microsecond) == (9, 15, 0, 0),
            "NSE_OPENING_RANGE_MUST_NOT_BE_TIME_SHIFTED",
        )
        _require(
            isinstance(self.instrument_key, str)
            and re.fullmatch(r"NSE_EQ\|[A-Z0-9]{12}", self.instrument_key),
            "EXPLICIT_NSE_EQUITY_KEY_REQUIRED",
        )
        _require(
            isinstance(self.instrument_id, str)
            and re.fullmatch(r"[A-Z0-9_.-]{1,80}", self.instrument_id),
            "EXPLICIT_INSTRUMENT_ID_REQUIRED",
        )
        for value, low, high in (
            (self.cycles, 1, 600),
            (self.interval_seconds, 2, 60),
            (self.timeout_seconds, 1, 5),
            (self.max_response_bytes, 1024, 1024 * 1024),
            (self.max_capture_bytes, 65536, MAX_FILE_BYTES),
            (self.max_clock_divergence_us, 1, 1000000),
        ):
            _require(type(value) is int and low <= value <= high, "INVALID_CAPTURE_BOUND")

    def payload(self):
        return {**asdict(self), "session_open": self.session_open.isoformat()}


def route_url(route, key):
    _require(re.fullmatch(r"NSE_EQ\|[A-Z0-9]{12}", key) is not None, "INVALID_KEY")
    paths = {
        "MARKET_STATUS": "/v2/market/status/NSE",
        "FULL_QUOTES": "/v3/market-quote/quotes?" + urlencode({"instrument_key": key}),
        "MINUTE_CANDLES": "/v3/historical-candle/intraday/" + quote(key, safe="") + "/minutes/1",
    }
    _require(route in paths, "READ_ONLY_ROUTE_REQUIRED")
    return "https://api.upstox.com" + paths[route]


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_response(route, key, token, timeout, limit):
    """Fixed HTTPS GET routes only; errors/redirect bodies and headers are never retained."""
    request = Request(
        route_url(route, key),
        headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
        method="GET",
    )
    try:
        with build_opener(_NoRedirect()).open(request, timeout=timeout) as response:
            raw = response.read(limit + 1)
            _require(len(raw) <= limit, "RESPONSE_SIZE_BOUND")
            return response.status, raw
    except HTTPError as exc:
        status = exc.code
        exc.close()
        return status, b""


def _clean_response(raw, token):
    _check_clean(raw.decode("utf-8"))
    value = _json(raw)

    def walk(item):
        if isinstance(item, dict):
            for key, child in item.items():
                normalized = key.lower().replace("_", "").replace("-", "")
                _require(
                    normalized
                    not in {
                        "token",
                        "accesstoken",
                        "refreshtoken",
                        "authorization",
                        "clientsecret",
                        "apikey",
                        "password",
                    },
                    "CREDENTIAL_LIKE_RESPONSE",
                )
                walk(child)
        elif isinstance(item, list):
            for child in item:
                walk(child)
        elif isinstance(item, str):
            _require(token is None or token not in item, "REFLECTED_CREDENTIAL_REFUSED")

    walk(value)
    _require(type(value) is dict and value.get("status") == "success", "UNSUCCESSFUL_RESPONSE")


def _write(writer, payload, run_id, sequence, at, limit, *, terminal=False):
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    # The existing frame envelope has bounded UUID/time/sequence metadata. Leave
    # room for a terminal refusal even if the next successful response cannot fit.
    required = len(base64.b64encode(encoded)) + 1024 + (0 if terminal else FOOTER_RESERVE)
    _require(writer.path.stat().st_size + required <= limit, "CAPTURE_SIZE_BOUND")
    writer.write_frame(FeedFrame(at, encoded, run_id, sequence))


def capture(
    path,
    plan,
    token,
    *,
    permission_sha256,
    fetch=fetch_response,
    clock=lambda: datetime.now(UTC),
    monotonic_ns=time.monotonic_ns,
    sleep=time.sleep,
):
    """No retries, resume, append-to-old-run, order client or implicit credentials."""
    _require(isinstance(plan, CapturePlan), "EXPLICIT_CAPTURE_PLAN_REQUIRED")
    _require(isinstance(token, str) and bool(token), "ANALYTICS_TOKEN_ENVIRONMENT_REQUIRED")
    _require(
        re.fullmatch(r"[0-9a-f]{64}", permission_sha256) is not None, "PERMISSION_RECORD_REQUIRED"
    )
    path = Path(path)
    _require(path.is_absolute() and path == path.resolve(), "CANONICAL_CAPTURE_PATH_REQUIRED")
    _require(path.parent.is_dir(), "EXISTING_CAPTURE_PARENT_REQUIRED")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    os.close(fd)
    writer = FrameCaptureWriter(path)
    run_id, sequence = str(uuid.uuid4()), 1
    at = clock()
    _write(
        writer,
        {
            "schema": SCHEMA,
            "kind": "HEADER",
            "plan": plan.payload(),
            "permission_record_sha256": permission_sha256,
        },
        run_id,
        sequence,
        at,
        plan.max_capture_bytes,
    )
    count, error, last_http_status = 0, None, None
    previous_wall, previous_mono = at, None
    try:
        for cycle in range(plan.cycles):
            cycle_start = monotonic_ns()
            for route in ROUTES:
                start, mono_start = clock(), monotonic_ns()
                status, raw = fetch(
                    route, plan.instrument_key, token, plan.timeout_seconds, plan.max_response_bytes
                )
                last_http_status = status if type(status) is int and 100 <= status <= 599 else None
                mono_end, received = monotonic_ns(), clock()
                _require(type(status) is int and status == 200, "HTTP_REQUEST_REFUSED")
                _require(
                    isinstance(raw, bytes) and len(raw) <= plan.max_response_bytes,
                    "RESPONSE_SIZE_BOUND",
                )
                _clean_response(raw, token)
                ingested = clock()
                _write(
                    writer,
                    {
                        "schema": SCHEMA,
                        "kind": "RESPONSE",
                        "route": route,
                        "cycle": cycle,
                        "status": status,
                        "request_started": start.isoformat(),
                        "response_received": received.isoformat(),
                        "ingested_at": ingested.isoformat(),
                        "monotonic_start_ns": mono_start,
                        "monotonic_end_ns": mono_end,
                        "response_b64": base64.b64encode(raw).decode(),
                        "response_sha256": hashlib.sha256(raw).hexdigest(),
                    },
                    run_id,
                    sequence + 1,
                    received,
                    plan.max_capture_bytes,
                )
                sequence += 1
                count += 1
                _require(previous_wall <= start <= received <= ingested, "WALL_CLOCK_REGRESSION")
                _require(
                    type(mono_start) is int
                    and type(mono_end) is int
                    and mono_end >= mono_start
                    and (previous_mono is None or mono_start >= previous_mono),
                    "MONOTONIC_CLOCK_REGRESSION",
                )
                elapsed_us = (received - start) // timedelta(microseconds=1)
                _require(
                    abs(elapsed_us - (mono_end - mono_start) // 1000)
                    <= plan.max_clock_divergence_us,
                    "WALL_MONOTONIC_DIVERGENCE",
                )
                previous_wall, previous_mono = ingested, mono_end
            if cycle + 1 < plan.cycles:
                remaining = plan.interval_seconds - (monotonic_ns() - cycle_start) / 1e9
                if remaining > 0:
                    sleep(remaining)
    except Exception as exc:  # never emit provider error strings or credential-bearing tracebacks
        error = _error_code(exc, token)
    sequence += 1
    _write(
        writer,
        {
            "schema": SCHEMA,
            "kind": "FOOTER",
            "responses": count,
            "status": "COMPLETE" if error is None else "BLOCKED",
            "error_code": error,
            "last_http_status": last_http_status,
        },
        run_id,
        sequence,
        clock(),
        plan.max_capture_bytes,
        terminal=True,
    )
    return {
        "capture": str(path),
        "responses": count,
        "status": "COMPLETE" if error is None else "BLOCKED",
        "error_code": error,
        "last_http_status": last_http_status,
        "execution_allowed": False,
        "actual_feed_qualified": False,
    }


def _frames(path):
    path = Path(path)
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "REGULAR_CAPTURE_REQUIRED")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        _require(
            (before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino), "CAPTURE_CHANGED"
        )
        raw = stream.read(MAX_FILE_BYTES + 1)
        after = os.fstat(stream.fileno())
    current = path.lstat()

    def shape(s):
        return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns

    _require(shape(opened) == shape(after) == shape(current), "CAPTURE_CHANGED")
    _require(len(raw) <= MAX_FILE_BYTES and raw.endswith(b"\n"), "CAPTURE_SIZE_OR_TRUNCATION")
    previous, run_id = "GENESIS", None
    result = []
    for sequence, line in enumerate(raw.splitlines(), 1):
        row = json.loads(line, object_pairs_hook=_pairs)
        _require(
            set(row) == {"prev", "hash", "body"}
            and row["prev"] == previous
            and line_hash(previous, row["body"]) == row["hash"],
            "RAW_CHAIN_INVALID",
        )
        body = row["body"]
        _require(
            set(body) == {"kind", "run_id", "seq", "receive_time", "payload_b64", "payload_sha256"}
            and body["kind"] == "frame"
            and type(body["seq"]) is int
            and body["seq"] == sequence,
            "CAPTURE_SEQUENCE_OR_KIND",
        )
        payload = base64.b64decode(body["payload_b64"], validate=True)
        _require(
            hashlib.sha256(payload).hexdigest() == body["payload_sha256"], "FRAME_DIGEST_INVALID"
        )
        _require(run_id is None or run_id == body["run_id"], "MIXED_CAPTURE_RUNS")
        run_id, previous = body["run_id"], row["hash"]
        envelope = json.loads(payload, object_pairs_hook=_pairs)
        _require(envelope.get("schema") == SCHEMA, "REST_ENVELOPE_REQUIRED")
        result.append((body, envelope))
    _require(bool(result) and len(result) <= 1802, "CAPTURE_RECORD_BOUND")
    return result, hashlib.sha256(raw).hexdigest()


def inspect_capture(path, *, as_of=None):
    """Reconstruct observed versions from immutable bytes, using only ingested prefixes."""
    frames, sha = _frames(path)
    header, footer = frames[0][1], frames[-1][1]
    _require(
        header["kind"] == "HEADER" and footer["kind"] == "FOOTER", "COMPLETE_CONTAINER_REQUIRED"
    )
    args = dict(header["plan"])
    args["session_open"] = _time(args["session_open"])
    plan = CapturePlan(**args)
    _require(footer["responses"] == len(frames) - 2, "FOOTER_COUNT_MISMATCH")
    _require(footer["status"] in {"COMPLETE", "BLOCKED"}, "FOOTER_STATUS_INVALID")
    if footer["status"] == "COMPLETE":
        _require(
            len(frames) - 2 == 3 * plan.cycles and footer["error_code"] is None,
            "COMPLETE_CAPTURE_COUNT_MISMATCH",
        )
    if as_of is not None:
        _utc("as_of", as_of)
    latest, versions, inventory, excluded = {}, [], [], []
    previous_wall, previous_mono = _time(frames[0][0]["receive_time"]), None
    responses = 0
    for index, (frame, envelope) in enumerate(frames[1:-1]):
        _require(
            envelope["kind"] == "RESPONSE"
            and envelope["route"] == ROUTES[index % 3]
            and envelope["cycle"] == index // 3,
            "ROUTE_OR_CYCLE_SEQUENCE",
        )
        start, received, ingested = (
            _time(envelope[k]) for k in ("request_started", "response_received", "ingested_at")
        )
        mono_start, mono_end = envelope["monotonic_start_ns"], envelope["monotonic_end_ns"]
        _require(_time(frame["receive_time"]) == received, "RECEIPT_CLOCK_MISMATCH")
        _require(previous_wall <= start <= received <= ingested, "WALL_CLOCK_REGRESSION")
        _require(
            type(mono_start) is int
            and type(mono_end) is int
            and mono_end >= mono_start
            and (previous_mono is None or mono_start >= previous_mono),
            "MONOTONIC_CLOCK_REGRESSION",
        )
        _require(
            abs((received - start) // timedelta(microseconds=1) - (mono_end - mono_start) // 1000)
            <= plan.max_clock_divergence_us,
            "WALL_MONOTONIC_DIVERGENCE",
        )
        previous_wall, previous_mono = ingested, mono_end
        raw = base64.b64decode(envelope["response_b64"], validate=True)
        _require(
            len(raw) <= plan.max_response_bytes
            and envelope["status"] == 200
            and hashlib.sha256(raw).hexdigest() == envelope["response_sha256"],
            "RESPONSE_DIGEST_OR_STATUS",
        )
        if as_of is not None and ingested > as_of:
            continue
        responses += 1
        _clean_response(raw, None)
        payload = _json(raw)
        _require(
            type(payload) is dict and payload.get("status") == "success", "UNSUCCESSFUL_RESPONSE"
        )
        route, data = envelope["route"], payload.get("data")
        if route == "MINUTE_CANDLES":
            _require(
                type(data) is dict
                and type(data.get("candles")) is list
                and len(data["candles"]) <= 512,
                "INVALID_CANDLE_RESPONSE",
            )
            seen = set()
            for row in data["candles"]:
                _require(type(row) is list and len(row) == 7, "INVALID_CANDLE_ROW")
                event = _time(row[0])
                _require(event not in seen, "DUPLICATE_MINUTE_IN_RESPONSE")
                seen.add(event)
                reason = None
                if event.second or event.microsecond or event < plan.session_open:
                    reason = "MINUTE_OUTSIDE_OPENING_SESSION"
                elif (
                    event.astimezone(ZoneInfo("Asia/Kolkata")).date()
                    != plan.session_open.astimezone(ZoneInfo("Asia/Kolkata")).date()
                ):
                    reason = "MINUTE_OUTSIDE_OPENING_SESSION"
                elif event + timedelta(minutes=1) > start:
                    reason = "INTERVAL_NOT_CLOSED_AT_REQUEST"
                if reason:
                    _require(len(excluded) < MAX_VERSIONS, "MINUTE_EXCLUSION_BOUND")
                    excluded.append({"event_time": event.isoformat(), "reason": reason})
                    continue
                prices = tuple(Decimal(str(v)) for v in row[1:5])
                _require(
                    all(v.is_finite() and 0 < v <= Decimal("1e12") for v in prices)
                    and prices[2] <= min(prices[0], prices[3])
                    and prices[1] >= max(prices[0], prices[3])
                    and prices[2] <= prices[1]
                    and type(row[5]) is int
                    and row[5] >= 0,
                    "INVALID_CANDLE_VALUES",
                )
                content = tuple(str(v.normalize()) for v in prices) + (row[5],)
                old = latest.get(event)
                if old is not None and old[0] == content:
                    continue  # unchanged observations never acquire a new availability time
                _require(len(versions) < MAX_VERSIONS, "OBSERVED_VERSION_BOUND")
                version = {
                    "event_time": event.isoformat(),
                    "revision": 0 if old is None else old[1] + 1,
                    "first_observed_at": received.isoformat(),
                    "available_to_local_processing_at": ingested.isoformat(),
                    "request_started": start.isoformat(),
                    "ohlc": list(content[:4]),
                    "volume": row[5],
                    "observed_lag_after_close_us": (ingested - event - timedelta(minutes=1))
                    // timedelta(microseconds=1),
                    "source_publication_time": None,
                    "source_finalization_established": False,
                    "source_adjustment_status": "UNKNOWN",
                    "raw_frame_sha256": frame["payload_sha256"],
                }
                latest[event] = content, version["revision"]
                versions.append(version)
        elif route == "FULL_QUOTES":
            _require(type(data) is dict and len(data) == 1, "SINGLE_INSTRUMENT_QUOTE_REQUIRED")
            item = next(iter(data.values()))
            _require(
                type(item) is dict and item.get("instrument_token") == plan.instrument_key,
                "QUOTE_INSTRUMENT_MISMATCH",
            )
            generated = _time(item["timestamp"])
            last_trade = item.get("last_trade_time")
            _require(
                type(last_trade) in {str, int}
                and re.fullmatch(r"[0-9]{1,20}", str(last_trade)) is not None,
                "INVALID_LAST_TRADE_CLOCK",
            )
            inventory.append(
                {
                    "route": route,
                    "response_generated_at": generated.isoformat(),
                    "response_clock_inside_request": start <= generated <= received,
                    "last_trade_time_raw": last_trade,
                    "source_book_update_time": None,
                }
            )
        else:
            _require(
                type(data) is dict and data.get("exchange") == "NSE", "STATUS_EXCHANGE_MISMATCH"
            )
            updated = data.get("last_updated")
            _require(type(updated) is int and updated >= 0, "INVALID_STATUS_CLOCK")
            label = data.get("status")
            label = label if isinstance(label, str) and label in STATUS_LABELS else "UNRECOGNIZED"
            cas = data.get("cas_eligible_status")
            cas_observation = None
            if cas is not None:
                _require(
                    type(cas) is dict
                    and type(cas.get("last_updated")) is int
                    and cas["last_updated"] >= 0,
                    "INVALID_CAS_CLOCK",
                )
                cas_label = cas.get("status")
                cas_label = (
                    cas_label
                    if isinstance(cas_label, str) and cas_label in STATUS_LABELS
                    else "UNRECOGNIZED"
                )
                cas_observation = {"status": cas_label, "last_updated_raw": cas["last_updated"]}
            inventory.append(
                {
                    "route": route,
                    "status": label,
                    "last_updated_raw": updated,
                    "cas_eligible_status": cas_observation,
                    "CAS_or_closed_status_present": label != "NORMAL_OPEN"
                    or cas_observation is not None
                    and cas_observation["status"] != "NORMAL_OPEN",
                }
            )
    return {
        "schema": "upstox-rest-clock-inspection-v1",
        "capture_sha256": sha,
        "instrument_key": plan.instrument_key,
        "instrument_id": plan.instrument_id,
        "as_of_UTC": None if as_of is None else as_of.isoformat(),
        "responses_in_prefix": responses,
        "container_status": footer["status"],
        "container_error_code": footer["error_code"],
        "last_http_status": footer.get("last_http_status"),
        "observed_closed_minute_versions": versions,
        "excluded_minute_observations": excluded,
        "clock_inventory": inventory,
        "qualified_source_book_times": 0,
        "qualified_finalized_minutes": 0,
        "execution_allowed": False,
        "actual_feed_qualified": False,
        "blocking_reasons": [
            "SOURCE_BOOK_CLOCK_OR_DISTINCT_SNAPSHOT_CONTRACT_REQUIRED",
            "SOURCE_FINALIZATION_PUBLICATION_AND_ADJUSTMENT_CONTRACT_REQUIRED",
            "ACTUAL_SESSION_STATUS_CLOCK_AND_CAPTURE_QUALIFICATION_REQUIRED",
        ],
        "note": (
            "First observed time is local availability, never provider publication/finalization. "
            "Wall/monotonic agreement does not prove UTC synchronization or source freshness. "
            "Hash chains are not independent timestamp attestations."
        ),
    }


def _error_code(exc, token=None):
    if type(exc) is ClockEvidenceError:
        code = str(exc)
        if re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}", code) and (token is None or token not in code):
            return code
    return "REQUEST_OR_RECORDING_FAILED"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    collect = sub.add_parser("capture")
    collect.add_argument("--out", type=Path, required=True)
    collect.add_argument("--project-root", type=Path, required=True)
    collect.add_argument("--instrument-key", required=True)
    collect.add_argument("--instrument-id", required=True)
    collect.add_argument("--session-open", required=True)
    for name in (
        "cycles",
        "interval-seconds",
        "timeout-seconds",
        "max-response-bytes",
        "max-capture-bytes",
        "max-clock-divergence-us",
    ):
        collect.add_argument("--" + name, type=int, required=True)
    replay = sub.add_parser("inspect")
    replay.add_argument("--capture", type=Path, required=True)
    replay.add_argument("--as-of")
    replay.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.mode == "capture":
            plan = CapturePlan(
                **{
                    name: getattr(args, name)
                    for name in CapturePlan.__dataclass_fields__
                    if name != "session_open"
                },
                session_open=_time(args.session_open),
            )
            permission, _, raw = _permission(args.project_root)
            _require(
                permission["status"] == "OWNER_CONFIRMED" and raw is not None,
                "OWNER_CONFIRMED_PRIVATE_DATA_PERMISSION_REQUIRED",
            )
            token = os.environ.get("UPSTOX_ANALYTICS_TOKEN")
            _require(bool(token), "ANALYTICS_TOKEN_ENVIRONMENT_REQUIRED")
            result = capture(
                args.out, plan, token, permission_sha256=hashlib.sha256(raw).hexdigest()
            )
            print(json.dumps(result, sort_keys=True))
            return 0 if result["status"] == "COMPLETE" else 2
        result = inspect_capture(
            args.capture, as_of=None if args.as_of is None else _time(args.as_of)
        )
        encoded = json.dumps(result, indent=2, sort_keys=True).encode() + b"\n"
        _require(len(encoded) <= MAX_FILE_BYTES, "REPORT_SIZE_BOUND")
        fd = os.open(args.report, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        print(
            json.dumps(
                {
                    "report": str(args.report),
                    "actual_feed_qualified": False,
                    "execution_allowed": False,
                }
            )
        )
        return 2  # an evidence inspection never grants execution qualification
    except Exception as exc:
        code = _error_code(exc)
        print(
            json.dumps(
                {"error_code": code, "execution_allowed": False, "actual_feed_qualified": False}
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
