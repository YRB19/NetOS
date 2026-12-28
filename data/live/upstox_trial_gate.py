"""Trial-only Upstox gate: regular-session evidence and a declared local receipt clock.

The strict mapper latches UNKNOWN for its lifetime once a pre-open or closing-auction field
appears. The trial instead needs, frame by frame, a NORMAL_OPEN segment status received on
the current connection, continuous-trading hours, and no indicative auction values.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from data.live.feed_contract import FeedFrame, TransportEvent
from data.live.quote import QuoteObservation
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper, count_unknown, decode_frame
from markets.lane import DataProvenance, SessionPhase

# `rp`, the last closing-auction reference price, is left out on purpose: a Sunday capture on
# 27 December 2026 still carried it, so its presence does not show that an auction is running.
INDICATIVE = ("iep", "ieq", "iiqTotal", "iiqM")


def _nonzero(value) -> bool:
    return bool(value.get("value")) if isinstance(value, dict) else bool(value)


class StockFeed:
    """One stock's counts, and the whole feed for a session that has only that stock."""

    def __init__(self, gate: UpstoxTrialGate):
        self._gate = gate
        self.refusals: Counter[str] = Counter()
        self.quotes = 0

    def on_event(self, event: TransportEvent) -> None:
        self._gate.on_event(event)

    def on_frame(self, frame: FeedFrame, now: datetime) -> QuoteObservation | None:
        return next(iter(self._gate.on_frame(frame, now)), None)


class UpstoxTrialGate:
    def __init__(
        self,
        instruments: dict[str, InstrumentRef],
        provenance: DataProvenance,
        *,
        opens_at: datetime,
        closes_at: datetime,
        max_lag: timedelta,
        book_time_basis: str,
    ):
        self._keys = {ref.canonical_id: key for key, ref in instruments.items()}
        self._basis = book_time_basis
        self._open, self._close, self._max_lag = opens_at, closes_at, max_lag
        self._now = opens_at
        self._mapper = UpstoxV3Mapper(
            instruments,
            provenance,
            clock=lambda: self._now,
            max_future_skew=timedelta(0),
        )
        self.status = "UNKNOWN"
        self.stocks = {name: StockFeed(self) for name in self._keys}
        # A refusal that names no stock. With one stock it is simply that stock's.
        only = next(iter(self.stocks.values())) if len(self.stocks) == 1 else None
        self.refusals: Counter[str] = only.refusals if only else Counter()

    def on_event(self, event: TransportEvent) -> None:
        self._mapper.on_transport_event(event)
        self.status = "UNKNOWN"  # a new connection must state the segment status again

    def on_frame(self, frame: FeedFrame, now: datetime) -> list[QuoteObservation]:
        """Regular-session quotes, one per stock at most. Every refusal is counted."""
        self._now = now
        result = self._mapper.map_frame(frame)
        for rejection in result.rejections:
            self.refusals[rejection.reason] += 1
        try:
            decoded = decode_frame(bytes(frame.payload))
        except Exception:  # noqa: BLE001 - an undecodable frame proves nothing about the session
            self.status = "UNKNOWN"
            return []
        info = decoded.get("marketInfo") or {}
        if info:
            segment = (info.get("segmentStatus") or {}).get("NSE_EQ")
            if count_unknown(info):
                self.status = "UNKNOWN"
            elif segment is not None:
                self.status = str(segment)
        accepted = []
        for quote in {q.instrument_id: q for q in result.quotes}.values():
            stock = self.stocks[quote.instrument_id]
            reason = self._refusal(decoded, frame, self._keys[quote.instrument_id])
            if reason:
                stock.refusals[reason] += 1
                continue
            stock.quotes += 1
            accepted.append(
                replace(
                    quote,
                    session=SessionPhase.REGULAR,
                    book_time=frame.receive_time,
                    book_time_basis=self._basis,
                )
            )
        return accepted

    def _refusal(self, decoded: dict, frame: FeedFrame, key: str) -> str | None:
        if self.status != "NORMAL_OPEN":
            return f"SEGMENT_{self.status}"
        if not self._open <= frame.receive_time < self._close:
            return "OUTSIDE_CONTINUOUS_TRADING"
        full = (decoded["feeds"][key].get("fullFeed") or {}).get("marketFF") or {}
        trade = full.get("ltpc") or {}
        if any(_nonzero(full.get(name)) for name in INDICATIVE) or _nonzero(trade.get("iep")):
            return "INDICATIVE_AUCTION_VALUES"
        sent = decoded.get("currentTs")
        if not isinstance(sent, int) or sent <= 0:
            return "NO_PROVIDER_SEND_TIME"
        lag = frame.receive_time - datetime.fromtimestamp(sent / 1000, UTC)
        if abs(lag) > self._max_lag:
            return "PROVIDER_SEND_TIME_TOO_FAR_FROM_RECEIPT"
        return None
