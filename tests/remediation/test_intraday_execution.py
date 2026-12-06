"""Manufactured clocks/books test mechanics; these values approve no actual session."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

import pytest

from data.live.quote import DepthLevel, QuoteObservation
from domain.models.enums import Action
from domain.models.market_data import MarketData
from domain.models.trade import CandidateTrade
from markets.lane import DataProvenance, MarketLane, SessionPhase
from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    VersionedObservation,
)
from research.harness.config import config_payload
from research.harness.failures import RunStatus
from research.harness.intraday import ASSUMPTION, IntradayPolicy
from research.harness.runner import ResearchHarness
from risk_execution.risk_engine.config import KillSwitchState
from shared.costs import CostInputs, CostModel, TransactionSide
from shared.costs.models import TradeType
from tests.unit._pipeline_helpers import (
    JournaledHarness,
    broker_config,
    config,
    pipeline,
    risk_config,
    universe,
)

OPEN = datetime(2026, 12, 4, 3, 45, tzinfo=UTC)
INST = "INE002A01018"


def at(s):
    return OPEN + timedelta(seconds=s)


def policy(**over):
    values = dict(
        session_open=OPEN,
        entry_cutoff=at(300),
        square_off=at(360),
        flat_deadline=at(420),
        calendar_ref="SYNTHETIC-SESSION-ONLY",
        bar_seconds=60,
        tick_size=Decimal(".05"),
        stop_fraction=Decimal(".02"),
        target_multiple=Decimal(2),
        participation_fraction=Decimal(1),
        slippage_bps=Decimal(0),
        max_book_age_seconds=120,
        max_signal_age_seconds=180,
        book_time_basis="SYNTHETIC_BOOK_EVENT",
    )
    return IntradayPolicy(**(values | over))


def quote(s, bid=100, ask=101, quantity=100, **over):
    values = dict(
        lane=MarketLane.IN_EQUITIES,
        provider_id="SYNTH",
        instrument_id=INST,
        provider_instrument_key=INST,
        venue="NSE",
        event_time=at(s),
        available_time=at(s),
        ingestion_time=at(s),
        ltp=100,
        currency="INR",
        provenance=DataProvenance.SYNTHETIC,
        depth=(DepthLevel(quantity, bid, quantity, ask),),
        session=SessionPhase.REGULAR,
        source_ref=f"fixture:{s}",
        frame_sha256=f"{s:064x}",
        book_time=at(s),
        book_time_basis="SYNTHETIC_BOOK_EVENT",
    )
    return QuoteObservation(**(values | over))


class BuyOnce:
    strategy_version_id = str(uuid5(NAMESPACE_URL, "intraday-fixture-strategy"))

    def __init__(self):
        self.done = False

    def generate_candidate_trades(self, snapshots, current, previous):
        if self.done:
            return []
        snap = snapshots[0]
        self.done = True
        return [
            CandidateTrade(
                INST,
                snap.decision_timestamp,
                Action.BUY,
                1.0,
                "synthetic entry",
                snap.snapshot_id,
                self.strategy_version_id,
                size_hint=0.1,
                candidate_id=str(uuid5(NAMESPACE_URL, "intraday-fixture-entry")),
            )
        ]


def run(
    kind,
    *,
    quotes=None,
    plan=None,
    availability=61,
    cfg_over=None,
    pc_over=None,
    universe_schedule=None,
):
    bar = MarketData(INST, OPEN, 100, 101, 99, 100, 1000, "SYNTHETIC", OPEN, "fixture")
    ledger = AvailabilityLedger(
        [
            VersionedObservation(
                bar, available_at=at(availability), basis=AvailabilityBasis.SYNTHETIC_DECLARED
            )
        ]
    )
    cfg = config(
        initial_capital="10000",
        trade_type=TradeType.INTRADAY,
        execution_assumption=ASSUMPTION,
        intraday=plan or policy(),
    )
    cfg = replace(
        cfg, split=replace(cfg.split, test_start=OPEN, test_end=at(420)), **(cfg_over or {})
    )
    quotes = (
        quotes
        if quotes is not None
        else [
            quote(61),
            quote(62),
            quote(300, 102, 103),
            quote(360, 102, 103),
            quote(361, 102, 103),
            quote(420, 102, 103),
        ]
    )
    cls = ResearchHarness if kind == "research" else JournaledHarness
    harness = cls(availability=ledger, execution_quotes=tuple(quotes))
    args = (
        cfg,
        BuyOnce(),
        [bar],
        universe_schedule or [universe((INST,), effective=OPEN - timedelta(days=1))],
    )
    if kind == "research":
        result = harness.run(*args)
        return result, result
    pc = pipeline(
        broker=broker_config(initial_cash=Decimal("10000"), trade_type=TradeType.INTRADAY),
        **(pc_over or {}),
    )
    result = harness.run(*args, pc)
    return result.run, result


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_public_run_enters_later_and_closes_before_deadline(kind):
    result, _ = run(kind)
    assert result.status is RunStatus.COMPLETED, result.failure
    assert not result.final_positions
    assert result.contamination_report["intraday"]["session_flat_confirmed"]
    assert {t["side"] for t in result.trades} == {"BUY", "SELL"}
    assert all(t["fill_timestamp"] > t["decision_timestamp"] for t in result.trades)
    assert all(t["execution_assumption"] == ASSUMPTION for t in result.trades)
    assert result.trades[0]["fill_price"] == Decimal(101)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_unknown_exit_never_becomes_a_clean_session(kind):
    result, _ = run(kind, quotes=[quote(61), quote(62), quote(300), quote(360)])
    assert result.status is RunStatus.FAILED
    assert result.final_positions
    assert not any(t["side"] == "SELL" for t in result.trades)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_unknown_session_cannot_fill_entry(kind):
    qs = [quote(s, session=SessionPhase.UNKNOWN) for s in (61, 62, 300, 360, 361, 420)]
    result, _ = run(kind, quotes=qs)
    assert not result.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_incomplete_bar_availability_is_rejected(kind):
    result, _ = run(kind, availability=0)
    assert result.status is RunStatus.FAILED
    assert not result.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_gap_entry_reprices_and_reduces_quantity(kind):
    result, _ = run(
        kind,
        quotes=[
            quote(61),
            quote(62, 149, 150),
            quote(300, 149, 150),
            quote(360, 149, 150),
            quote(361, 149, 150),
            quote(420, 149, 150),
        ],
    )
    assert result.status is RunStatus.COMPLETED, result.failure
    buy = next(t for t in result.trades if t["side"] == "BUY")
    assert buy["fill_price"] == Decimal(150)
    assert buy["quantity"] == 6


def test_policy_changes_change_config_payload():
    a = config(trade_type=TradeType.INTRADAY, execution_assumption=ASSUMPTION, intraday=policy())
    b = replace(a, intraday=policy(square_off=at(350)))
    assert config_payload(a) != config_payload(b)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize("trigger,fill,reason", [(95, 90, "STOP"), (106, 105, "TARGET")])
def test_partial_entry_is_cancelled_before_bracket_exit_and_gap_fill(kind, trigger, fill, reason):
    qs = [
        quote(61),
        quote(62, quantity=2),
        quote(63, trigger, trigger + 1),
        quote(64, fill, fill + 1),
        quote(300, fill, fill + 1),
        quote(360, fill, fill + 1),
        quote(420, fill, fill + 1),
    ]
    result, _ = run(kind, quotes=qs)
    assert result.status is RunStatus.COMPLETED, result.failure
    buys = [t for t in result.trades if t["side"] == "BUY"]
    sells = [t for t in result.trades if t["side"] == "SELL"]
    assert sum(t["quantity"] for t in buys) == sum(t["quantity"] for t in sells) == 2
    assert sells[0]["fill_timestamp"] == at(64)
    assert sells[0]["fill_price"] == Decimal(fill)
    assert reason in sells[0]["rationale"]
    assert result.contamination_report["intraday"]["entry_cancellations"]


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_duplicate_packet_at_new_receipt_does_not_recreate_liquidity(kind):
    first = quote(62, quantity=2)
    repeated = replace(
        first, available_time=at(63), ingestion_time=at(63), source_ref="redelivered"
    )
    qs = [
        quote(61),
        first,
        repeated,
        quote(300, 102, 103),
        quote(360, 102, 103),
        quote(361, 102, 103),
        quote(420, 102, 103),
    ]
    result, _ = run(kind, quotes=qs)
    assert result.status is RunStatus.COMPLETED, result.failure
    assert sum(t["quantity"] for t in result.trades if t["side"] == "BUY") == 2


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize(
    "over",
    [
        dict(book_time=None),
        dict(book_time_basis="UNKNOWN"),
        dict(book_time=at(-500)),
        dict(event_time=at(1000)),
        dict(depth=(DepthLevel(10, 102, 10, 101),)),
        dict(depth=()),
    ],
)
def test_bad_execution_evidence_fails_without_entry(kind, over):
    result, _ = run(kind, quotes=[quote(61), quote(62, **over)])
    assert result.status is RunStatus.FAILED
    assert not result.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_partial_exit_remainder_at_deadline_is_failure(kind):
    qs = [
        quote(61),
        quote(62),
        quote(300, 102, 103),
        quote(360, 102, 103),
        quote(361, 102, 103, quantity=1),
        quote(420, 102, 103, quantity=1),
    ]
    result, _ = run(kind, quotes=qs)
    assert result.status is RunStatus.FAILED
    assert result.final_positions
    assert sum(t["quantity"] for t in result.trades if t["side"] == "SELL") == 2


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_entry_at_cutoff_is_never_filled(kind):
    result, _ = run(kind, quotes=[quote(61), quote(300), quote(360), quote(420)])
    assert not result.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_intraday_fees_are_the_shared_schedule_and_not_delivery(kind):
    result, _ = run(kind)
    assert result.status is RunStatus.COMPLETED, result.failure
    model = CostModel()
    for t in result.trades:
        side = TransactionSide.BUY if t["side"] == "BUY" else TransactionSide.SELL
        expected = model.estimate(
            CostInputs(
                side,
                TradeType.INTRADAY,
                t["quantity"],
                t["fill_price"],
                result.config["cost_schedule_version"],
            )
        )
        actual = t["cost_estimate"]
        assert actual.total_cost == expected.total_cost
        assert actual.stt == expected.stt
        assert actual.brokerage == expected.brokerage


def test_pipeline_kill_switch_cannot_be_bypassed_by_intraday_mode():
    result, p = run("pipeline", pc_over={"kill_switch": KillSwitchState.ACTIVE})
    assert not result.trades
    assert p.summary["risk_vetoes"] > 0


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_fragmented_fills_book_one_cumulative_order_fee(kind):
    qs = [
        quote(61),
        quote(62, quantity=4),
        quote(63, quantity=4),
        quote(64, quantity=4),
        quote(300, 102, 103),
        quote(360, 102, 103),
        quote(361, 102, 103, quantity=4),
        quote(362, 102, 103, quantity=4),
        quote(363, 102, 103, quantity=4),
        quote(420, 102, 103),
    ]
    result, _ = run(kind, quotes=qs)
    assert result.status is RunStatus.COMPLETED, result.failure
    model = CostModel()
    for side, transaction in [("BUY", TransactionSide.BUY), ("SELL", TransactionSide.SELL)]:
        trades = [t for t in result.trades if t["side"] == side]
        assert len(trades) == 3
        total = sum(t["quantity"] for t in trades)
        expected = model.estimate(
            CostInputs(
                transaction,
                TradeType.INTRADAY,
                total,
                trades[0]["fill_price"],
                result.config["cost_schedule_version"],
            )
        )
        assert sum(t["cost_estimate"].total_cost for t in trades) == expected.total_cost
    assert len({d.decision_id for d in result.decision_records}) == len(result.decision_records)


def test_fill_rechecks_do_not_count_as_new_order_submissions():
    result, p = run("pipeline", pc_over={"risk": risk_config(max_orders_per_window=2)})
    assert result.status is RunStatus.COMPLETED, result.failure
    assert p.summary["orders_submitted"] == 2
    assert sum(bool(r.get("intraday_fill_recheck")) for r in p.risk_decisions) >= 2


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_slippage_is_adverse_and_rounded_to_execution_tick(kind):
    result, _ = run(kind, plan=policy(slippage_bps=Decimal(10)))
    assert result.status is RunStatus.COMPLETED, result.failure
    assert result.trades[0]["fill_price"] == Decimal("101.15")
    assert result.trades[-1]["fill_price"] == Decimal("101.85")


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_later_quote_changes_cannot_rewrite_earlier_entry(kind):
    a, _ = run(kind)
    b, _ = run(
        kind,
        quotes=[
            quote(61),
            quote(62),
            quote(300, 103, 104),
            quote(360, 103, 104),
            quote(361, 103, 104),
            quote(420, 103, 104),
        ],
    )
    assert a.status is b.status is RunStatus.COMPLETED
    assert a.run_id != b.run_id

    def prefix(r):
        return [
            (x["fill_timestamp"], x["fill_price"], x["quantity"])
            for x in r.trades
            if x["side"] == "BUY"
        ]

    assert prefix(a) == prefix(b)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize(
    "over",
    [
        dict(tick_size=Decimal(0)),
        dict(participation_fraction=Decimal(0)),
        dict(entry_cutoff=at(500)),
        dict(flat_deadline=at(90000)),
        dict(book_time_basis="UNKNOWN"),
        dict(max_signal_age_seconds=0),
        dict(session_open=OPEN.replace(tzinfo=None)),
    ],
)
def test_invalid_policy_is_a_failed_artifact(kind, over):
    result, _ = run(kind, plan=policy(**over))
    assert result.status is RunStatus.FAILED
    assert not result.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_intraday_has_explicit_version_and_delivery_default_remains_refused(kind):
    result, _ = run(kind)
    assert result.harness_version.endswith("-intraday-v1")
    result, _ = run(kind, cfg_over={"intraday": None})
    assert result.status is RunStatus.FAILED
    assert not result.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_dynamic_universe_outside_single_instrument_contract_is_refused(kind):
    schedule = [
        universe((INST,), effective=OPEN - timedelta(days=1)),
        universe(("INE009A01021",), effective=at(62)),
    ]
    result, _ = run(kind, universe_schedule=schedule)
    assert result.status is RunStatus.FAILED
    assert not result.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_malformed_policy_is_a_recorded_failure_not_an_uncaught_exception(kind):
    result, _ = run(kind, cfg_over={"intraday": object()})
    assert result.status is RunStatus.FAILED
    assert not result.trades


def test_mark_freshness_uses_book_time_without_receipt_refresh():
    from research.harness.intraday import IntradayReplay

    bar = MarketData(INST, OPEN, 100, 101, 99, 100, 1000, "SYNTHETIC", OPEN, "fixture")
    ledger = AvailabilityLedger(
        [VersionedObservation(bar, available_at=at(61), basis=AvailabilityBasis.SYNTHETIC_DECLARED)]
    )
    q = quote(62, book_time=at(0))
    replay = IntradayReplay(ledger, [q], policy(), {})
    replay.observe(at(62))
    assert replay.bar_at(INST, at(120)) is not None
    assert replay.bar_at(INST, at(121)) is None


def test_fee_budget_can_refuse_last_share_without_zero_quantity_accrual():
    from domain.models.enums import OrderState
    from domain.models.order_request import OrderRequest, OrderType
    from research.harness.intraday import IntradayReplay
    from risk_execution.broker.adapters.simulated import SimulatedBrokerAdapter

    bar = MarketData(INST, OPEN, 100, 101, 99, 100, 1000, "SYNTHETIC", OPEN, "fixture")
    ledger = AvailabilityLedger(
        [VersionedObservation(bar, available_at=at(61), basis=AvailabilityBasis.SYNTHETIC_DECLARED)]
    )
    replay = IntradayReplay(ledger, [quote(62)], policy(), {})
    replay.observe(at(62))
    broker = SimulatedBrokerAdapter(
        broker_config(initial_cash=Decimal(101), trade_type=TradeType.INTRADAY)
    )
    session = broker.authenticate()
    broker.set_simulated_time(at(61))
    status = broker.place_order(
        session,
        OrderRequest(
            instrument_id=INST,
            side=Action.BUY,
            quantity=1,
            order_type=OrderType.MARKET,
            risk_decision_id="synthetic-risk",
            idempotency_key="synthetic-low-cash",
        ),
    )
    fills = broker.advance(
        at(62), {INST: Decimal(100)}, execution=replay, caps={status.broker_order_id: 1}
    )
    assert fills == ()
    assert broker.get_order_status(session, status.broker_order_id).state is OrderState.REJECTED
    assert broker.ledger_snapshot()["cash"] == Decimal(101)
    assert broker.ledger_snapshot()["positions"] == {}
    assert replay.capacity(INST, Action.BUY, at(62)) == 100
