"""Composition glue (Slice 13C): canonical QuoteObservation -> InternalPaperBroker MarketTick.

Lives in `simulation` (the composition leaf) so the broker never imports the data layer. India lane only:
a quote from another lane, or in another currency, is refused here and again inside the broker.
"""

from __future__ import annotations

from decimal import Decimal

from data.live.quote import QuoteObservation
from markets.lane import MarketLane
from risk_execution.broker.adapters.paper_internal import BookLevel, MarketTick


class LaneMismatch(ValueError):  # noqa: N818
    pass


def _d(x: float | int) -> Decimal:
    return Decimal(str(x))


def quote_to_tick(q: QuoteObservation, lane: MarketLane = MarketLane.IN_EQUITIES) -> MarketTick:
    if q.lane is not lane:
        raise LaneMismatch(f"quote lane {q.lane.value} != broker lane {lane.value}")
    levels = tuple(BookLevel(lv.bid_qty, _d(lv.bid_price), lv.ask_qty, _d(lv.ask_price)) for lv in q.depth)
    return MarketTick(q.instrument_id, q.currency, q.event_time, q.available_time, _d(q.ltp), levels,
                      q.provenance.value, q.source_ref, provider_id=q.provider_id,
                      venue=q.venue, frame_sha256=q.frame_sha256)  # fmt: skip
