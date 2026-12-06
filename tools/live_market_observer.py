"""Bounded read-only Upstox observation for the local console. Never submits orders."""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests

from domain.models.market_data import MarketData

IST = ZoneInfo("Asia/Kolkata")
KEY = "NSE_EQ|INE002A01018"


def load_local_token(path: Path) -> str:
    names = ("UPSTOX_ANALYTICS_TOKEN", "UPSTOX_ACCESS_TOKEN")
    values = {k: os.environ.get(k, "") for k in names}
    if path.is_file():
        for line in path.read_text().splitlines():
            m = re.match(r"^\s*(?:export\s+)?([A-Z_]+)\s*=\s*(.*)$", line)
            if m and m[1] in names and not values[m[1]]:
                values[m[1]] = m[2].strip().strip("\"'")
    return values[names[0]] or values[names[1]]


def get(session: requests.Session, endpoint: str, **params) -> dict:
    response = session.get("https://api.upstox.com" + endpoint, params=params, timeout=8)
    if response.status_code != 200:
        raise ValueError(f"provider HTTP {response.status_code}")
    body = response.json()
    if body.get("status") != "success":
        raise ValueError("provider reported unsuccessful response")
    return body["data"]


def describe_candles(rows: list, received_at: datetime) -> dict:
    """Descriptive final-vintage view, with no historical availability assertion."""
    bars = []
    for row in rows:
        timestamp = datetime.fromisoformat(row[0]).astimezone(UTC)
        if timestamp.astimezone(IST).date() != received_at.astimezone(IST).date():
            continue
        if timestamp + timedelta(minutes=1) > received_at:
            continue
        bars.append(
            MarketData(
                "INE002A01018",
                timestamp,
                *map(float, row[1:5]),
                int(row[5]),
                "UPSTOX_REST_V3",
                received_at,
                "unqualified-intraday-observation",
            )
        )
    bars.sort(key=lambda b: b.timestamp)
    opening = [
        b for b in bars if "09:15" <= b.timestamp.astimezone(IST).strftime("%H:%M") < "09:30"
    ]
    expected = (
        datetime.combine(received_at.astimezone(IST).date(), datetime.min.time(), IST)
        .replace(hour=9, minute=15)
        .astimezone(UTC)
    )
    complete = [b.timestamp for b in opening] == [
        expected + timedelta(minutes=i) for i in range(15)
    ]
    high = max((b.high for b in opening), default=None) if complete else None
    low = min((b.low for b in opening), default=None) if complete else None
    trigger = next(
        (
            b
            for b in bars
            if high is not None
            and "09:30" <= b.timestamp.astimezone(IST).strftime("%H:%M") < "11:00"
            and b.close > high
        ),
        None,
    )
    return {
        "kind": "DESCRIPTIVE_FINAL_VINTAGE",
        "backtest_performed": False,
        "historical_availability": "UNKNOWN",
        "timestamp_semantics": "BAR_START_ASSUMED_UNQUALIFIED",
        "bar_count": len(bars),
        "opening_range_complete": complete,
        "range_high": high,
        "range_low": low,
        "first_breakout": (
            {"timestamp": trigger.timestamp.isoformat(), "close": trigger.close}
            if trigger
            else None
        ),
        "chart": [{"time": b.timestamp.isoformat(), "close": b.close} for b in bars],
        "note": (
            "Today's retrieved candles; hindsight description only. "
            "No past fill or strategy return inferred."
        ),
    }


def write_snapshot(root: Path, snapshot: dict) -> None:
    temporary = root / "market-observation.pending"
    with temporary.open("w") as handle:
        json.dump(snapshot, handle, allow_nan=False)
    os.chmod(temporary, 0o600)
    temporary.replace(root / "market-observation.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--credentials", type=Path, required=True)
    parser.add_argument("--seconds", type=int, required=True)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 1800:
        parser.error("seconds must be in [1, 1800]")
    args.root.mkdir(mode=0o700, parents=True, exist_ok=True)
    token = load_local_token(args.credentials)
    if not token:
        print("Upstox credential unavailable; no connection attempted")
        return 2
    session = requests.Session()
    session.headers.update({"Authorization": "Bearer " + token, "Accept": "application/json"})
    deadline = time.monotonic() + args.seconds
    theory = None
    count = 0
    while time.monotonic() < deadline:
        started = datetime.now(UTC)
        snapshot = {
            "schema": "netos-market-observation-v1",
            "provider": "UPSTOX",
            "symbol": "RELIANCE",
            "instrument_key": KEY,
            "provenance": "REAL_PROVIDER_DATA",
            "execution_authorized": False,
            "paper_trades": [],
            "virtual_budget_INR": "10000",
            "paper_status": (
                "BLOCKED: actual-feed intraday composition "
                "and signed operator session not configured"
            ),
            "requested_at": started.isoformat(),
            "poll_interval_seconds": 10,
        }
        try:
            market = get(session, "/v2/market/status/NSE")
            quotes = get(session, "/v2/market-quote/quotes", instrument_key=KEY)
            q = next(v for v in quotes.values() if v.get("instrument_token") == KEY)
            if theory is None:
                candles = get(
                    session, f"/v3/historical-candle/intraday/{quote(KEY, safe='')}/minutes/1"
                )
                theory = describe_candles(candles.get("candles", []), datetime.now(UTC))
            count += 1
            snapshot.update(
                {
                    "connection": "CONNECTED",
                    "market": market,
                    "quote": q,
                    "research": theory,
                    "successful_polls": count,
                }
            )
        except (requests.RequestException, ValueError, KeyError, StopIteration, TypeError) as error:
            snapshot.update(
                {
                    "connection": "ERROR",
                    "error_type": type(error).__name__,
                    "successful_polls": count,
                }
            )
        snapshot["received_at"] = datetime.now(UTC).isoformat()
        snapshot["observer_running"] = True
        write_snapshot(args.root, snapshot)
        with (args.root / "observations.ndjson").open("a") as handle:
            handle.write(json.dumps(snapshot, allow_nan=False) + "\n")
        time.sleep(min(10, max(0, deadline - time.monotonic())))
    snapshot["observer_running"] = False
    snapshot["stopped_at"] = datetime.now(UTC).isoformat()
    write_snapshot(args.root, snapshot)
    session.close()
    print(f"Read-only observation finished: {count} successful polls; no orders")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
