"""One-minute bars taken from the provider's own finished candles in the live feed.

Bars sampled from quotes missed brief highs: on 28 December 2026 that put the opening range
1.60 rupees too low and bought 13 minutes early. A minute counts only if its candle arrived
after the minute ended and before the deadline. It is used once it has stopped changing for a
moment, so a prompt candle is judged promptly and a slow one is still waited for: on 29 December
2026 half arrived within 2 seconds and the slowest took 48.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from data.live.quote import QuoteObservation
from domain.models.market_data import MarketData
from research.contamination.point_in_time import AvailabilityBasis, VersionedObservation

MINUTE = timedelta(minutes=1)
INTERVAL = "I1"


class MinuteBars:
    def __init__(self, session_open: datetime, end: datetime, settle: timedelta, wait: timedelta):
        self._open, self._next, self._end = session_open, session_open, end
        self._settle, self._wait = settle, wait
        self._received: dict[datetime, tuple[tuple, datetime]] = {}
        self.final: list[VersionedObservation] = []
        self.missing: list[tuple[datetime, str]] = []
        self.late_corrections = 0
        self.closed_late_by = timedelta(0)  # our own delay in handling the latest minute

    def add(self, quote: QuoteObservation, received: datetime) -> None:
        for candle in quote.candles:
            start = candle.ts
            if candle.interval != INTERVAL or start is None or not self._open <= start < self._end:
                continue
            if received < start + MINUTE:
                continue  # still forming
            # The first live candle can leave its own open, set by the pre-open auction, outside
            # its high and low. Upstox's history widens them to include it, and so does this.
            prices = (candle.open, candle.high, candle.low, candle.close)
            values = (candle.open, max(prices), min(prices), candle.close, candle.volume)
            known = self._received.get(start)
            if start < self._next:
                if known is not None and known[0] != values:
                    self._received[start] = values, received
                    self.late_corrections += 1
            elif received <= self.deadline(start) and (known is None or known[0] != values):
                self._received[start] = values, received

    def deadline(self, start: datetime) -> datetime:
        return start + MINUTE + self._wait

    @property
    def judged_until(self) -> datetime:
        """The deadline of the latest closed minute: every minute up to it has been resolved."""
        return self.deadline(self._next - MINUTE)

    def close_due(self, now: datetime, instrument_id: str, source: str) -> bool:
        """Close, in order, every minute that has settled or run out of time."""
        handled = False
        while self._next < self._end:
            start, known = self._next, self._received.get(self._next)
            due = self.deadline(start)
            if known is not None:
                due = min(due, known[1] + self._settle)
            if now < due:
                break
            self._next += MINUTE
            handled = True
            self.closed_late_by = now - due
            if known is None:
                self.missing.append((start, "NO_PROVIDER_CANDLE"))
                continue
            (opened, high, low, close, volume), received = known
            bar = MarketData(
                instrument_id,
                start,
                opened,
                high,
                low,
                close,
                volume or 0,
                source,
                now,
                f"provider-{start.isoformat()}",
                adjusted=False,
                raw_ref="UPSTOX_V3_I1",
            )
            self.final.append(
                VersionedObservation(
                    bar, available_at=received, basis=AvailabilityBasis.INGESTION_RECORDED
                )
            )
        return handled
