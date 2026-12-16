"""Future candle outcomes must not alter decisions made while that candle is forming.

All clocks, books, strategy choices and numerical limits are synthetic test fixtures.
"""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from domain.models.market_data import MarketData
from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    VersionedObservation,
)
from research.harness.failures import RunStatus
from research.harness.intraday import ASSUMPTION
from research.harness.runner import ResearchHarness
from shared.costs.models import TradeType
from tests.remediation.test_intraday_execution import INST, OPEN, BuyOnce, at, policy, quote
from tests.unit._pipeline_helpers import (
    JournaledHarness,
    broker_config,
    config,
    pipeline,
    universe,
)


class SeenStrategy(BuyOnce):
    def __init__(self, threshold=0):
        super().__init__()
        self.threshold = threshold
        self.seen = []

    def generate_candidate_trades(self, snapshots, current, previous):
        self.seen.extend(snapshots)
        if snapshots[0].reference_price is None or snapshots[0].reference_price <= self.threshold:
            return []
        return super().generate_candidate_trades(snapshots, current, previous)


def rows(close, available=125):
    first = MarketData(INST, OPEN, 100, 101, 99, 100, 1000, "SYNTHETIC", at(61), "blind")
    second = MarketData(
        INST,
        at(60),
        100,
        max(101, close),
        min(99, close),
        close,
        99999 if close > 100 else 2,
        "SYNTHETIC",
        at(available if available is not None and available >= 120 else 125),
        "blind",
    )
    return [
        VersionedObservation(
            first, available_at=at(61), basis=AvailabilityBasis.SYNTHETIC_DECLARED
        ),
        VersionedObservation(
            second,
            available_at=at(available) if available is not None else None,
            basis=(
                AvailabilityBasis.SYNTHETIC_DECLARED
                if available is not None
                else AvailabilityBasis.UNKNOWN
            ),
        ),
    ]


def execute(kind, observations, strategy):
    cfg = config(
        initial_capital="10000",
        trade_type=TradeType.INTRADAY,
        execution_assumption=ASSUMPTION,
        intraday=policy(),
    )
    cfg = replace(cfg, split=replace(cfg.split, test_start=OPEN, test_end=at(420)))
    books = [quote(s) for s in (61, 62, 90, 119, 120, 121, 124, 125, 126, 300, 360, 361, 420)]
    harness = (ResearchHarness if kind == "research" else JournaledHarness)(
        availability=AvailabilityLedger(observations), execution_quotes=books
    )
    args = (
        cfg,
        strategy,
        [o.market_data for o in observations],
        [universe((INST,), effective=OPEN - timedelta(days=1))],
    )
    if kind == "research":
        return harness.run(*args)
    return harness.run(
        *args,
        pipeline(broker=broker_config(initial_cash=Decimal(10000), trade_type=TradeType.INTRADAY)),
    ).run


def snapshot_prefix(strategy, before):
    return [
        (
            s.decision_timestamp,
            s.snapshot_id,
            s.reference_price,
            dict(s.feature_values),
            s.source_refs,
        )
        for s in strategy.seen
        if s.decision_timestamp < before
    ]


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize("available", [120, 125])
def test_unfinished_or_unpublished_candle_outcome_cannot_rewrite_earlier_trading(kind, available):
    low, high = SeenStrategy(), SeenStrategy()
    a = execute(kind, rows(90, available), low)
    b = execute(kind, rows(150, available), high)
    assert a.status is b.status is RunStatus.COMPLETED, (a.failure, b.failure)
    cutoff = at(available)
    prefix = snapshot_prefix(low, cutoff)
    assert prefix and prefix == snapshot_prefix(high, cutoff)
    assert all(s[2] == 100 and all(ref.timestamp == OPEN for ref in s[4]) for s in prefix)
    # This includes decisions at the forming candle's open and, for delayed delivery,
    # after its completion but before its published close is available.
    assert any(s[0] == at(90) for s in prefix)
    if available == 125:
        assert any(s[0] == at(124) for s in prefix)

    def decisions(result):
        return [
            tuple(
                d[k]
                for k in (
                    "decision_timestamp",
                    "candidate_id",
                    "snapshot_id",
                    "action",
                    "reference_price",
                )
            )
            for d in result.decisions
            if d["decision_timestamp"] < cutoff
        ]

    assert decisions(a) and decisions(a) == decisions(b)

    def fills(result):
        return [
            (
                t["decision_timestamp"],
                t["fill_timestamp"],
                t["side"],
                t["quantity"],
                t["fill_price"],
            )
            for t in result.trades
            if t["fill_timestamp"] < cutoff
        ]

    assert fills(a) and fills(a) == fills(b)
    assert fills(a)[0][1] == at(62)  # An actual fill while the next candle is forming.
    assert next(s.reference_price for s in low.seen if s.decision_timestamp == cutoff) == 90
    assert next(s.reference_price for s in high.seen if s.decision_timestamp == cutoff) == 150


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize("available", [120, 125])
def test_close_based_signal_waits_for_publication_and_fills_only_on_a_later_book(kind, available):
    strategy = SeenStrategy(threshold=110)
    result = execute(kind, rows(150, available), strategy)
    assert result.status is RunStatus.COMPLETED, result.failure
    buy = next(t for t in result.trades if t["side"] == "BUY")
    assert buy["decision_timestamp"] == at(available)
    assert buy["fill_timestamp"] == at(available + 1)
    assert buy["fill_price"] == Decimal(101)  # Recorded ask, not the candle's close of 150.
    assert all(t["fill_timestamp"] > t["decision_timestamp"] for t in result.trades)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize("available", [60, 119, None])
def test_early_or_unknown_candle_publication_cannot_reach_the_strategy(kind, available):
    strategy = SeenStrategy()
    result = execute(kind, rows(150, available), strategy)
    assert result.status is RunStatus.FAILED
    assert result.metrics is None
    assert not strategy.seen and not result.trades
