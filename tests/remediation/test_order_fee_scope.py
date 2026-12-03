"""F13: fees accrue on executed order turnover, never on the unfilled request."""

from dataclasses import replace
from decimal import Decimal as D

import pytest

from domain.models.enums import Action, OrderState
from research.harness.portfolio import ResearchPortfolio
from risk_execution.broker.adapters.simulated import SimulatedBrokerAdapter
from risk_execution.broker.interface import IdempotencyConflict
from risk_execution.order_lifecycle import (
    EventStatus,
    OrderLifecycleManager,
    event_from_fill_report,
)
from risk_execution.reconciliation import LedgerView, reconcile_execution
from shared.costs import CostInputs, CostModel, TradeType, TransactionSide
from shared.costs.booking import COMPONENTS, ORDER_COST_BOOKING_POLICY
from shared.costs.neutral import IndiaNeutralCostModel
from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2
from shared.costs.schedule import ScheduleRegistry
from tests.slice13c.test_internal_paper_broker import A0, at, broker, lv, req, tick
from tests.unit._lifecycle_helpers import RRV, decision, request_for
from tests.unit._pipeline_helpers import broker_config


def paper_run(parts, prices=None, trade_type=TradeType.INTRADAY, side=Action.BUY):
    paper, session = broker(
        cash="10000000",
        trade_type=trade_type,
    )
    if side is Action.SELL:
        paper.place_order(session, req("opening", qty=sum(parts)))
        paper.on_tick(tick(1, [lv(sum(parts), 100, sum(parts), 100)]))
    paper.place_order(session, req("order", side=side, qty=sum(parts)))
    for index, (quantity, price) in enumerate(
        zip(parts, prices or ["100"] * len(parts), strict=True), 1
    ):
        second = index + (1 if side is Action.SELL else 0)
        paper.on_tick(tick(second, [lv(quantity, price, quantity, price)]))
    return paper, session


def test_tick_partial_fills_do_not_reset_intraday_order_cap():
    whole, _ = paper_run([10000])
    split, _ = paper_run([5000, 5000])
    assert sum(f.cost.amount("IN_BROKERAGE") for f in split.paper_fills) == D("20")
    assert split.ledger_snapshot() == whole.ledger_snapshot()


def test_bar_partial_fills_do_not_repeat_delivery_order_flat_fee():
    schedule = replace(
        V2,
        version_id="synthetic-delivery-flat-v1",
        brokerage_delivery_flat=D("20"),
        verified=False,
    )
    model = CostModel(ScheduleRegistry({schedule.version_id: schedule}))
    paper = SimulatedBrokerAdapter(
        broker_config(
            max_fill_fraction_per_bar=D("0.5"), cost_schedule_version=schedule.version_id
        ),
        model,
    )
    session = paper.authenticate()
    paper.set_simulated_time(at(0))
    paper.place_order(session, req("bar", qty=100))
    reports = paper.advance(at(1), {"RELIANCE": D("100")})
    reports += paper.advance(at(2), {"RELIANCE": D("100")})
    assert sum(f.charges.brokerage for f in reports) == D("20")


@pytest.mark.parametrize("parts", [[1] * 11, [333, 334, 333], [2500] * 4])
@pytest.mark.parametrize("side", [Action.BUY, Action.SELL])
@pytest.mark.parametrize("trade_type", [TradeType.DELIVERY, TradeType.INTRADAY])
def test_every_order_component_is_partition_invariant(parts, side, trade_type):
    whole, ws = paper_run([sum(parts)], trade_type=trade_type, side=side)
    split, ss = paper_run(parts, trade_type=trade_type, side=side)
    full = [f for f in whole.get_fills(ws) if f.idempotency_key == "order"]
    fragments = [f for f in split.get_fills(ss) if f.idempotency_key == "order"]
    assert len(fragments) == len(parts)
    for name in COMPONENTS:
        assert sum(getattr(f.charges, name) for f in fragments) == getattr(full[0].charges, name)
    assert whole.ledger_snapshot() == split.ledger_snapshot()
    assert split.verify_ledger() == []
    for report in fragments:
        assert report.charges.component_total() == report.charges.total_cost
        assert all(getattr(report.charges, name) >= 0 for name in COMPONENTS)


@pytest.mark.parametrize(
    "parts,prices",
    [
        ([100, 100, 100], ["100", "200", "1000"]),  # crosses cap with changing prices
        ([1, 2, 4], ["10.01", "20.03", "30.07"]),  # rounding, exact executed turnover
    ],
)
def test_cumulative_fee_uses_exact_executed_turnover_not_last_price(parts, prices):
    paper, session = paper_run(parts, prices)
    turnover = sum(q * D(p) for q, p in zip(parts, prices, strict=True))
    expected = CostModel().estimate(
        CostInputs(TransactionSide.BUY, TradeType.INTRADAY, 1, turnover, V2.version_id)
    )
    for name in COMPONENTS:
        assert sum(getattr(r.charges, name) for r in paper.get_fills(session)) == getattr(
            expected, name
        )
    assert paper.ledger_snapshot()["cash"] == D("10000000") - turnover - expected.total_cost
    assert D(paper.paper_fills[-1].cost.notes["order_executed_turnover"]) == turnover


def test_cap_and_gst_are_incremental_after_cap_is_reached():
    paper, session = paper_run([5000, 5000])
    first, second = paper.get_fills(session)
    assert [first.charges.brokerage, second.charges.brokerage] == [D("20"), D(0)]
    assert first.charges.gst == D("6.45")
    assert second.charges.gst == D("2.86")
    assert sum(f.charges.gst for f in (first, second)) == D("9.31")


@pytest.mark.parametrize("terminal", ["cancel", "expire", "unaffordable"])
def test_partial_terminal_order_only_pays_for_executed_turnover(terminal):
    paper, session = broker(
        replace(A0, order_ttl_seconds=D(5)), cash="1000000", trade_type=TradeType.INTRADAY
    )
    order = paper.place_order(session, req("partial", qty=10000))
    paper.on_tick(tick(1, [lv(100, 100, 100, 100)]))
    before, fills = paper.ledger_snapshot(), paper.get_fills(session)
    assert fills[0].charges.brokerage == D(3)
    if terminal == "cancel":
        paper.cancel_order(session, order.broker_order_id)
    elif terminal == "expire":
        paper.heartbeat(at(6))
    else:
        paper.on_tick(tick(2, [lv(10000, 1000, 10000, 1000)]))
    assert paper.get_order_status(session, order.broker_order_id).state is OrderState.CANCELLED
    assert paper.ledger_snapshot() == before
    assert paper.get_fills(session) == fills
    assert paper.verify_ledger() == []


def test_replay_and_order_retries_cannot_consume_or_reset_fee_accrual():
    paper, session = broker(cash="10000000", trade_type=TradeType.INTRADAY)
    request = req("retry", qty=10000)
    paper.place_order(session, request)
    quote = tick(1, [lv(5000, 100, 5000, 100)])
    paper.on_tick(quote)
    before = paper.ledger_snapshot()
    assert paper.on_tick(quote) == ()
    assert paper.place_order(session, request).duplicate
    with pytest.raises(IdempotencyConflict):
        paper.place_order(session, replace(request, quantity=20000))
    assert paper.ledger_snapshot() == before
    paper.on_tick(tick(2, [lv(5000, 100, 5000, 100)]))
    assert [f.charges.brokerage for f in paper.get_fills(session)] == [D(20), D(0)]


def test_separate_orders_each_have_their_own_cap():
    paper, session = broker(cash="10000000", trade_type=TradeType.INTRADAY)
    for key in ("one", "two"):
        paper.place_order(session, req(key, qty=10000))
    paper.on_tick(tick(1, [lv(15000, 100, 15000, 100)]))
    paper.on_tick(tick(2, [lv(5000, 100, 5000, 100)]))
    assert [f.charges.brokerage for f in paper.get_fills(session)] == [D(20), D(20), D(0)]
    assert paper.verify_ledger() == []


def test_paper_nonzero_delivery_flat_is_not_repeated():
    schedule = replace(
        V2,
        version_id="synthetic-delivery-flat-v1",
        brokerage_delivery_flat=D(20),
        verified=False,
    )
    model = CostModel(ScheduleRegistry({schedule.version_id: schedule}))
    paper, session = broker(cost=IndiaNeutralCostModel(schedule.version_id, model))
    paper.place_order(session, req("flat", qty=10))
    paper.on_tick(tick(1, [lv(4, 100, 4, 100)]))
    paper.on_tick(tick(2, [lv(6, 100, 6, 100)]))
    assert [f.charges.brokerage for f in paper.get_fills(session)] == [D(20), D(0)]


def test_policy_is_retained_in_model_and_fill_evidence():
    paper, session = paper_run([5000, 5000])
    assert paper.assumptions_payload()["order_cost_booking_policy"] == ORDER_COST_BOOKING_POLICY
    assert broker_config().payload()["order_cost_booking_policy"] == ORDER_COST_BOOKING_POLICY
    for record, report in zip(paper.paper_fills, paper.get_fills(session), strict=True):
        assert record.order_cost_booking_policy == ORDER_COST_BOOKING_POLICY
        assert record.cost.notes["order_cost_booking_policy"] == ORDER_COST_BOOKING_POLICY
        assert report.charges.schedule_notes == record.cost.notes
        assert report.charges.total_cost == record.cost.total_cost


def test_neutral_cost_mismatch_cannot_book_or_advance_order_accrual():
    class BrokenModel(IndiaNeutralCostModel):
        corrupt = False

        def estimate(self, *args):
            result = super().estimate(*args)
            if self.corrupt:
                return replace(
                    result,
                    total_cost=result.total_cost + D("0.01"),
                    components=tuple(
                        replace(c, amount=c.amount + D("0.01")) if c.code == "IN_GST" else c
                        for c in result.components
                    ),
                )
            return result

    model = BrokenModel(V2.version_id)
    paper, session = broker(cash="10000000", trade_type=TradeType.INTRADAY, cost=model)
    paper.place_order(session, req("mismatch", qty=10000))
    paper.on_tick(tick(1, [lv(5000, 100, 5000, 100)]))
    before = paper.ledger_snapshot()
    model.corrupt = True
    with pytest.raises(AssertionError, match="cost mismatch"):
        paper.on_tick(tick(2, [lv(5000, 100, 5000, 100)]))
    assert paper.ledger_snapshot() == before
    assert len(paper.paper_fills) == 1
    model.corrupt = False
    paper.on_tick(tick(3, [lv(5000, 100, 5000, 100)]))
    assert [f.charges.brokerage for f in paper.get_fills(session)] == [D(20), D(0)]
    assert paper.verify_ledger() == []


def test_fragmented_fee_reports_settle_and_reconcile_through_public_boundaries():
    paper, session = broker(cash="10000000", trade_type=TradeType.INTRADAY)
    manager = OrderLifecycleManager(RRV, lambda: at(0))
    approval = decision(10000)
    request = request_for(approval, 10000, key="settlement", inst="RELIANCE")
    manager.submit(request, approval, paper, session)
    portfolio = ResearchPortfolio(D("10000000"))
    for second in (1, 2):
        (report,) = paper.on_tick(tick(second, [lv(5000, 100, 5000, 100)]))
        event = event_from_fill_report(report)
        assert manager.apply_event(event).status is EventStatus.APPLIED
        for _ in range(2):  # portfolio delivery is independently idempotent
            portfolio.apply_fill(
                report.fill.fill_id,
                request.instrument_id,
                "BUY",
                5000,
                D(100),
                report.charges.total_cost,
            )
        manager.mark_portfolio_applied(report.fill.fill_id)
        assert manager.apply_event(event).status is EventStatus.DUPLICATE_IGNORED
        snapshot = paper.ledger_snapshot()
        view = LedgerView(snapshot["cash"], snapshot["positions"], snapshot["avg_costs"])
        internal = LedgerView(
            portfolio.cash,
            {"RELIANCE": portfolio.quantity("RELIANCE")},
            {"RELIANCE": D(100)},
        )
        result = reconcile_execution(
            manager,
            LedgerView(D("10000000"), {}, {}),
            internal,
            view,
            paper.order_statuses(session),
            paper.get_fills(session),
        )
        assert result.consistent, result.mismatches
    assert portfolio.cumulative_costs == D("91.01")


@pytest.mark.parametrize("fraction", [D(1), D("0.5"), D("0.1")])
def test_bar_component_rounding_is_per_order_at_every_intermediate_fill(fraction):
    paper = SimulatedBrokerAdapter(broker_config(max_fill_fraction_per_bar=fraction))
    session = paper.authenticate()
    paper.set_simulated_time(at(0))
    paper.place_order(session, req("rounding", qty=10))
    reports = ()
    for second in range(1, 11):
        reports += paper.advance(at(second), {"RELIANCE": D("10.01")})
        turnover = sum(
            D(str(report.fill.quantity)) * D(str(report.fill.price)) for report in reports
        )
        expected = CostModel().estimate(
            CostInputs(TransactionSide.BUY, TradeType.DELIVERY, 1, turnover, V2.version_id)
        )
        for name in COMPONENTS:
            assert sum(getattr(r.charges, name) for r in reports) == getattr(expected, name)
        assert paper.ledger_snapshot()["cash"] == D("1000000") - turnover - expected.total_cost
