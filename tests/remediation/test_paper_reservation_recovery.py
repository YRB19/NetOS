"""Pending-risk reconstruction uses durable original orders, never sell proceeds."""

from datetime import timedelta
from decimal import Decimal

import pytest

from simulation.paper_reservations import ReferenceMark, ReservationError
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_settlement_recovery import inspect, setup_order
from tests.remediation.test_paper_settlement_recovery import rig as rig
from tests.slice13c.test_internal_paper_broker import at, lv, tick


def marks(now, price="100"):
    return {"RELIANCE": ReferenceMark(Decimal(price), now, "synthetic-mark")}


def reservations(view, now, prices=None, **kwargs):
    return view.pending_reservations(
        marks(now) if prices is None else prices,
        evaluated_at=now,
        max_price_age=timedelta(seconds=5),
        **kwargs,
    )


def test_partial_buy_remainder_matches_live_and_fresh_reconstruction(rig):
    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    live = reservations(coordinator, rig.now)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    recovered = inspect(rig, request, head, anchor)
    restored = reservations(recovered, rig.now)
    assert restored == live
    assert restored.pending_buy_notional == Decimal(600)
    assert restored.pending_intents[0].quantity == 6
    assert restored.sizing_reservations("RELIANCE") == {
        "pending_buy_qty": 6,
        "pending_sell_qty": 0,
        "pending_buy_notional": Decimal(600),
    }
    assert restored.gross_exposure == Decimal(1000)
    assert not restored.execution_reopen_allowed


@pytest.mark.parametrize(
    "price", [Decimal(0), Decimal(-1), Decimal("NaN"), Decimal("Infinity"), 100, True]
)
def test_bad_mark_never_under_reserves(rig, price):
    _, coordinator, _, _ = setup_order(rig)
    with pytest.raises(ReservationError):
        reservations(coordinator, rig.now, {"RELIANCE": ReferenceMark(price, rig.now, "test")})


def test_missing_mark_never_uses_original_limit_or_last_fill(rig):
    _, coordinator, _, _ = setup_order(rig)
    with pytest.raises(ReservationError, match="mark"):
        reservations(coordinator, rig.now, {})


@pytest.mark.parametrize("offset", [-6, 1])
def test_stale_and_future_marks_fail_closed(rig, offset):
    _, coordinator, _, _ = setup_order(rig)
    with pytest.raises(ReservationError, match="mark"):
        reservations(coordinator, rig.now, marks(rig.now + timedelta(seconds=offset)))


def test_terminal_cancel_releases_only_confirmed_remainder(rig):
    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    coordinator.cancel(request.idempotency_key)
    live = reservations(coordinator, rig.now)
    assert live.pending_buy_notional == 0
    assert live.pending_intents == ()
    assert live.gross_exposure == Decimal(400)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    assert reservations(inspect(rig, request, head, anchor), rig.now) == live


def test_opposite_resting_orders_preserve_buy_cash_and_encumber_only_settled_shares(rig):
    from domain.models.enums import Action
    from tests.unit._lifecycle_helpers import decision, request_for

    broker, coordinator, buy, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    approval = decision(3)
    sell = request_for(approval, 3, side=Action.SELL, key="pending-sell", inst="RELIANCE")
    coordinator.submit(sell, approval)
    live = reservations(coordinator, rig.now)
    assert live.pending_buy_notional == Decimal(600)
    assert live.gross_exposure == Decimal(1000)
    assert live.instruments[0].sellable_quantity == 1
    assert live.sizing_reservations("RELIANCE")["pending_sell_qty"] == 3
    assert live.cash_after_buy_reservations == broker.ledger_snapshot()["cash"] - Decimal(600)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    restored = inspect(
        rig, buy, head, anchor, requests={buy.idempotency_key: buy, sell.idempotency_key: sell}
    )
    assert reservations(restored, rig.now) == live


def test_multiple_instruments_reserve_the_whole_pending_book(tmp_path, operator_key):
    from simulation.paper_settlement import PaperSettlementCoordinator, inspect_settlement_recovery
    from tests.remediation.test_paper_execution_journal import JournalRig
    from tests.unit._lifecycle_helpers import RRV, decision, request_for

    value = JournalRig(tmp_path / "controls", operator_key)
    value.scope["instruments"] = ["RELIANCE", "OTHER"]
    value.append("AUTHORIZE", value.scope)
    try:
        broker, _ = value.broker()
        coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: value.now)
        requests = {}
        for instrument, quantity in [("RELIANCE", 10), ("OTHER", 20)]:
            approval = decision(quantity)
            request = request_for(approval, quantity, key=instrument, inst=instrument)
            requests[request.idempotency_key] = request
            coordinator.submit(request, approval)
        prices = {**marks(value.now), "OTHER": ReferenceMark(Decimal(250), value.now, "other-mark")}
        live = reservations(coordinator, value.now, prices)
        assert live.pending_buy_notional == Decimal(6000)
        assert live.sizing_reservations("NEW") == {
            "pending_buy_qty": 0,
            "pending_sell_qty": 0,
            "pending_buy_notional": Decimal(6000),
        }
        assert live.sizing_reservations("OTHER")["pending_buy_qty"] == 20
        head, anchor = broker.journal_head, coordinator.head
        value.leases[-1].close()
        view = inspect_settlement_recovery(
            value.ledger,
            value.leases[-1].identity,
            value.config,
            value.model(),
            broker_minimum_head=head,
            settlement_minimum_head=anchor,
            requests=requests,
            expected_risk_rule_version_id=RRV,
            clock=lambda: value.now,
        )
        assert reservations(view, value.now, prices) == live
        with pytest.raises(ReservationError, match="mark"):
            reservations(view, value.now)
    finally:
        value.close()


def test_cancel_request_alone_cannot_release_remainder(rig):
    _, coordinator, request, _ = setup_order(rig)
    coordinator._manager.record(request.idempotency_key).cancel_requested = True
    assert reservations(coordinator, rig.now).pending_buy_notional == Decimal(1000)


def test_repriced_buy_book_cannot_claim_cash_from_pending_sell(rig):
    _, coordinator, _, _ = setup_order(rig)
    with pytest.raises(ReservationError, match="cash"):
        reservations(coordinator, rig.now, marks(rig.now, "100001"))
    # Bad external marks do not mutate or poison valid retained accounting.
    assert reservations(coordinator, rig.now).pending_buy_notional == Decimal(1000)


@pytest.mark.parametrize("damage", ["empty-evidence", "naive-mark", "naive-now", "bad-age"])
def test_explicit_mark_evidence_clock_and_age_are_required(rig, damage):
    _, coordinator, _, _ = setup_order(rig)
    mark, now, age = marks(rig.now)["RELIANCE"], rig.now, timedelta(seconds=5)
    from dataclasses import replace

    if damage == "empty-evidence":
        mark = replace(mark, evidence_id=" ")
    elif damage == "naive-mark":
        mark = replace(mark, available_time=now.replace(tzinfo=None))
    elif damage == "naive-now":
        now = now.replace(tzinfo=None)
    else:
        age = timedelta(0)
    with pytest.raises(ReservationError):
        coordinator.pending_reservations({"RELIANCE": mark}, evaluated_at=now, max_price_age=age)


def test_age_boundary_is_inclusive_and_replay_queries_are_immutable(rig):
    from dataclasses import FrozenInstanceError

    _, coordinator, _, _ = setup_order(rig)
    before = coordinator.head
    snapshot = reservations(coordinator, rig.now, marks(rig.now - timedelta(seconds=5)))
    assert coordinator.head == before
    with pytest.raises(FrozenInstanceError):
        snapshot.instruments[0].pending_buy_qty = 0
    sizing = snapshot.sizing_reservations("RELIANCE")
    sizing["pending_buy_notional"] = Decimal(0)
    assert snapshot.sizing_reservations("RELIANCE")["pending_buy_notional"] == Decimal(1000)


@pytest.mark.parametrize(
    "damage",
    [
        "missing-status",
        "quantity",
        "filled",
        "remaining",
        "state",
        "binding",
        "unresolved",
        "oversold",
    ],
)
def test_inconsistent_evidence_cannot_drop_reservations(rig, damage):
    from copy import deepcopy
    from dataclasses import replace

    from domain.models.enums import Action, OrderState
    from simulation.paper_reservations import reconstruct_reservations

    broker, coordinator, request, _ = setup_order(rig)
    records = deepcopy(coordinator._manager.records())
    statuses = broker.order_statuses(broker.authenticate())
    bindings = broker.request_bindings()
    bid = records[0].order.broker_order_id
    if damage == "missing-status":
        statuses.clear()
    elif damage in ("quantity", "filled", "remaining", "state"):
        field = {
            "quantity": "quantity",
            "filled": "filled_quantity",
            "remaining": "remaining_quantity",
            "state": "state",
        }[damage]
        statuses[bid] = replace(
            statuses[bid], **{field: OrderState.CANCELLED if damage == "state" else 1}
        )
    elif damage == "binding":
        bindings.clear()
    elif damage == "unresolved":
        records[0].unresolved_reason = "synthetic uncertainty"
    else:
        records[0].request = replace(request, side=Action.SELL)
        bindings[request.idempotency_key] = records[0].request
    with pytest.raises(ReservationError):
        reconstruct_reservations(
            records,
            statuses,
            bindings,
            broker.ledger_snapshot(),
            (),
            broker_head=broker.journal_head,
            settlement_head=coordinator.head,
            reference_marks=marks(rig.now),
            evaluated_at=rig.now,
            max_price_age=timedelta(seconds=5),
        )


def test_outside_broker_effect_must_be_recovered_before_pending_query(rig):
    from simulation.paper_settlement import SettlementError

    broker, coordinator, request, _ = setup_order(rig)
    anchor = coordinator.head
    rig.now = at(1)
    broker.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    with pytest.raises(SettlementError, match="outside"):
        reservations(coordinator, rig.now)
    head = broker.journal_head
    rig.leases[-1].close()
    view = inspect(rig, request, head, anchor)
    assert reservations(view, rig.now).pending_buy_notional == Decimal(600)


def test_stop_during_partial_fill_keeps_booked_position_and_releases_cancelled_buy(rig):
    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    rig.append("STOP", {"reason": "synthetic stop"})
    rig.now = at(2)
    coordinator.heartbeat(rig.now)
    live = reservations(coordinator, rig.now)
    assert live.pending_intents == ()
    assert live.gross_exposure == Decimal(400)
    assert not live.execution_reopen_allowed
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    assert reservations(inspect(rig, request, head, anchor), rig.now) == live


def test_restored_reservations_feed_existing_risk_and_sizing_contracts(rig):
    from dataclasses import replace

    from domain.models.enums import PortfolioStateSource, RiskVerdict
    from domain.models.portfolio import PortfolioState, Position
    from risk_execution.risk_engine import RiskEngine
    from risk_execution.sizing import SizingInputs, size_order
    from tests.unit._pipeline_helpers import risk_config, sizing_config
    from tests.unit.test_risk_engine import cand, ctx
    from tests.unit.test_sizing import rd

    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    pending = reservations(inspect(rig, request, head, anchor), rig.now)
    portfolio = PortfolioState(
        rig.now,
        (Position("RELIANCE", 4, 100),),
        float(pending.cash),
        PortfolioStateSource.BROKER_CONFIRMED,
    )
    equity = pending.cash + Decimal(400)
    engine = RiskEngine(risk_config(max_gross_exposure_fraction=Decimal("0.001")))
    candidate = cand(inst="OTHER", hint=0.0002, timestamp=rig.now)
    context = ctx(
        engine,
        evaluated_at=rig.now,
        portfolio=portfolio,
        equity=equity,
        peak_equity=equity,
        reference_prices={"RELIANCE": Decimal(100), "OTHER": Decimal(100)},
        permitted_instrument_ids=frozenset({"RELIANCE", "OTHER"}),
        snapshot_ids={"RELIANCE": "synthetic-1", "OTHER": candidate.input_snapshot_id},
        pending_intents=pending.pending_intents,
    )
    assert engine.evaluate(candidate, context).final_verdict is RiskVerdict.REJECT
    assert (
        engine.evaluate(candidate, replace(context, pending_intents=())).final_verdict
        is RiskVerdict.APPROVE
    )
    candidate = replace(candidate, size_hint=1)
    inputs = SizingInputs(
        portfolio,
        equity,
        Decimal(100),
        **pending.sizing_reservations("OTHER"),
    )
    config = sizing_config(cash_buffer=Decimal(0))
    approved = rd(cid=candidate.candidate_id, ceiling=20000)
    reserved = size_order(candidate, approved, inputs, config)
    unreserved = size_order(
        candidate,
        approved,
        replace(inputs, pending_buy_notional=Decimal(0)),
        config,
    )
    assert unreserved.quantity - reserved.quantity == 6
