"""F08: synthetic reservation checks; fixture limits are not approved trading policy."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest

from domain.models.enums import Action, OrderState, PortfolioStateSource, RiskVerdict
from domain.models.portfolio import PortfolioState, Position
from domain.models.trade import CandidateTrade
from observability.decision_log.events import EventType
from observability.decision_log.journal import InMemoryJournal
from research.harness.config import OrderRejectionPolicy
from risk_execution.broker.adapters.simulated import SimulatedBrokerAdapter
from risk_execution.risk_engine import PendingIntent, RiskEngine
from risk_execution.sizing import SizingOutcome, size_order
from tests.unit._pipeline_helpers import (
    ISINS,
    TEST_START,
    JournaledHarness,
    broker_config,
    config,
    pipeline,
    risk_config,
    sizing_config,
    universe,
    weekly_bars,
)
from tests.unit.test_risk_engine import A, B, T, cand, ctx, failed_ids
from tests.unit.test_sizing import inputs, rd

D = Decimal


@pytest.mark.parametrize("instrument", [A, B])
def test_unfilled_sale_cannot_release_gross_or_position_headroom(instrument):
    engine = RiskEngine(
        risk_config(max_position_fraction=D("0.8"), max_gross_exposure_fraction=D("0.8"))
    )
    held = PortfolioState(
        T,
        (Position(instrument, 8000.0, 100.0),),
        200000.0,
        PortfolioStateSource.SYSTEM_BELIEF,
    )
    decision = engine.evaluate(
        cand(hint=0.2),
        ctx(
            engine,
            portfolio=held,
            reference_prices={A: D(100), B: D(100)},
            pending_intents=(PendingIntent(instrument, Action.SELL, 4000),),
        ),
    )
    assert decision.final_verdict is RiskVerdict.REJECT
    assert "RR-1" in failed_ids(decision)


def test_unfilled_sale_cannot_release_leverage_headroom():
    engine = RiskEngine(risk_config(max_leverage=D("0.8")))
    held = PortfolioState(
        T, (Position(B, 4000.0, 200.0),), 200000.0, PortfolioStateSource.SYSTEM_BELIEF
    )
    decision = engine.evaluate(
        cand(hint=0.2),
        ctx(engine, portfolio=held, pending_intents=(PendingIntent(B, Action.SELL, 1000),)),
    )
    assert "RR-2" in failed_ids(decision)


def test_opposite_pending_sides_do_not_net_buy_exposure():
    engine = RiskEngine(risk_config(max_gross_exposure_fraction=D("0.8")))
    held = PortfolioState(
        T, (Position(B, 3000.0, 200.0),), 400000.0, PortfolioStateSource.SYSTEM_BELIEF
    )
    pending = (PendingIntent(B, Action.BUY, 1000), PendingIntent(B, Action.SELL, 1000))
    decision = engine.evaluate(cand(hint=0.2), ctx(engine, portfolio=held, pending_intents=pending))
    assert "RR-1" in failed_ids(decision)


def test_only_booked_sell_fills_release_exposure():
    engine = RiskEngine(risk_config(max_gross_exposure_fraction=D("0.8")))
    held = PortfolioState(
        T, (Position(B, 4000.0, 200.0),), 200000.0, PortfolioStateSource.SYSTEM_BELIEF
    )
    pending = (PendingIntent(B, Action.SELL, 2000),)
    before = engine.evaluate(cand(hint=0.2), ctx(engine, portfolio=held, pending_intents=pending))
    assert before.final_verdict is RiskVerdict.REJECT
    # A 1,000-share fill is now in both positions and cash; only its effect is released.
    booked = replace(held, positions=(Position(B, 3000.0, 200.0),), cash_balance=400000.0)
    after = engine.evaluate(
        cand(hint=0.2),
        ctx(
            engine,
            portfolio=booked,
            pending_intents=(PendingIntent(B, Action.SELL, 1000),),
        ),
    )
    assert after.final_verdict is RiskVerdict.APPROVE
    assert after.approved_qty == 2000


def test_pending_sale_encumbers_shares_and_pending_buys_are_not_sellable():
    engine = RiskEngine(risk_config())
    held = PortfolioState(
        T, (Position(A, 50.0, 100.0),), 995000.0, PortfolioStateSource.SYSTEM_BELIEF
    )
    decision = engine.evaluate(
        cand(action=Action.SELL, hint=0),
        ctx(
            engine,
            portfolio=held,
            pending_intents=(PendingIntent(A, Action.SELL, 40), PendingIntent(A, Action.BUY, 100)),
        ),
    )
    assert decision.final_verdict is RiskVerdict.APPROVE
    assert decision.approved_qty == 10


@pytest.mark.parametrize(
    "quantity,side", [(True, Action.BUY), (1.5, Action.BUY), (-1, Action.SELL), (1, Action.HOLD)]
)
def test_invalid_pending_intent_vetoes_instead_of_under_reserving(quantity, side):
    engine = RiskEngine(risk_config())
    decision = engine.evaluate(
        cand(), ctx(engine, pending_intents=(PendingIntent(B, side, quantity),))
    )
    assert decision.final_verdict is RiskVerdict.REJECT


def test_pending_sale_does_not_create_cash_or_a_replacement_buy():
    decision = size_order(
        cand(hint=0.4), rd(), inputs(held=3000, cash=0, pending_sell_qty=3000), sizing_config()
    )
    assert decision.outcome is SizingOutcome.NO_TRADE
    assert decision.order_request is None
    # Even with cash, a resting sale must not reduce the current target holding.
    funded = size_order(cand(), rd(), inputs(held=3000, pending_sell_qty=3000), sizing_config())
    assert funded.outcome is SizingOutcome.NO_TRADE


def test_pending_buy_in_another_instrument_reserves_cash():
    decision = size_order(
        cand(), rd(), inputs(cash=100000, pending_buy_notional=D(90000)), sizing_config()
    )
    assert decision.quantity == 100


@pytest.mark.parametrize("reserved", [D(-1), D("NaN"), D("Infinity"), 100, True, D(99)])
def test_invalid_or_understated_reservation_cannot_produce_an_order(reserved):
    decision = size_order(
        cand(), rd(), inputs(pending_buy_qty=1, pending_buy_notional=reserved), sizing_config()
    )
    assert decision.outcome is SizingOutcome.REJECTED_INVALID_INPUT
    assert decision.order_request is None


class StaggeredBuys:
    """One new instrument each cycle lets earlier orders remain independently resting."""

    strategy_version_id = "synthetic-staggered-reservations-v1"

    def __init__(self, simultaneous=False):
        self.simultaneous = simultaneous

    def generate_candidate_trades(self, snapshots, universe, previous_universe):
        candidates = []
        for snapshot in snapshots:
            index = (snapshot.decision_timestamp - TEST_START).days // 7
            chosen = (
                (index == 0)
                if self.simultaneous
                else (0 <= index < 3 and snapshot.instrument_id == ISINS[index])
            )
            if chosen:
                candidates.append(
                    CandidateTrade(
                        instrument_id=snapshot.instrument_id,
                        timestamp=snapshot.decision_timestamp,
                        action=Action.BUY,
                        size_hint=0.8,
                        confidence=1.0,
                        uncertainty_band=None,
                        rationale="SYNTHETIC reservation test",
                        input_snapshot_id=snapshot.snapshot_id,
                        strategy_version_id=self.strategy_version_id,
                        model_version_id=None,
                    )
                )
        return candidates


def reservation_run(mode, simultaneous=False, varied_prices=False, journals=None):
    original = SimulatedBrokerAdapter.advance
    clock = {"cycle": 0}

    def advance(broker, timestamp, prices):
        clock["cycle"] += 1
        if mode == "resting" or clock["cycle"] == 1:
            return []
        terminal_cycle = 2 if mode == "rejected" else 3
        if mode in ("cancelled", "rejected") and clock["cycle"] >= terminal_cycle:
            # A broker-confirmed terminal outcome: no active remainder after settlement.
            for order in broker._orders.values():
                if order.request.instrument_id == ISINS[0] and order.order.state in (
                    OrderState.ACKNOWLEDGED,
                    OrderState.PARTIALLY_FILLED,
                ):
                    if mode == "cancelled":
                        broker.cancel_order(broker.authenticate(), order.order.broker_order_id)
                    else:
                        broker._stop(order, timestamp, "synthetic rejected remainder")
            return []
        return original(broker, timestamp, prices)

    data = weekly_bars(isins=ISINS[:3], weeks=4, growth=lambda _: 0, start=TEST_START)
    if varied_prices:
        data = [
            replace(
                bar,
                open=bar.open * factor,
                high=bar.high * factor,
                low=bar.low * factor,
                close=bar.close * factor,
            )
            for bar in data
            for factor in (2 ** ISINS.index(bar.instrument_id),)
        ]
    policy = pipeline(
        risk=risk_config(
            max_position_fraction=D("0.9"), max_gross_exposure_fraction=D(3), max_leverage=D(3)
        ),
        broker=broker_config(max_fill_fraction_per_bar=D("0.5")),
    )
    cfg = replace(
        config(),
        split=replace(config().split, test_end=TEST_START + timedelta(days=21)),
        order_rejection_policy=OrderRejectionPolicy.REJECT_AND_CONTINUE,
    )
    with patch.object(SimulatedBrokerAdapter, "advance", advance):

        def journal_factory(run_id):
            journal = InMemoryJournal(run_id)
            if journals is not None:
                journals.append(journal)
            return journal

        return JournaledHarness().run(
            cfg,
            StaggeredBuys(simultaneous),
            data,
            [universe(ISINS[:3])],
            policy,
            journal_factory=journal_factory,
        )


@pytest.mark.parametrize("simultaneous", [False, True])
@pytest.mark.parametrize("varied_prices", [False, True])
def test_execution_runner_reserves_whole_pending_book_before_each_submission(
    simultaneous,
    varied_prices,
):
    result = reservation_run("resting", simultaneous, varied_prices)
    assert result.run.succeeded, result.run.failure
    orders = result.orders
    assert sum(
        D(order["quantity"])
        * D(100)
        * (D(2) ** ISINS.index(order["instrument_id"]) if varied_prices else D(1))
        for order in orders
    ) <= D(1000000)
    assert len(orders) == 2
    assert [order["quantity"] for order in orders] == [7920, 1040 if varied_prices else 2080]
    assert all(order["filled_quantity"] == 0 for order in orders)


def test_journal_records_the_whole_book_reservation_used_for_sizing():
    journals = []
    result = reservation_run("resting", journals=journals)
    assert result.run.succeeded, result.run.failure
    evidence = [
        event.payload["inputs"]["pending_buy_notional"]
        for event in journals[0].events()
        if event.event_type is EventType.SIZING_EVALUATED
    ]
    assert [D(value) for value in evidence] == [D(0), D(792000), D(1000000)]


def test_partial_fill_books_cash_and_reserves_only_the_remainder():
    result = reservation_run("partial")
    assert result.run.succeeded, result.run.failure
    second = next(row for row in result.sizing_decisions if row["instrument_id"] == ISINS[1])
    cash = result.run.equity_curve[1]["cash"]
    # 3,960 filled, 3,960 still pending at the 100 reference price.
    expected = int((D(str(cash)) - D(396000)) // D(100))
    assert second["quantity"] == expected
    assert all(row["ok"] for row in result.reconciliations)


@pytest.mark.parametrize("mode", ["cancelled", "rejected"])
def test_confirmed_terminal_remainder_releases_its_reservation(mode):
    result = reservation_run(mode)
    assert result.run.succeeded, result.run.failure
    first = next(row for row in result.orders if row["instrument_id"] == ISINS[0])
    assert (
        first["final_state"]
        == (OrderState.CANCELLED if mode == "cancelled" else OrderState.REJECTED).value
    )
    assert first["filled_quantity"] == (3960 if mode == "cancelled" else 0)
    third = next(row for row in result.sizing_decisions if row["instrument_id"] == ISINS[2])
    cash = D(str(result.run.equity_curve[2]["cash"]))
    second = next(row for row in result.orders if row["instrument_id"] == ISINS[1])
    assert third["quantity"] == int((cash - D(second["quantity"]) * D(100)) // D(100))
