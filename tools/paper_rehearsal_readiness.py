"""Bounded offline discovery report. Never authenticates, provisions or permits execution."""

import argparse
import base64
import hashlib
import json
import os
import platform
import pwd
import stat
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path

from data.live.capture import read_capture, verify_capture
from data.live.feed_contract import FeedFrame
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper
from markets.lane import DataProvenance

MAX_BYTES = 32 * 1024 * 1024
PRIVATE_USE_SCOPE = ["CAPTURE_QUOTES_DEPTH", "RETAIN_QUOTES_DEPTH", "REPLAY_PRIVATE_RESEARCH_PAPER"]


class ReadinessError(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _read(path):
    path = Path(path)
    if path.is_symlink() or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("regular evidence file required")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("evidence exceeds diagnostic size bound")
    return raw


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _time(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None or t.utcoffset() is None:
        raise ValueError("aware receive time required")
    return t


def _probe_items(raw):
    """Legacy probe bytes are unchained and never promoted to trusted execution input."""
    last_seq, last_time = 0, None
    for line in raw.splitlines():
        row = json.loads(line)
        if set(row) != {
            "received_at",
            "frame_number",
            "raw_payload_base64",
            "raw_payload_hex",
            "decoded",
        }:
            raise ValueError("unsupported probe record schema")
        seq, received = row["frame_number"], _time(row["received_at"])
        if (
            type(seq) is not int
            or seq <= last_seq
            or (last_time is not None and received < last_time)
        ):
            raise ReadinessError("PROBE_SEQUENCE_OR_TIME_REGRESSION")
        payload = base64.b64decode(row["raw_payload_base64"], validate=True)
        if bytes.fromhex(row["raw_payload_hex"]) != payload:
            raise ValueError("probe raw representations disagree")
        last_seq, last_time = seq, received
        yield FeedFrame(received, payload, "DIAGNOSTIC-" + _sha(raw)[:16], seq)


def inspect_capture(path, *, instrument_key, instrument_id, owner_permission_confirmed=False):
    """Observe actual mapper output without supplying book clocks, finalized bars or permissions."""
    path = Path(path)
    result = {
        "path": str(path.absolute()),
        "execution_allowed": False,
        "capture_qualified": False,
        "provider_permission_status": "OWNER_CONFIRMED"
        if owner_permission_confirmed
        else "UNKNOWN",
    }
    try:
        raw = _read(path)
        result["sha256"] = _sha(raw)
        lines = raw.splitlines()
        result["raw_records"] = len(lines)
        first = json.loads(lines[0]) if lines else {}
        chained = set(first) == {"prev", "hash", "body"}
        if chained:
            verified = verify_capture(path)
            if not verified.ok:
                raise ValueError("capture chain verification failed")
            items = list(read_capture(path))
            result["record_format"] = "netos-hash-chained"
        else:
            items = list(_probe_items(raw))
            result["record_format"] = "legacy-probe-UNCHAINED"
        result["raw_chain_verified"] = chained
        clock = [None]
        mapper = UpstoxV3Mapper(
            {instrument_key: InstrumentRef(instrument_id)},
            DataProvenance.REPLAY,
            clock=lambda: clock[0],
        )
        frames, quotes, book_times, candles = 0, 0, 0, 0
        receive_times = []
        sessions, rejections, limitations = Counter(), Counter(), set()
        for item in items:
            if not isinstance(item, FeedFrame):
                mapper.on_transport_event(item)
                continue
            clock[0] = item.receive_time
            frames += 1
            receive_times.append(item.receive_time.isoformat())
            mapped = mapper.map_frame(item)
            rejections.update(r.reason for r in mapped.rejections)
            for quote in mapped.quotes:
                quotes += 1
                sessions[quote.session.value] += 1
                book_times += quote.book_time is not None
                candles += len(quote.candles)
                limitations.update(quote.source_limitations)
        if _read(path) != raw:
            raise ValueError("capture changed during diagnostic")
        result.update(
            {
                "diagnostic_only": True,
                "records": len(items),
                "frames": frames,
                "first_receive_at": receive_times[0] if receive_times else None,
                "last_receive_at": receive_times[-1] if receive_times else None,
                "quotes": quotes,
                "sessions": dict(sessions),
                "quotes_with_book_time": book_times,
                "embedded_candle_observations": candles,
                "finalized_minute_bars": 0,
                "rejections": dict(rejections),
                "mapper_source_limitations": sorted(limitations),
                "blocking_reasons": [
                    *([] if owner_permission_confirmed else ["PROVIDER_PERMISSION_UNVERIFIED"]),
                    "FINALIZED_MINUTE_CAPTURE_UNQUALIFIED",
                    *(["NO_FRAMES"] if not frames else []),
                    *(["NO_REGULAR_QUOTES"] if not sessions["REGULAR"] else []),
                    *(
                        ["SOURCE_BOOK_TIME_UNQUALIFIED"]
                        if not quotes or book_times != quotes
                        else []
                    ),
                    *(["UNCHAINED_LEGACY_RECORDING"] if not chained else []),
                    *(["MAPPING_REJECTIONS_PRESENT"] if rejections else []),
                ],
            }
        )
    except Exception as exc:
        # Report a type, never arbitrary exception text containing raw evidence or credentials.
        result["blocking_reasons"] = ["CAPTURE_INSPECTION_FAILED", type(exc).__name__]
        result["inspection_error_code"] = getattr(exc, "code", type(exc).__name__)
    return result


def _missing(value, prefix=""):
    rows = []
    for key, item in value.items():
        name = prefix + key
        if item is None:
            rows.append(name)
        elif isinstance(item, dict):
            rows.extend(_missing(item, name + "."))
    return rows


def _permission(root):
    """Record an owner assertion, never a legal review or execution capability."""
    path = root / "docs/private-data-use-confirmation.json"
    unknown = {"status": "UNKNOWN", "document_reviewed": False, "execution_allowed": False}
    if not path.exists() and not path.is_symlink():
        return unknown, path, None
    raw = _read(path)
    record = json.loads(raw)
    if (
        not isinstance(record, dict)
        or set(record)
        != {
            "schema",
            "provider",
            "confirmed_on",
            "basis",
            "scope",
            "document_reviewed",
            "execution_allowed",
        }
        or record["schema"] != "private-data-use-owner-confirmation-v1"
        or record["provider"] != "UPSTOX"
        or record["basis"] != "OWNER_CONFIRMED_TERMS_OR_PROVIDER_REPLY"
        or record["scope"] != PRIVATE_USE_SCOPE
        or record["document_reviewed"] is not False
        or record["execution_allowed"] is not False
    ):
        raise ValueError("invalid owner private-data-use confirmation")
    date.fromisoformat(record["confirmed_on"])
    return {**record, "status": "OWNER_CONFIRMED", "record_sha256": _sha(raw)}, path, raw


def prepare_report(project_root, *, instrument_key, instrument_id, capture_paths=None):
    root = Path(project_root)
    proposal_path = root / "docs/operator-paper-session-proposal.json"
    inputs_path = root / "docs/operator-paper-session-inputs.example.json"
    proposal_raw, inputs_raw = _read(proposal_path), _read(inputs_path)
    proposal, inputs = json.loads(proposal_raw), json.loads(inputs_raw)
    permission, permission_path, permission_raw = _permission(root)
    if (
        proposal["schema"] != "operator-paper-session-proposal-v1"
        or inputs["schema"] != "operator-paper-session-inputs-planning-v1"
        or proposal["executable_configuration"] is not False
        or inputs["executable_configuration"] is not False
    ):
        raise ValueError("planning documents must remain non-executable")
    paths = (
        capture_paths
        if capture_paths is not None
        else sorted((root / "data/live/captures").glob("*.ndjson"))
    )
    legacy = root / "indian_market_api_probe/reports/upstox_market_data_v3.ndjson"
    if capture_paths is None and legacy.is_file():
        paths = [*paths, legacy]
    missing = _missing(inputs)
    # Capital/host/broker choices already recorded by the owner are not requested again.
    if (
        proposal["owner_confirmed"].get("initial_virtual_cash_INR") is not None
        and "approved_inputs.initial_virtual_cash_INR" in missing
    ):
        missing.remove("approved_inputs.initial_virtual_cash_INR")
    parent = Path(proposal["proposed_research_only"]["storage_parent"])
    roots = {}
    for child in proposal["proposed_research_only"]["storage_children"]:
        candidate = parent / child
        row = {
            "candidate_path": str(candidate),
            "exists": candidate.exists(),
            "provisioned_by_diagnostic": False,
        }
        if candidate.exists():
            info = candidate.lstat()
            row.update(
                {
                    "uid": info.st_uid,
                    "mode": oct(stat.S_IMODE(info.st_mode)),
                    "symlink": stat.S_ISLNK(info.st_mode),
                }
            )
        roots[child] = row
    report = {
        "schema": "paper-rehearsal-readiness-v1",
        "observed_at_UTC": datetime.now(UTC).isoformat(),
        "execution_allowed": False,
        "operating_lane_qualified": False,
        "actual_feed_qualified": False,
        "actual_operator_preflight_performed": False,
        "actual_session_started": False,
        "network_requests": 0,
        "credentials_read": False,
        "host_observation": {
            "system": platform.system(),
            "machine": platform.machine(),
            "runtime_uid": os.getuid(),
            "runtime_user": pwd.getpwuid(os.getuid()).pw_name,
            "python": platform.python_version(),
            "ACL_and_isolation_qualified": False,
        },
        "confirmed_owner_choices": proposal["owner_confirmed"],
        "provider_data_permission": permission,
        "proposed_NOT_APPROVED": proposal["proposed_research_only"],
        "diagnostic_instrument_NOT_SELECTED_FOR_TRADING": {
            "key": instrument_key,
            "id": instrument_id,
        },
        "captures": [
            inspect_capture(
                p,
                instrument_key=instrument_key,
                instrument_id=instrument_id,
                owner_permission_confirmed=permission["status"] == "OWNER_CONFIRMED",
            )
            for p in paths
        ],
        "candidate_roots": roots,
        "missing_operator_inputs": sorted(missing),
        "planning_input_sha256": {
            str(proposal_path): _sha(proposal_raw),
            str(inputs_path): _sha(inputs_raw),
        },
        "blocking_reasons": [
            "PERMITTED_FINALIZED_BAR_AND_BOOK_EVIDENCE_REQUIRED",
            "APPROVED_OPERATOR_COMPONENTS_REQUIRED",
            "OPERATOR_OWNED_CONTROLS_ACCOUNT_AND_RETAINED_HEADS_REQUIRED",
            "ACTUAL_BOUND_PREFLIGHT_AND_HOST_REHEARSAL_REQUIRED",
        ],
        "next_action": (
            "Resolve source book-clock/finalization"
            + ("/permission" if permission["status"] != "OWNER_CONFIRMED" else "")
            + " evidence; review proposed inputs, "
            "then bind and provision outside runtime before actual preflight."
        ),
    }
    if _read(proposal_path) != proposal_raw or _read(inputs_path) != inputs_raw:
        raise ValueError("planning inputs changed during inspection")
    if (permission_raw is not None and _read(permission_path) != permission_raw) or (
        permission_raw is None and (permission_path.exists() or permission_path.is_symlink())
    ):
        raise ValueError("owner confirmation changed during inspection")
    return report


def write_report(report, path):
    if report.get("schema") != "paper-rehearsal-readiness-v1" or any(
        report.get(k) is not False
        for k in (
            "execution_allowed",
            "operating_lane_qualified",
            "actual_feed_qualified",
            "actual_session_started",
        )
    ):
        raise ValueError("diagnostic cannot grant execution or qualification")
    path = Path(path)
    with path.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--instrument-key", required=True)
    parser.add_argument("--instrument-id", required=True)
    parser.add_argument("--capture", type=Path, action="append")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report = prepare_report(
        args.project_root,
        instrument_key=args.instrument_key,
        instrument_id=args.instrument_id,
        capture_paths=args.capture,
    )
    write_report(report, args.output)
    print(
        json.dumps(
            {
                "report": str(args.output),
                "execution_allowed": False,
                "actual_feed_qualified": False,
                "captures": len(report["captures"]),
                "missing_operator_inputs": len(report["missing_operator_inputs"]),
            }
        )
    )
    return 2  # Blocked is the truthful result; this tool has no promotion path.


if __name__ == "__main__":
    raise SystemExit(main())
