"""F02: repeated quote delivery cannot create additional executable liquidity."""

from dataclasses import replace
from datetime import timedelta, timezone
from decimal import Decimal

import pytest

from data.live.feed_contract import FeedFrame
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper
from domain.models.enums import Action, OrderState
from markets.lane import DataProvenance, SessionPhase
from simulation.multi_market.paper_feed import quote_to_tick
from tests.slice13b import pb
from tests.slice13b.test_upstox_mapper import KEY, LTT_MS, RECV
from tests.slice13c.test_internal_paper_broker import (
    A0,
    TEST_QUOTE_POLICY,
    at,
    broker,
    lv,
    req,
    tick,
)


def recapture(quote, **changes):
    """TEST ONLY: recapture has its own ingestion time; it never changes book time."""
    changes.setdefault("ingestion_time", changes.get("available_time", quote.ingestion_time))
    return replace(quote, **changes)


def test_same_tick_cannot_refill_a_partial_order():
    paper, session = broker()
    order = paper.place_order(session, req("partial", qty=10))
    quote = tick(1, [lv(20, 99, 4, 100)])
    assert [report.fill.quantity for report in paper.on_tick(quote)] == [4]
    booked = paper.ledger_snapshot()
    fills = tuple(paper.paper_fills)
    assert paper.on_tick(quote) == ()
    assert paper.on_tick(quote) == ()
    assert paper.get_order_status(session, order.broker_order_id).filled_quantity == 4
    assert paper.ledger_snapshot() == booked
    assert tuple(paper.paper_fills) == fills
    assert paper.verify_ledger() == []


@pytest.mark.parametrize("metadata", ["receive", "reference", "provenance", "frame", "all"])
def test_receive_or_capture_metadata_cannot_refresh_a_consumed_book(metadata):
    paper, session = broker()
    paper.place_order(session, req("partial", qty=10))
    quote = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(quote)
    changes = {}
    if metadata in ("receive", "all"):
        changes["available_time"] = at(2)
    if metadata in ("reference", "all"):
        changes["source_ref"] = "recaptured:123"
    if metadata in ("provenance", "all"):
        changes["provenance"] = "REPLAY"
    if metadata in ("frame", "all"):
        changes["frame_sha256"] = "b" * 64
    assert paper.on_tick(recapture(quote, **changes)) == ()
    assert sum(fill.quantity for fill in paper.paper_fills) == 4


def test_an_old_duplicate_after_a_new_tick_is_a_no_op():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=20))
    first = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(first)
    paper.on_tick(tick(2, [lv(20, 99, 3, 100)]))
    assert paper.on_tick(first) == ()
    assert sum(fill.quantity for fill in paper.paper_fills) == 7


def test_earlier_book_cannot_reappear_as_new_liquidity_after_an_intervening_update():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=20))
    first = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(first)
    paper.on_tick(tick(2, [lv(20, 99, 3, 100)]))
    assert paper.on_tick(recapture(first, available_time=at(3), source_ref="new-capture")) == ()
    assert sum(fill.quantity for fill in paper.paper_fills) == 7


def test_a_quote_seen_before_order_or_latency_cannot_be_reused_later():
    for before_order in (True, False):
        paper, session = broker()
        if not before_order:
            paper.place_order(session, req("waiting"))
        quote = tick(0.5, [lv(20, 99, 20, 100)])
        assert paper.on_tick(quote) == ()
        if before_order:
            paper.place_order(session, req("waiting"))
        assert paper.on_tick(recapture(quote, available_time=at(3), source_ref="new")) == ()
        assert paper.paper_fills == []


def test_replaying_a_book_cannot_reuse_remaining_depth_for_a_new_order():
    paper, session = broker(replace(A0, latency_seconds=Decimal(0)))
    paper.place_order(session, req("first", qty=2))
    quote = tick(1, [lv(20, 99, 10, 100)])
    paper.on_tick(quote)
    later = paper.place_order(session, req("later", qty=8))
    assert paper.on_tick(recapture(quote, available_time=at(2))) == ()
    assert paper.get_order_status(session, later.broker_order_id).state is OrderState.ACKNOWLEDGED


def test_duplicate_receive_time_advances_clock_without_reexecuting_the_quote():
    paper, session = broker()
    first = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(first)
    assert paper.on_tick(recapture(first, available_time=at(10))) == ()
    paper.place_order(session, req("after-receive"))
    # Accepted at 10: a new quote at 10.5 cannot satisfy the one-second latency.
    assert paper.on_tick(tick(10.5, [lv(20, 99, 20, 100)])) == ()
    assert len(paper.on_tick(tick(11, [lv(20, 99, 20, 100)]))) == 1


def test_conflicting_payload_under_a_consumed_source_reference_is_rejected():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=20))
    first = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(first)
    conflict = recapture(first, available_time=at(2), levels=(lv(20, 99, 100, 100),))
    assert paper.on_tick(conflict) == ()
    assert "conflicting" in paper.rejected_ticks[-1][1]
    assert sum(fill.quantity for fill in paper.paper_fills) == 4


def test_a_raw_frame_hash_cannot_be_rebound_to_different_execution_content():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=20))
    first = replace(tick(1, [lv(20, 99, 4, 100)]), provider_id="feed", frame_sha256="a" * 64)
    paper.on_tick(first)
    conflict = recapture(
        first, available_time=at(2), source_ref="another-capture", levels=(lv(20, 99, 100, 100),)
    )
    assert paper.on_tick(conflict) == ()
    assert "conflicting" in paper.rejected_ticks[-1][1]
    assert sum(fill.quantity for fill in paper.paper_fills) == 4


def test_one_multi_instrument_frame_does_not_share_liquidity_between_instruments():
    paper, session = broker()
    paper.place_order(session, req("first", qty=4))
    paper.place_order(session, req("other", qty=4, inst="TCS"))
    quote = replace(tick(1, [lv(20, 99, 4, 100)]), frame_sha256="a" * 64)
    assert [report.fill.quantity for report in paper.on_tick(quote)] == [4]
    assert [
        report.fill.quantity for report in paper.on_tick(recapture(quote, instrument_id="TCS"))
    ] == [4]


def test_source_references_are_provider_scoped_but_identical_books_are_not():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=20))
    first = replace(tick(1, [lv(20, 99, 4, 100)]), provider_id="first")
    paper.on_tick(first)
    assert paper.on_tick(recapture(first, provider_id="second", available_time=at(2))) == ()
    # Same reference text in an unrelated provider stream is a distinct binding.
    changed = recapture(
        first, provider_id="third", available_time=at(3), levels=(lv(20, 99, 2, 101),)
    )
    assert [report.fill.quantity for report in paper.on_tick(changed)] == [2]


def test_duplicate_capture_aliases_also_become_immutable():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=20))
    first = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(first)
    alias = recapture(first, available_time=at(2), source_ref="recaptured")
    assert paper.on_tick(alias) == ()
    assert paper.on_tick(recapture(alias, levels=(lv(20, 99, 20, 100),))) == ()
    assert "conflicting" in paper.rejected_ticks[-1][1]


def test_duplicate_delivery_still_expires_orders_without_reusing_the_book():
    paper, session = broker(replace(A0, order_ttl_seconds=Decimal(5)))
    partial = paper.place_order(session, req("partial", qty=10))
    unfilled = paper.place_order(session, req("unfilled", qty=10))
    quote = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(quote)
    assert paper.on_tick(recapture(quote, available_time=at(6))) == ()
    assert paper.get_order_status(session, partial.broker_order_id).state is OrderState.CANCELLED
    assert paper.get_order_status(session, unfilled.broker_order_id).state is OrderState.REJECTED
    assert sum(fill.quantity for fill in paper.paper_fills) == 4


def test_unchanged_last_trade_time_does_not_hide_a_changed_book():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=10))
    first = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(first)
    updated = recapture(
        first, available_time=at(2), source_ref="next", levels=(lv(20, 99, 6, 101),)
    )
    assert [report.fill.quantity for report in paper.on_tick(updated)] == [6]
    assert paper.paper_fills[-1].fill_price == Decimal(101)


def test_next_distinct_event_can_supply_more_liquidity_and_preserves_shared_caps():
    paper, session = broker(replace(A0, max_participation=Decimal("0.5")))
    paper.place_order(session, req("first", qty=4))
    paper.place_order(session, req("second", qty=4))
    first = tick(1, [lv(20, 99, 10, 100)])
    assert [report.fill.quantity for report in paper.on_tick(first)] == [4, 1]
    assert paper.on_tick(first) == ()
    assert [report.fill.quantity for report in paper.on_tick(tick(2, first.levels))] == [3]
    assert paper.verify_ledger() == []


def test_duplicate_sells_do_not_reuse_bid_liquidity():
    paper, session = broker()
    paper.place_order(session, req("buy", qty=10))
    paper.on_tick(tick(1, [lv(20, 99, 10, 100)]))
    paper.place_order(session, req("sell", side=Action.SELL, qty=10))
    quote = tick(2, [lv(4, 101, 20, 102)])
    paper.on_tick(quote)
    assert paper.on_tick(quote) == ()
    assert paper.ledger_snapshot()["positions"] == {quote.instrument_id: 6}
    assert paper.verify_ledger() == []


def test_content_identity_handles_empty_refs_equal_decimals_and_equivalent_timezones():
    paper, session = broker()
    paper.place_order(session, req("partial", qty=10))
    quote = replace(tick(1, [lv(20, 99, 4, 100)]), source_ref="")
    paper.on_tick(quote)
    duplicate = recapture(
        quote,
        available_time=at(2),
        ltp=Decimal("100.000"),
        event_time=quote.event_time.astimezone(timezone(timedelta(hours=5, minutes=30))),
        levels=(lv(20, "99.00", 4, "100.00"),),
    )
    assert paper.on_tick(duplicate) == ()


def test_explicit_ltp_fallback_does_not_reuse_a_delivered_event():
    paper, session = broker(replace(A0, allow_ltp_fallback=True))
    quote = tick(1, [])
    paper.on_tick(quote)
    paper.place_order(session, req("later"))
    assert paper.on_tick(recapture(quote, available_time=at(2))) == ()


def test_feed_to_tick_recapture_cannot_replenish_depth():
    mapper = UpstoxV3Mapper(
        {KEY: InstrumentRef("RELIANCE")}, DataProvenance.REPLAY, clock=lambda: RECV
    )
    payload = pb.response({KEY: pb.feed(100.0, LTT_MS, depth=[(10, 99.0, 4, 100.0)])})
    first = mapper.map_frame(FeedFrame(RECV, payload, "original", 1)).quotes[0]
    second = mapper.map_frame(
        FeedFrame(RECV + timedelta(seconds=1), payload, "recaptured", 2)
    ).quotes[0]
    # Declared synthetic metadata keeps this a replay-identity test, not source qualification.
    first, second = (
        replace(
            q,
            provenance=DataProvenance.SYNTHETIC,
            session=SessionPhase.REGULAR,
            book_time=RECV,
            book_time_basis="SYNTHETIC_DECLARED",
        )
        for q in (first, second)
    )
    paper, session = broker()
    translated = quote_to_tick(first, policy=TEST_QUOTE_POLICY, now=first.ingestion_time)
    assert (translated.provider_id, translated.venue, translated.frame_sha256) == (
        first.provider_id,
        first.venue,
        first.frame_sha256,
    )
    paper.place_order(session, req("partial", qty=10))
    assert [report.fill.quantity for report in paper.on_tick(translated)] == [4]
    assert (
        paper.on_tick(quote_to_tick(second, policy=TEST_QUOTE_POLICY, now=second.ingestion_time))
        == ()
    )
    assert paper.verify_ledger() == []
