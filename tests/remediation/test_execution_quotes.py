"""F03: execution must retain quality, session and distinct clock evidence."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from data.live.feed_contract import FeedFrame
from data.live.quote import DepthLevel, QuoteObservation
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper
from markets.cost_registry import neutral_cost_model
from markets.lane import DataProvenance, MarketLane, SessionPhase
from risk_execution.broker.adapters.paper_internal import InternalPaperBroker, InternalPaperConfig
from simulation.multi_market.paper_feed import ExecutionQuoteRejected, quote_to_tick
from tests.slice13b import pb
from tests.slice13b.test_upstox_mapper import KEY, LTT_MS, RECV
from tests.slice13c.test_internal_paper_broker import (
    A0,
    T0,
    TEST_QUOTE_POLICY,
    A,
    at,
    broker,
    lv,
    req,
    tick,
)


def raw_broker(policy=TEST_QUOTE_POLICY, assumptions=A0):
    paper = InternalPaperBroker(
        InternalPaperConfig(
            "synthetic-quote-gate", Decimal(1000000), assumptions, quote_policy=policy
        ),
        neutral_cost_model(MarketLane.IN_EQUITIES),
    )
    paper.set_simulated_time(T0)
    session = paper.authenticate()
    paper.place_order(session, req("quote-gate"))
    return paper, session


def canonical(**changes):
    quote = QuoteObservation(
        MarketLane.IN_EQUITIES,
        "synthetic",
        A,
        A,
        "NSE",
        at(0.995),
        at(1),
        at(1),
        100.0,
        "INR",
        DataProvenance.SYNTHETIC,
        depth=(DepthLevel(20, 99.0, 20, 100.0),),
        session=SessionPhase.REGULAR,
        source_ref="synthetic:1",
        book_time=at(0.995),
        book_time_basis="SYNTHETIC_DECLARED",
    )
    return replace(quote, **changes)


def test_crossed_book_cannot_fill_a_paper_order():
    paper, session = broker()
    paper.place_order(session, req("crossed"))
    assert paper.on_tick(tick(1, [lv(20, 101, 20, 100)])) == ()
    assert paper.paper_fills == []


def test_receipt_does_not_prove_freshness_of_an_unknown_book_clock():
    paper, session = broker()
    paper.place_order(session, req("unknown-age"))
    quote = tick(1, [lv(20, 99, 20, 100)])
    quote = replace(quote, event_time=quote.event_time - timedelta(days=1), book_time=None)
    assert paper.on_tick(quote) == ()
    assert paper.paper_fills == []


@pytest.mark.parametrize("session", ["CLOSED", "PRE_MARKET", "POST_MARKET", "UNKNOWN", None])
def test_direct_broker_rejects_sessions_even_with_a_valid_book(session):
    paper, _ = raw_broker()
    quote = replace(tick(1, [lv(20, 99, 20, 100)]), session=session)
    assert paper.on_tick(quote, now=at(1)) == ()
    assert "EXECUTION_SESSION_NOT_REGULAR" in paper.rejected_ticks[-1][1]
    assert paper.paper_fills == []


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"book_time": None}, "BOOK_TIME_REQUIRED"),
        ({"book_time_basis": "UNKNOWN"}, "BOOK_TIME_BASIS_NOT_PERMITTED"),
        ({"book_time": at(2)}, "BOOK_AFTER_RECEIVE"),
        ({"event_time": at(2)}, "EXECUTION_TIMESTAMP_ORDER"),
        ({"available_time": at(2)}, "EXECUTION_TIMESTAMP_ORDER"),
        ({"ingestion_time": at(2)}, "EXECUTION_TIMESTAMP_ORDER"),
        ({"ingestion_time": at(0)}, "EXECUTION_TIMESTAMP_ORDER"),
        ({"quality_problems": ("INVALID_SOURCE",)}, "QUOTE_QUALITY_REJECTED"),
        ({"lane": "US_EQUITIES"}, "EXECUTION_LANE_OR_CURRENCY"),
        ({"instrument_id": "OTHER"}, "EXECUTION_INSTRUMENT_NOT_PERMITTED"),
        ({"venue": "UNKNOWN"}, "EXECUTION_VENUE_NOT_PERMITTED"),
        ({"provenance": "UNKNOWN"}, "EXECUTION_PROVENANCE_UNKNOWN"),
        ({"provenance": "LIVE"}, "SYNTHETIC_BOOK_TIME_ON_NON_SYNTHETIC_QUOTE"),
    ],
)
def test_direct_broker_rechecks_context_and_chronology(changes, reason):
    paper, _ = raw_broker()
    before = paper.ledger_snapshot()
    assert paper.on_tick(replace(tick(1, [lv(20, 99, 20, 100)]), **changes), now=at(1)) == ()
    assert reason in paper.rejected_ticks[-1][1]
    assert paper.ledger_snapshot() == before


@pytest.mark.parametrize(
    "price", [Decimal("NaN"), Decimal("Infinity"), Decimal(0), Decimal(-1), True]
)
def test_invalid_ltp_cannot_reach_booking(price):
    paper, _ = raw_broker()
    assert paper.on_tick(replace(tick(1, [lv(20, 99, 20, 100)]), ltp=price), now=at(1)) == ()
    assert "LTP_INVALID" in paper.rejected_ticks[-1][1]


@pytest.mark.parametrize(
    "levels",
    [
        (lv(20, 101, 20, 100),),
        (lv(20, 99, 20, 100), lv(20, 101, 20, 102)),
        (lv(20, 99, 20, 102), lv(20, 98, 20, 101)),
        (lv(20, 99, -1, 100),),
        (lv(20, 99, 1.5, 100),),
        (lv(20, 99, True, 100),),
        (lv(20, 99, 20, 0),),
        (lv(20, 99, 20, "NaN"),),
        (lv(20, 99, 20, "Infinity"),),
    ],
)
def test_malformed_or_unordered_depth_cannot_reach_booking(levels):
    paper, _ = raw_broker()
    assert paper.on_tick(replace(tick(1, []), levels=levels), now=at(1)) == ()
    assert paper.rejected_ticks
    assert paper.paper_fills == []


def test_no_default_policy_or_processing_clock_can_authorize_execution():
    quote = tick(1, [lv(20, 99, 20, 100)])
    paper, _ = raw_broker(policy=None)
    assert paper.on_tick(quote, now=at(1)) == ()
    assert "QUOTE_POLICY_REQUIRED" in paper.rejected_ticks[-1][1]
    paper, _ = raw_broker()
    assert paper.on_tick(quote) == ()
    assert "EXECUTION_TIME_REQUIRED" in paper.rejected_ticks[-1][1]
    with pytest.raises(ExecutionQuoteRejected, match="QUOTE_POLICY_REQUIRED"):
        quote_to_tick(canonical(), now=at(1))


def test_fresh_book_with_old_last_trade_can_fill_without_ltp_fallback():
    paper, _ = raw_broker()
    quote = replace(tick(1, [lv(20, 109, 20, 110)]), event_time=at(1) - timedelta(days=1))
    reports = paper.on_tick(quote, now=at(1))
    assert len(reports) == 1
    assert reports[0].fill.price == 110
    assert paper.verify_ledger() == []


def test_fresh_transport_does_not_hide_old_book_or_long_delivery_lag():
    quote = replace(tick(1, [lv(20, 99, 20, 100)]), book_time=at(-40))
    paper, _ = raw_broker()
    assert paper.on_tick(quote, now=at(1)) == ()
    assert "BOOK_STALE" in paper.rejected_ticks[-1][1]
    policy = replace(TEST_QUOTE_POLICY, max_book_delivery_lag=timedelta(seconds=1))
    paper, _ = raw_broker(policy=policy)
    quote = replace(quote, book_time=at(-1))
    assert paper.on_tick(quote, now=at(1)) == ()
    assert "BOOK_DELIVERY_LATE" in paper.rejected_ticks[-1][1]


def test_delayed_consumption_is_rechecked_and_fill_evidence_keeps_all_clocks():
    converted = quote_to_tick(canonical(), policy=TEST_QUOTE_POLICY, now=at(1))
    paper, _ = raw_broker()
    assert paper.on_tick(converted, now=at(32)) == ()
    assert "RECEIVE_STALE" in paper.rejected_ticks[-1][1]
    paper, _ = raw_broker()
    reports = paper.on_tick(converted, now=at(2))
    assert len(reports) == 1
    assert reports[0].fill.timestamp == at(2)
    evidence = paper.paper_fills[0]
    assert evidence.quote_available_time == at(1)
    assert evidence.book_time == at(0.995)
    assert evidence.book_time_basis == "SYNTHETIC_DECLARED"
    assert evidence.quote_policy_hash == TEST_QUOTE_POLICY.content_hash()


def test_ltp_fallback_has_its_own_freshness_bound():
    paper, _ = raw_broker(assumptions=replace(A0, allow_ltp_fallback=True))
    quote = replace(tick(1, []), event_time=at(-40))
    assert paper.on_tick(quote, now=at(1)) == ()
    assert "LTP_STALE_FOR_FALLBACK" in paper.rejected_ticks[-1][1]
    # A valid book side does not require a recent trade, even with fallback enabled.
    paper, _ = raw_broker(assumptions=replace(A0, allow_ltp_fallback=True))
    assert len(paper.on_tick(replace(quote, levels=(lv(20, 99, 20, 100),)), now=at(1))) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"session": SessionPhase.CLOSED},
        {"session": SessionPhase.UNKNOWN},
        {"ltp": float("nan")},
        {"depth": (DepthLevel(20, 101, 20, 100),)},
        {"book_time": None},
        {"book_time_basis": "UNKNOWN"},
        {"book_time": at(-40)},
        {"ingestion_time": at(2)},
    ],
)
def test_conversion_rejects_inadmissible_canonical_quotes(changes):
    with pytest.raises(ExecutionQuoteRejected):
        quote_to_tick(canonical(**changes), policy=TEST_QUOTE_POLICY, now=at(1))


def test_unqualified_mapper_does_not_invent_a_book_clock_from_receipt_or_last_trade():
    mapper = UpstoxV3Mapper({KEY: InstrumentRef(A)}, DataProvenance.REPLAY, clock=lambda: RECV)
    payload = pb.response(
        {KEY: pb.feed(100.0, LTT_MS, depth=[(20, 99.0, 20, 100.0)])},
        info={"NSE_EQ": 1},
        ts=int(RECV.timestamp() * 1000),
    )
    quote = mapper.map_frame(FeedFrame(RECV, payload, "regression", 1)).quotes[0]
    assert quote.book_time is None
    assert quote.book_time_basis == "UNKNOWN"
    with pytest.raises(ExecutionQuoteRejected, match="BOOK_TIME_REQUIRED"):
        quote_to_tick(quote, policy=TEST_QUOTE_POLICY, now=quote.ingestion_time)


def test_policy_identity_changes_with_thresholds_and_no_production_limits_are_supplied():
    changed = replace(TEST_QUOTE_POLICY, max_book_age=timedelta(seconds=1))
    assert changed.content_hash() != TEST_QUOTE_POLICY.content_hash()
    for changes in (
        {"max_receive_age": timedelta(seconds=-1)},
        {"allowed_book_time_bases": frozenset({"RECEIPT"})},
        {"permitted_instruments": frozenset()},
    ):
        with pytest.raises(ValueError):
            replace(TEST_QUOTE_POLICY, **changes)


def test_broker_policy_is_authoritative_after_a_more_permissive_conversion():
    converted = quote_to_tick(canonical(), policy=TEST_QUOTE_POLICY, now=at(1))
    strict = replace(TEST_QUOTE_POLICY, max_book_age=timedelta(seconds=1))
    paper, _ = raw_broker(policy=strict)
    assert paper.on_tick(converted, now=at(2)) == ()
    assert "BOOK_STALE" in paper.rejected_ticks[-1][1]


@pytest.mark.parametrize("excess", [timedelta(0), timedelta(microseconds=1)])
def test_freshness_threshold_is_inclusive_but_not_rounded(excess):
    policy = replace(TEST_QUOTE_POLICY, max_book_age=timedelta(seconds=1))
    paper, _ = raw_broker(policy=policy)
    quote = replace(tick(1, [lv(20, 99, 20, 100)]), book_time=at(0) - excess)
    reports = paper.on_tick(quote, now=at(1))
    assert bool(reports) is (excess == timedelta(0))


def test_a_stale_trade_cannot_fund_fallback_on_the_empty_side_of_a_fresh_book():
    paper, _ = raw_broker(assumptions=replace(A0, allow_ltp_fallback=True))
    quote = replace(tick(1, [lv(20, 99, 0, 100)]), event_time=at(-40))
    assert paper.on_tick(quote, now=at(1)) == ()
    assert "LTP_STALE_FOR_FALLBACK" in paper.rejected_ticks[-1][1]


def test_a_later_received_quote_cannot_roll_back_the_instruments_book_clock():
    paper, _ = raw_broker()
    first = tick(1, [lv(20, 99, 4, 100)])
    assert len(paper.on_tick(first, now=at(1))) == 1
    older = replace(tick(2, [lv(20, 99, 20, 100)]), book_time=at(0))
    assert paper.on_tick(older, now=at(2)) == ()
    assert "BOOK_TIME_REGRESSION" in paper.rejected_ticks[-1][1]
    assert sum(fill.quantity for fill in paper.paper_fills) == 4
