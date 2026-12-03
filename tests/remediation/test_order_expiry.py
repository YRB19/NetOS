"""F04: trusted time, not quote eligibility or instrument traffic, expires orders."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from domain.models.enums import OrderState
from risk_execution.order_lifecycle import (
    BrokerEvent,
    EventKind,
    EventStatus,
    OrderLifecycleManager,
    event_from_fill_report,
)
from tests.remediation.test_execution_quotes import raw_broker
from tests.slice13c.test_internal_paper_broker import A0, T0, at, broker, lv, req, tick
from tests.unit._lifecycle_helpers import RRV, decision, request_for


def test_other_instruments_quote_expires_a_resting_order():
    paper, session = broker(replace(A0, order_ttl_seconds=Decimal(5)))
    order = paper.place_order(session, req("waiting"))
    assert paper.on_tick(tick(6, [lv(20, 99, 20, 100)], inst="TCS")) == ()
    assert paper.get_order_status(session, order.broker_order_id).state is OrderState.REJECTED


def test_invalid_quote_still_expires_partial_remainder_from_trusted_time():
    paper, session = broker(replace(A0, order_ttl_seconds=Decimal(5)))
    order = paper.place_order(session, req("partial"))
    paper.on_tick(tick(1, [lv(20, 99, 4, 100)]))
    before = paper.ledger_snapshot()
    assert paper.on_tick(replace(tick(6, [lv(20, 99, 20, 100)]), session="CLOSED")) == ()
    assert paper.get_order_status(session, order.broker_order_id).state is OrderState.CANCELLED
    assert paper.ledger_snapshot() == before
    assert sum(fill.quantity for fill in paper.paper_fills) == 4


def test_explicit_clock_advance_expires_without_a_quote():
    paper, session = broker(replace(A0, order_ttl_seconds=Decimal(5)))
    order = paper.place_order(session, req("silent"))
    paper.set_simulated_time(at(6))
    assert paper.get_order_status(session, order.broker_order_id).state is OrderState.REJECTED


def test_heartbeat_expires_every_instrument_and_reports_each_terminal_change_once():
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    other = paper.place_order(session, req("other", inst="TCS"))
    expired = paper.heartbeat(at(6))
    assert len(expired) == 2
    assert {status.state for status in expired} == {OrderState.REJECTED}
    assert other.broker_order_id in {status.broker_order_id for status in expired}
    assert paper.heartbeat(at(6)) == ()
    assert paper.heartbeat(at(100)) == ()
    assert all(len(status.state_history) == 4 for status in paper.order_statuses(session).values())
    assert paper.paper_fills == []


def test_heartbeat_keeps_partial_fills_costs_cash_and_positions_unchanged():
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    paper.on_tick(tick(1, [lv(20, 99, 4, 100)]), now=at(1))
    before, fills = paper.ledger_snapshot(), tuple(paper.paper_fills)
    expired = paper.heartbeat(at(6))
    assert len(expired) == 1
    assert expired[0].state is OrderState.CANCELLED
    assert expired[0].filled_quantity == 4
    assert expired[0].remaining_quantity == 6
    assert expired[0].state_history[-1].at == at(6)
    assert paper.on_tick(tick(7, [lv(20, 99, 100, 100)]), now=at(7)) == ()
    assert paper.ledger_snapshot() == before
    assert tuple(paper.paper_fills) == fills
    assert paper.verify_ledger() == []


def test_first_quote_after_a_gap_cannot_fill_an_expired_order():
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    assert paper.on_tick(tick(20, [lv(20, 99, 100, 100)]), now=at(20)) == ()
    status = next(iter(paper.order_statuses(session).values()))
    assert status.state is OrderState.REJECTED
    assert status.state_history[-1].at == at(20)  # observed now, not backdated to the deadline
    assert paper.paper_fills == []


@pytest.mark.parametrize(
    "changes",
    [
        {"session": "CLOSED"},
        {"currency": "USD"},
        {"book_time": None},
        {"book_time": at(-100)},
        {"instrument_id": "UNSUPPORTED"},
        {"levels": (lv(20, 101, 20, 100),)},
    ],
)
def test_quote_rejection_does_not_disable_global_expiry(changes):
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    assert paper.on_tick(replace(tick(6, [lv(20, 99, 100, 100)]), **changes), now=at(6)) == ()
    status = next(iter(paper.order_statuses(session).values()))
    assert status.state is OrderState.REJECTED
    assert "expired" in status.last_response
    assert paper.rejected_ticks
    assert paper.paper_fills == []


def test_conflicting_source_identity_cannot_keep_a_partial_remainder_alive():
    paper, _ = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    first = tick(1, [lv(20, 99, 4, 100)])
    paper.on_tick(first, now=at(1))
    conflict = replace(tick(6, [lv(20, 99, 100, 100)]), source_ref=first.source_ref)
    assert paper.on_tick(conflict, now=at(6)) == ()
    assert "conflicting" in paper.rejected_ticks[-1][1]
    assert paper.heartbeat(at(7)) == ()
    assert sum(fill.quantity for fill in paper.paper_fills) == 4


def test_provider_timestamps_cannot_advance_expiry_without_a_trusted_clock():
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    assert paper.on_tick(tick(100, [lv(20, 99, 100, 100)])) == ()
    assert paper.on_tick(tick(100, [lv(20, 99, 100, 100)]), now=at(1)) == ()
    assert next(iter(paper.order_statuses(session).values())).state is OrderState.ACKNOWLEDGED
    assert len(paper.heartbeat(at(6))) == 1


def test_expiry_does_not_depend_on_a_configured_execution_quote_policy():
    paper, _ = raw_broker(policy=None, assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    assert len(paper.heartbeat(at(6))) == 1
    assert paper.paper_fills == []


@pytest.mark.parametrize("ttl", [Decimal(5), Decimal("1.00000100000000000001")])
def test_strict_ttl_boundary_uses_exact_decimal_seconds(ttl):
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=ttl))
    micros = 5000000 if ttl == Decimal(5) else 1000001
    boundary = T0 + timedelta(microseconds=micros)
    assert paper.heartbeat(boundary) == ()
    assert next(iter(paper.order_statuses(session).values())).state is OrderState.ACKNOWLEDGED
    assert len(paper.heartbeat(boundary + timedelta(microseconds=1))) == 1


def test_new_orders_use_their_own_acceptance_time_after_an_earlier_expiry():
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    assert len(paper.heartbeat(at(6))) == 1
    later = paper.place_order(session, req("later"))
    assert paper.heartbeat(at(10)) == ()
    expired = paper.heartbeat(at(12))
    assert [status.broker_order_id for status in expired] == [later.broker_order_id]


@pytest.mark.parametrize("bad_time", [None, "later", datetime(2026, 12, 1), at(-1)])
def test_invalid_or_backward_heartbeat_cannot_mutate_orders(bad_time):
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    before = paper.order_statuses(session)
    with pytest.raises(ValueError):
        paper.heartbeat(bad_time)
    assert paper.order_statuses(session) == before
    assert len(paper.heartbeat(at(6))) == 1


@pytest.mark.parametrize(
    "bad_ttl",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
        Decimal(0),
        Decimal(-1),
        True,
        5,
        "5",
    ],
)
def test_invalid_ttl_cannot_silently_disable_expiry(bad_ttl):
    with pytest.raises(ValueError, match="order_ttl_seconds"):
        raw_broker(assumptions=replace(A0, order_ttl_seconds=bad_ttl))


def test_none_ttl_remains_an_explicit_no_expiry_policy():
    paper, session = raw_broker(assumptions=A0)
    assert paper.heartbeat(T0 + timedelta(days=1)) == ()
    assert next(iter(paper.order_statuses(session).values())).state is OrderState.ACKNOWLEDGED


def test_terminal_filled_and_cancelled_orders_are_not_reexpired():
    paper, session = broker(replace(A0, order_ttl_seconds=Decimal(5)))
    full = paper.place_order(session, req("full", qty=4))
    cancelled = paper.place_order(session, req("cancelled"))
    paper.cancel_order(session, cancelled.broker_order_id)
    paper.on_tick(tick(1, [lv(20, 99, 4, 100)]))
    assert paper.heartbeat(at(6)) == ()
    assert paper.get_order_status(session, full.broker_order_id).state is OrderState.FILLED
    assert paper.get_order_status(session, cancelled.broker_order_id).state is OrderState.CANCELLED


def test_returned_expiry_status_can_follow_the_existing_lifecycle_contract():
    paper, session = broker(replace(A0, order_ttl_seconds=Decimal(5)))
    clock = {"t": T0}
    manager = OrderLifecycleManager(RRV, lambda: clock["t"])
    approval = decision(10)
    request = request_for(approval, qty=10, key="managed", inst="RELIANCE")
    manager.submit(request, approval, paper, session)
    clock["t"] = at(1)
    reports = paper.on_tick(tick(1, [lv(20, 99, 4, 100)]))
    assert manager.apply_event(event_from_fill_report(reports[0])).status is EventStatus.APPLIED
    pending = manager.fills_pending_portfolio_application()
    clock["t"] = at(6)
    (status,) = paper.heartbeat(at(6))
    event = BrokerEvent(
        EventKind.CANCEL_CONFIRMED,
        status.broker_order_id,
        request.idempotency_key,
        event_id="managed-expiry",
        detail=status.last_response,
        source=paper.adapter_id,
        source_version=paper.adapter_version,
        event_time=status.state_history[-1].at,
    )
    assert manager.apply_event(event).status is EventStatus.APPLIED
    assert manager.apply_event(event).status is EventStatus.DUPLICATE_IGNORED
    assert manager.record(request.idempotency_key).order.state is OrderState.CANCELLED
    assert manager.record(request.idempotency_key).filled_qty == 4
    assert manager.fills_pending_portfolio_application() == pending


def test_timezone_fallback_cannot_rewind_elapsed_order_age():
    paper, session = raw_broker(assumptions=replace(A0, order_ttl_seconds=Decimal(5)))
    zone = ZoneInfo("America/New_York")
    before = datetime(2027, 11, 7, 1, 59, 58, tzinfo=zone, fold=0)
    after = datetime(2027, 11, 7, 1, 0, 4, tzinfo=zone, fold=1)
    paper.heartbeat(before)
    order = paper.place_order(session, req("dst-boundary"))
    expired = paper.heartbeat(after)
    assert [status.broker_order_id for status in expired] == [order.broker_order_id]
    assert expired[0].state_history[-1].at == after.astimezone(UTC)
