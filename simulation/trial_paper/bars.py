"""One-minute bars taken from the provider's own finished candles in the live feed.

Bars sampled from quotes missed brief highs: on 28 December 2026 that put the opening range
1.60 rupees too low and bought 13 minutes early. A minute counts only if its candle arrived
after the minute ended and before the decision; a later correction replaces it until then.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from data.live.quote import QuoteObservation
from domain.models.market_data import MarketData
from research.contamination.point_in_time import AvailabilityBasis, VersionedObservation

MINUTE = timedelta(minutes=1)
INTERVAL = "I1"


class MinuteBars:
    def __init__(self, session_open: datetime, end: datetime, settle: timedelta):
        self._open, self._next, self._end, self._settle = session_open, session_open, end, settle
        self._received: dict[datetime, tuple] = {}
        self.final: list[VersionedObservation] = []
        self.missing: list[tuple[datetime, str]] = []
        self.late_corrections = 0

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
            if start >= self._next:
                self._received[start] = values
            elif self._received.get(start) not in (None, values):
                self._received[start] = values
                self.late_corrections += 1

    def close_due(self, now: datetime, instrument_id: str, source: str) -> bool:
        """Close every minute whose settling time has passed; True when any was handled."""
        handled = False
        while self._next < self._end and now >= self._next + MINUTE + self._settle:
            start, values = self._next, self._received.get(self._next)
            self._next += MINUTE
            handled = True
            if values is None:
                self.missing.append((start, "NO_PROVIDER_CANDLE"))
                continue
            opened, high, low, close, volume = values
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
                    bar, available_at=now, basis=AvailabilityBasis.INGESTION_RECORDED
                )
            )
        return handled
