"""Composition glue (Slice 13C): canonical QuoteObservation -> InternalPaperBroker MarketTick.

Lives in `simulation` (the composition leaf) so the broker never imports the data layer. India\
 lane only:
a quote from another lane, or in another currency, is refused here and again inside the broker.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from data.live.quote import QuoteObservation, quote_problems
from markets.lane import MarketLane, SessionPhase
from risk_execution.broker.adapters.paper_internal import BookLevel, MarketTick
from risk_execution.broker.quote_policy import ExecutionQuotePolicy, execution_quote_problems


class LaneMismatch(ValueError):  # noqa: N818
    pass


class ExecutionQuoteRejected(ValueError):
    def __init__(self, problems: tuple[str, ...]) -> None:
        self.problems = problems
        super().__init__(";".join(problems))


def _d(x: float | int) -> Decimal:
    return Decimal(str(x))


def quote_to_tick(
    q: QuoteObservation,
    lane: MarketLane = MarketLane.IN_EQUITIES,
    *,
    policy: ExecutionQuotePolicy | None = None,
    now: datetime | None = None,
) -> MarketTick:
    if lane is not MarketLane.IN_EQUITIES or q.lane is not lane:
        raise LaneMismatch(f"quote lane {q.lane.value} != broker lane {lane.value}")
    try:
        quality = tuple(quote_problems(q))
        levels = tuple(
            BookLevel(lv.bid_qty, _d(lv.bid_price), lv.ask_qty, _d(lv.ask_price)) for lv in q.depth
        )
        tick = MarketTick(
            q.instrument_id,
            q.currency,
            q.event_time,
            q.available_time,
            _d(q.ltp),
            levels,
            q.provenance.value,
            q.source_ref,
            provider_id=q.provider_id,
            venue=q.venue,
            frame_sha256=q.frame_sha256,
            lane=q.lane.value,
            session=q.session.value if isinstance(q.session, SessionPhase) else "UNKNOWN",
            ingestion_time=q.ingestion_time,
            book_time=q.book_time,
            book_time_basis=q.book_time_basis,
            quality_problems=quality,
        )
    except (TypeError, ValueError, AttributeError, ArithmeticError) as error:
        raise ExecutionQuoteRejected(("MALFORMED_CANONICAL_QUOTE",)) from error
    problems = execution_quote_problems(tick, now, policy)
    if problems:
        raise ExecutionQuoteRejected(problems)
    return tick
