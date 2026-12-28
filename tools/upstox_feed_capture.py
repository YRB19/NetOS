"""Composition script (Slice 13B): capture or replay an Upstox V3 feed through the neutral\
 pipeline.

    # during an NSE session (read-only; token from UPSTOX_ANALYTICS_TOKEN or the Keychain):
    python tools/upstox_feed_capture.py capture --out data/live/captures/in_2026-11-16.ndjson \\
        --keys \"NSE_EQ|INE002A01018,NSE_EQ|INE467B01029,NSE_EQ|INE009A01021\" \\
        --ids RELIANCE,TCS,INFY --seconds 300 --max-silence-seconds 30 --reconnect-attempts 3\
 --backoff 1,2,5
    # offline, any time:
    python tools/upstox_feed_capture.py replay --in data/live/captures/in_2026-11-16.ndjson\
 --keys ... --ids ...

No threshold has a default: --max-silence-seconds and --reconnect-attempts are mandatory because\
 they must be
chosen from an active-session capture. This script cannot place orders; the token is read-only\
 (Analytics Token).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC as UTC
from datetime import datetime as datetime
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data.live.capture import FrameCaptureWriter, read_capture  # noqa: E402
from data.live.feed_contract import FeedFrame as FeedFrame  # noqa: E402
from data.live.feed_contract import FeedSupervisor, ReconnectPolicy
from data.live.feed_pipeline import FeedPipeline  # noqa: E402
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper  # noqa: E402
from markets.lane import DataProvenance  # noqa: E402
from tools.local_credentials import upstox_token  # noqa: E402


def summarize(pipe: FeedPipeline) -> dict:
    quotes = [q for r in pipe.results for q in r.quotes]
    rej: dict[str, int] = {}
    for r in pipe.results:
        for x in r.rejections:
            rej[x.reason] = rej.get(x.reason, 0) + 1
    per: dict[str, list] = {}
    for q in quotes:
        per.setdefault(q.instrument_id, []).append(q)
    gaps = [
        (b.available_time - a.available_time).total_seconds()
        for qs in per.values()
        for a, b in zip(qs, qs[1:], strict=False)
    ]
    return {
        "frames": len(pipe.results),
        "quotes": len(quotes),
        "rejections": rej,
        "unknown_fields": sum(r.unknown_field_count for r in pipe.results),
        "sessions_seen": sorted(
            {e.provider_status for r in pipe.results for e in r.session_events}
        ),
        "per_instrument_quotes": {k: len(v) for k, v in per.items()},
        "ltp_changes": {
            k: sum(1 for a, b in zip(v, v[1:], strict=False) if a.ltp != b.ltp)
            for k, v in per.items()
        },
        "empty_depth_levels": sum(1 for q in quotes for lv in q.depth if lv.empty),
        "inter_arrival_seconds": (
            {"min": min(gaps), "max": max(gaps), "mean": sum(gaps) / len(gaps), "n": len(gaps)}
            if gaps
            else None
        ),
        "transport_events": [e.kind.value for e in pipe.supervisor.events],
        ("note"): (
            "Observations only; no quality threshold applied. Operator review required (13A gate)."
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("mode", choices=["capture", "replay"])
    ap.add_argument("--keys", required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--out")
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--seconds", type=int)
    ap.add_argument("--max-silence-seconds", type=float, required=True)
    ap.add_argument("--reconnect-attempts", type=int, default=None)
    ap.add_argument("--backoff", default="")
    a = ap.parse_args()
    keys, ids = a.keys.split(","), a.ids.split(",")
    if len(keys) != len(ids):
        ap.error("--keys and --ids must have equal length")
    inst = {k: InstrumentRef(i) for k, i in zip(keys, ids, strict=False)}
    sup = FeedSupervisor(timedelta(seconds=a.max_silence_seconds))
    if a.mode == "replay":
        if not a.inp:
            ap.error("--in required")
        pipe = FeedPipeline(UpstoxV3Mapper(inst, DataProvenance.REPLAY), sup)
        pipe.run(read_capture(a.inp))
    else:
        if not (a.out and a.seconds and a.reconnect_attempts is not None):
            ap.error("--out, --seconds and --reconnect-attempts are required for capture")
        from feed_transports.upstox_v3 import (
            UpstoxV3Transport,  # composition is the only place that imports it
        )

        deadline = time.monotonic() + a.seconds
        policy = ReconnectPolicy(
            a.reconnect_attempts, tuple(float(x) for x in a.backoff.split(",") if x)
        )
        transport = UpstoxV3Transport(
            upstox_token,
            keys,
            policy,
            should_stop=lambda: time.monotonic() >= deadline,
        )
        pipe = FeedPipeline(
            UpstoxV3Mapper(inst, DataProvenance.LIVE), sup, FrameCaptureWriter(a.out)
        )
        pipe.run(transport.items())
    print(json.dumps(summarize(pipe), indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
