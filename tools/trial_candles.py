"""Candles for the console, read from a trial recording by a separate program.

    python -m tools.trial_candles --date 2026-12-28

It only reads `frames.ndjson`, so it cannot disturb a running session. Finished minutes use
Upstox's own one-minute candle; the minute still forming is sampled from received prices.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import time
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from data.live.feed_contract import FeedFrame, TransportEvent, TransportEventKind
from data.live.quote import QuoteObservation
from markets.lane import DataProvenance
from simulation.trial_paper.config import BookConfig, TrialConfig
from tools.trial_paper import ROOT, build_gate, load_config

SCHEMA = "netos-trial-candles-v2"
MINUTE = timedelta(minutes=1)


class Candles:
    """One stock's candles."""

    def __init__(self, session_open: datetime):
        self._open = session_open
        self._sampled: dict[datetime, list[float]] = {}
        self._provider: dict[datetime, list[float]] = {}

    def quote(self, quote: QuoteObservation, received: datetime) -> None:
        this_minute = received.replace(second=0, microsecond=0)
        for candle in quote.candles:
            # Only a minute that has ended: the provider's own candle for it is then complete.
            if candle.interval == "I1" and candle.ts and self._open <= candle.ts < this_minute:
                self._provider[candle.ts] = [candle.open, candle.high, candle.low, candle.close]
        start = quote.event_time.replace(second=0, microsecond=0)
        if start < self._open:
            return
        bar = self._sampled.setdefault(start, [quote.ltp] * 4)
        bar[1:] = [max(bar[1], quote.ltp), min(bar[2], quote.ltp), quote.ltp]

    def rows(self) -> list[list]:
        """[start, open, high, low, close, from Upstox]"""
        merged = {**self._sampled, **self._provider}
        return [[t.isoformat(), *merged[t], t in self._provider] for t in sorted(merged)]


class Recording:
    """Every stock's candles, from the lines of one recording."""

    def __init__(self, config: TrialConfig | BookConfig):
        book = isinstance(config, BookConfig)
        clock = config.clock if book else config
        stocks = config.stocks if book else (config.stock,)
        self._gate = build_gate(clock, stocks, DataProvenance.REPLAY)
        self.stocks = {s.symbol: Candles(clock.session_open) for s in stocks}

    def item(self, body: dict) -> None:
        if body["kind"] != "frame":
            at = datetime.fromisoformat(body["at"])
            kind = TransportEventKind(body["event"])
            self._gate.on_event(TransportEvent(kind, at, body["run_id"], body["detail"]))
            return
        at = datetime.fromisoformat(body["receive_time"])
        payload = base64.b64decode(body["payload_b64"])
        for quote in self._gate.on_frame(FeedFrame(at, payload, body["run_id"], body["seq"]), at):
            self.stocks[quote.instrument_id].quote(quote, at)


def new_lines(path: Path, offset: int) -> tuple[list[str], int]:
    """Complete lines after `offset`; a line still being written waits for the next look."""
    if not path.exists():
        return [], offset
    with path.open("rb") as recording:
        recording.seek(offset)
        whole = recording.read().rpartition(b"\n")[0]
    return whole.decode("utf-8").splitlines(), offset + len(whole) + bool(whole)


def write(path: Path, stocks: dict[str, Candles]) -> None:
    body = {
        "schema": SCHEMA,
        "updated_at": datetime.now(UTC).isoformat(),
        "stocks": {name: candles.rows() for name, candles in stocks.items()},
    }
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(body), encoding="utf-8")
    os.chmod(draft, 0o600)
    os.replace(draft, path)


def updates(folder: Path, recording: Recording) -> Iterator[int]:
    offset = 0
    while True:
        lines, offset = new_lines(folder / "frames.ndjson", offset)
        for line in lines:
            recording.item(json.loads(line)["body"])
        if lines:
            write(folder / "candles.json", recording.stocks)
        yield len(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build chart candles from a trial recording.")
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--record-only", action="store_true")
    args = parser.parse_args(argv)
    config = load_config(args.date)
    folder = ROOT / (args.date.isoformat() + ("-record" if args.record_only else ""))
    if not folder.is_dir():
        print("That session has not been started.")
        return 2
    for _ in updates(folder, Recording(config)):
        if datetime.now(UTC) > config.at(15, 36):
            return 0
        time.sleep(1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
