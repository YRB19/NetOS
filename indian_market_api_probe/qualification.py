"""Provider-qualification logic for the read-only market-data probe (NetOS Slice 13A).

Pure functions only: no network, no file I/O. They turn raw probe results into SEPARATE
status dimensions so that "token generation worked" can never be mistaken for "market data
is usable". Technical readiness and use-rights readiness are kept independent.
"""

from __future__ import annotations

import re
import statistics
from typing import Any

# --- status vocabulary (see docs/provider-qualification/README.md) ---
NOT_TESTED = "NOT_TESTED"
ACCOUNT_VERIFICATION_PENDING = "ACCOUNT_VERIFICATION_PENDING"
MISSING_CREDENTIALS = "MISSING_CREDENTIALS"
AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
AUTHENTICATION_OK = "AUTHENTICATION_OK"
INSTRUMENT_RESOLUTION_OK = "INSTRUMENT_RESOLUTION_OK"
INSTRUMENT_RESOLUTION_FAILED = "INSTRUMENT_RESOLUTION_FAILED"
REST_DATA_OK = "REST_DATA_OK"
REST_DATA_PARTIAL = "REST_DATA_PARTIAL"
REST_DATA_BLOCKED = "REST_DATA_BLOCKED"
WEBSOCKET_AUTH_OK = "WEBSOCKET_AUTH_OK"
WEBSOCKET_AUTH_FAILED = "WEBSOCKET_AUTH_FAILED"
WEBSOCKET_CONNECTED = "WEBSOCKET_CONNECTED"
WEBSOCKET_CONNECTED_NO_PAYLOAD = "WEBSOCKET_CONNECTED_NO_PAYLOAD"
WEBSOCKET_FAILED = "WEBSOCKET_FAILED"
AFTER_HOURS_FEED_PAYLOAD_OBSERVED = "AFTER_HOURS_FEED_PAYLOAD_OBSERVED"
FEED_PAYLOAD_OBSERVED_SESSION_UNKNOWN = "FEED_PAYLOAD_OBSERVED_SESSION_UNKNOWN"
ACTIVE_SESSION_DATA_OBSERVED = "ACTIVE_SESSION_DATA_OBSERVED"  # automatic; NOT a quality verdict
ACTIVE_SESSION_QUALITY_PENDING = "ACTIVE_SESSION_QUALITY_PENDING"
ACTIVE_SESSION_STREAM_VERIFIED = "ACTIVE_SESSION_STREAM_VERIFIED"  # operator-reviewed only
USE_RIGHTS_PENDING = "USE_RIGHTS_PENDING"
USE_RIGHTS_CONFIRMED = "USE_RIGHTS_CONFIRMED"
QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH = "QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH"
PROVISIONAL_CANDIDATE = "PROVISIONAL_CANDIDATE"
PROVISIONAL_PRIMARY_CANDIDATE = "PROVISIONAL_PRIMARY_CANDIDATE"
NOT_QUALIFIED = "NOT_QUALIFIED"

ROLE_AUTH = "auth"
ROLE_INSTRUMENT = "instrument_search"
ROLE_REST = "rest_data"
ROLE_WS_AUTH = "ws_authorize"

_NSE_ACTIVE = {"NORMAL_OPEN"}
_NSE_CLOSED = {"NORMAL_CLOSE", "CLOSING_END"}
_NSE_PRE = {"PRE_OPEN_START", "PRE_OPEN_END"}
_NSE_AUCTION = {"CLOSING_START"}


def infer_role(name: str) -> str:
    """Role for request records written by probe versions that predate explicit roles."""
    low = name.lower()
    if "authorize upstox market data feed" in low:
        return ROLE_WS_AUTH
    if low.startswith("generate daily groww access token") or "customerdetails" in low:
        return ROLE_AUTH
    if low.startswith("resolve nse equity instrument key"):
        return ROLE_INSTRUMENT
    return ROLE_REST


def _role(req: dict[str, Any]) -> str:
    return str(req.get("role") or infer_role(str(req.get("name", ""))))


def _http(req: dict[str, Any]) -> int | None:
    value = req.get("http_status")
    return value if isinstance(value, int) else None


def classify_auth(result: dict[str, Any]) -> str:
    status = str(result.get("status", ""))
    if status == "MISSING_CREDENTIALS":
        return MISSING_CREDENTIALS
    if status == "NOT_RUN" and not result.get("requests"):
        return NOT_TESTED
    reqs = result.get("requests", [])
    explicit = [r for r in reqs if _role(r) == ROLE_AUTH]
    if explicit:
        return AUTHENTICATION_OK if any(r.get("ok") for r in explicit) else AUTHENTICATION_FAILED
    if status == "AUTH_FAILED":
        return AUTHENTICATION_FAILED
    # Token-only providers (Upstox Analytics Token) have no auth call: authentication is
    # evidenced by any data/instrument/ws-authorize request succeeding, refuted by 401 only.
    others = [r for r in reqs if _role(r) != ROLE_AUTH]
    if any(r.get("ok") for r in others):
        return AUTHENTICATION_OK
    if any(_http(r) == 401 for r in others):
        return AUTHENTICATION_FAILED
    return NOT_TESTED


def classify_instruments(result: dict[str, Any]) -> str:
    reqs = [r for r in result.get("requests", []) if _role(r) == ROLE_INSTRUMENT]
    if not reqs and not result.get("instrument_resolution"):
        return NOT_TESTED
    res = result.get("instrument_resolution", [])
    selected = [x for x in res if x.get("selected_instrument") or x.get("instrument_key")]
    if res and len(selected) == len(res):
        return INSTRUMENT_RESOLUTION_OK
    return INSTRUMENT_RESOLUTION_FAILED


def classify_rest(result: dict[str, Any]) -> str:
    reqs = [r for r in result.get("requests", []) if _role(r) == ROLE_REST]
    if not reqs:
        return NOT_TESTED
    ok = sum(1 for r in reqs if r.get("ok"))
    if ok == len(reqs):
        return REST_DATA_OK
    return REST_DATA_PARTIAL if ok else REST_DATA_BLOCKED


def classify_ws_auth(result: dict[str, Any]) -> str:
    reqs = [r for r in result.get("requests", []) if _role(r) == ROLE_WS_AUTH]
    if not reqs:
        return NOT_TESTED
    return WEBSOCKET_AUTH_OK if any(r.get("ok") for r in reqs) else WEBSOCKET_AUTH_FAILED


def derive_session_state(segment_status: dict[str, str] | None) -> str:
    status = (segment_status or {}).get("NSE_EQ")
    if status is None:
        return "UNKNOWN"
    if status in _NSE_ACTIVE:
        return "ACTIVE"
    if status in _NSE_CLOSED:
        return "AFTER_HOURS_OR_CLOSED"
    if status in _NSE_PRE:
        return "PRE_OPEN"
    if status in _NSE_AUCTION:
        return "CLOSING_AUCTION"
    return "UNKNOWN"


def summarize_frames(frames: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarise decoded frames. Each frame: {"received_monotonic": float, "decoded": dict}.

    Reports observations only. It sets no freshness threshold and makes no quality verdict.
    """
    market_info = 0
    data_frames = 0
    per_instrument: dict[str, int] = {}
    segment_status: dict[str, str] = {}
    current_ts: set[int] = set()
    ltps: dict[str, list[float]] = {}
    empty_depth = 0
    decode_errors = 0
    times: list[float] = []
    for fr in frames:
        dec = fr.get("decoded") or {}
        if "decode_error" in dec or "text_frame" in dec:
            decode_errors += "decode_error" in dec
            continue
        feeds = dec.get("feeds") or {}
        info = (dec.get("marketInfo") or {}).get("segmentStatus")
        if info:
            market_info += 1
            segment_status.update({str(k): str(v) for k, v in info.items()})
        if feeds:
            data_frames += 1
            times.append(float(fr.get("received_monotonic", 0.0)))
            if isinstance(dec.get("currentTs"), int):
                current_ts.add(dec["currentTs"])
            for key, feed in feeds.items():
                per_instrument[key] = per_instrument.get(key, 0) + 1
                ff = ((feed or {}).get("fullFeed") or {}).get("marketFF") or {}
                ltp = (ff.get("ltpc") or {}).get("ltp")
                if isinstance(ltp, (int, float)):
                    ltps.setdefault(key, []).append(float(ltp))
                for q in (ff.get("marketLevel") or {}).get("bidAskQuote", []) or []:
                    if not (q.get("bidQ") or q.get("askQ") or q.get("bidP") or q.get("askP")):
                        empty_depth += 1
    gaps = [b - a for a, b in zip(times, times[1:], strict=False)]
    return {
        "market_info_frame_count": market_info,
        "market_data_frame_count": data_frames,
        "decode_error_count": decode_errors,
        "per_instrument_frame_count": per_instrument,
        "segment_status_observed": segment_status,
        "market_session_state": derive_session_state(segment_status),
        "distinct_current_ts_count": len(current_ts),
        "ltp_change_count": {
            k: sum(1 for a, b in zip(v, v[1:], strict=False) if a != b) for k, v in ltps.items()
        },
        "empty_depth_level_count": empty_depth,
        "message_interval_seconds": (
            {
                "min": min(gaps),
                "median": statistics.median(gaps),
                "max": max(gaps),
                "count": len(gaps),
            }
            if gaps
            else None
        ),
        "note": "Observations only. No freshness/quality threshold has been applied.",
    }


def classify_stream(result: dict[str, Any]) -> tuple[str, str]:
    """Return (connection_status, payload_status) for a provider result's stream block."""
    stream = result.get("stream") or {}
    status = str(stream.get("status", "NOT_REQUESTED"))
    if status in {"NOT_REQUESTED", "SKIPPED_BY_DURATION", "SKIPPED_NEEDS_SCRIPT_CODES"}:
        return NOT_TESTED, NOT_TESTED
    if status in {"AUTH_FAILED"}:
        return WEBSOCKET_AUTH_FAILED, NOT_TESTED
    if status == "FAILED":
        return WEBSOCKET_FAILED, NOT_TESTED
    summary = stream.get("summary") or {}
    data_frames = summary.get("market_data_frame_count")
    if data_frames is None:  # legacy report: only frame_count
        data_frames = stream.get("frame_count", 0)
    if not data_frames:
        return WEBSOCKET_CONNECTED, WEBSOCKET_CONNECTED_NO_PAYLOAD
    state = summary.get("market_session_state", "UNKNOWN")
    if state == "ACTIVE" and summary.get("distinct_current_ts_count", 0) >= 2:
        return WEBSOCKET_CONNECTED, ACTIVE_SESSION_DATA_OBSERVED
    if state in {"AFTER_HOURS_OR_CLOSED", "PRE_OPEN"}:
        return WEBSOCKET_CONNECTED, AFTER_HOURS_FEED_PAYLOAD_OBSERVED
    return WEBSOCKET_CONNECTED, FEED_PAYLOAD_OBSERVED_SESSION_UNKNOWN


def overall_status(dims: dict[str, str]) -> str:
    """Overall technical+rights status. Never QUALIFIED without confirmed rights AND a
    human-reviewed active-session verification."""
    if dims["authentication"] in {
        NOT_TESTED,
        MISSING_CREDENTIALS,
        AUTHENTICATION_FAILED,
        ACCOUNT_VERIFICATION_PENDING,
    }:
        return NOT_QUALIFIED
    if dims["rest_data"] in {REST_DATA_BLOCKED, NOT_TESTED}:
        return NOT_QUALIFIED
    if (
        dims["active_session_quality"] == ACTIVE_SESSION_STREAM_VERIFIED
        and dims["use_rights"] == USE_RIGHTS_CONFIRMED
        and dims["rest_data"] == REST_DATA_OK
    ):
        return QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH
    payload = dims["websocket_payload"]
    if dims["rest_data"] == REST_DATA_OK and payload in {
        AFTER_HOURS_FEED_PAYLOAD_OBSERVED,
        ACTIVE_SESSION_DATA_OBSERVED,
        FEED_PAYLOAD_OBSERVED_SESSION_UNKNOWN,
    }:
        return PROVISIONAL_PRIMARY_CANDIDATE
    return PROVISIONAL_CANDIDATE


def qualify(
    result: dict[str, Any],
    *,
    use_rights: str = USE_RIGHTS_PENDING,
    active_session_review: str = ACTIVE_SESSION_QUALITY_PENDING,
) -> dict[str, str]:
    """Separate status dimensions for one provider result. Never a single Boolean."""
    ws_conn, ws_payload = classify_stream(result)
    dims = {
        "authentication": classify_auth(result),
        "instrument_resolution": classify_instruments(result),
        "rest_data": classify_rest(result),
        "websocket_authorization": classify_ws_auth(result),
        "websocket_connection": ws_conn,
        "websocket_payload": ws_payload,
        "active_session_quality": active_session_review,
        "use_rights": use_rights,
    }
    dims["overall"] = overall_status(dims)
    return dims


_RANK = {  # best-evidence-wins ordering per dimension, for merging several runs
    "authentication": [AUTHENTICATION_FAILED, NOT_TESTED, MISSING_CREDENTIALS, AUTHENTICATION_OK],
    "instrument_resolution": [INSTRUMENT_RESOLUTION_FAILED, NOT_TESTED, INSTRUMENT_RESOLUTION_OK],
    "rest_data": [REST_DATA_BLOCKED, NOT_TESTED, REST_DATA_PARTIAL, REST_DATA_OK],
    "websocket_authorization": [WEBSOCKET_AUTH_FAILED, NOT_TESTED, WEBSOCKET_AUTH_OK],
    "websocket_connection": [WEBSOCKET_FAILED, NOT_TESTED, WEBSOCKET_CONNECTED],
    "websocket_payload": [
        NOT_TESTED,
        WEBSOCKET_CONNECTED_NO_PAYLOAD,
        FEED_PAYLOAD_OBSERVED_SESSION_UNKNOWN,
        AFTER_HOURS_FEED_PAYLOAD_OBSERVED,
        ACTIVE_SESSION_DATA_OBSERVED,
    ],
}


def merge_runs(
    runs: list[dict[str, str]],
    *,
    use_rights: str = USE_RIGHTS_PENDING,
    active_session_review: str = ACTIVE_SESSION_QUALITY_PENDING,
) -> dict[str, str]:
    """Combine several probe runs (e.g. REST run + after-hours WebSocket run) per dimension."""
    merged: dict[str, str] = {}
    for dim, order in _RANK.items():
        seen = [r[dim] for r in runs if dim in r]
        merged[dim] = (
            max(seen, key=lambda s: order.index(s) if s in order else -1) if seen else NOT_TESTED
        )
    merged["active_session_quality"] = active_session_review
    merged["use_rights"] = use_rights
    merged["overall"] = overall_status(merged)
    return merged


_URL_RE = re.compile(r"wss?://[^\s\"'<>]+", re.I)
_QS_RE = re.compile(
    r"(?i)([?&](?:code|token|access_token|apisession|api_session|session_token|sessiontoken|"
    r"requestid)=)[^&\s\"'<>]+"
)
_BEARER_RE = re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]+")
_SENSITIVE_KEYS = {
    "token",
    "accesstoken",
    "authorization",
    "apikey",
    "apisecret",
    "secret",
    "secretkey",
    "sessiontoken",
    "apisession",
    "xsessiontoken",
    "xappkey",
    "xchecksum",
    "checksum",
    "authorizedredirecturi",
    "cookie",
    "setcookie",
    "proxyauthorization",
    "totp",
    "totpsecret",
}
REDACTED = "<REDACTED>"
REDACTED_URL = "<REDACTED_ONE_TIME_WEBSOCKET_URL>"


def redact_text(text: str) -> str:
    text = _URL_RE.sub(REDACTED_URL, text)
    text = _QS_RE.sub(lambda m: m.group(1) + REDACTED, text)
    return _BEARER_RE.sub(lambda m: m.group(1) + REDACTED, text)


def redact(value: Any, key: str = "") -> Any:
    """Recursively redact credentials and one-time authorization URLs."""
    if key.lower().replace("-", "").replace("_", "") in _SENSITIVE_KEYS:
        return REDACTED_URL if key.lower().replace("_", "") == "authorizedredirecturi" else REDACTED
    if isinstance(value, dict):
        return {str(k): redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, key) for v in value]
    if isinstance(value, str):
        return redact_text(value)
    return value
