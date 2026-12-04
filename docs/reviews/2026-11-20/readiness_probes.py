"""Offline audit diagnostics. These report observed defects, not acceptance-test passes.

Run from the repository root:
    .venv/bin/python docs/reviews/2026-11-20/readiness_probes.py

Uses synthetic fixtures and temporary files only. No network or credentials.
When fixing a finding, turn its expected invariant into a normal regression test.
"""

# This standalone diagnostic adds the checkout to sys.path before project imports.
# ruff: noqa: E402

from __future__ import annotations

import json
import sys
import tempfile
import tomllib
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from data.live.feed_contract import FeedFrame, FeedSupervisor
from data.live.feed_pipeline import FeedPipeline
from data.live.quality import QualityEngine
from data.live.upstox_v3 import UpstoxV3Mapper
from domain.models.enums import Action, PortfolioStateSource
from domain.models.portfolio import PortfolioState, Position
from markets.lane import DataProvenance, MarketLane
from observability.prediction_ledger.ledger import PredictionLedger
from prediction_ledger.reader import LedgerReader
from research.confirmatory.protocol import ConfirmatoryHoldoutRegistry
from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    VersionedObservation,
)
from risk_execution.risk_engine.context import PendingIntent
from risk_execution.risk_engine.engine import RiskEngine
from shared.costs.models import TradeType, TransactionSide
from tests.slice13.helpers import T0, obs, policy, pred
from tests.slice13c.test_internal_paper_broker import A0, at, broker, lv, req, tick
from tests.unit._pipeline_helpers import (
    TEST_START,
    JournaledHarness,
    config,
    pipeline,
    risk_config,
    tier2,
    universe,
    weekly_bars,
)
from tests.unit.test_risk_engine import B, T, cand, ctx


def diagnostics():
    out = []

    def record(key, invariant, observed, violated):
        out.append(
            dict(
                id=key,
                expected_invariant=invariant,
                observed=observed,
                finding_reproduced=bool(violated),
            )
        )

    b, s = broker()
    b.place_order(s, req("duplicate-tick", qty=20.0))
    packet = tick(1, [lv(10, 99, 10, 100)])
    first = b.on_tick(packet)
    second = b.on_tick(packet)
    quantities = [[r.fill.quantity for r in x] for x in (first, second)]
    record(
        "F02",
        "Replaying the identical market tick must not replenish liquidity",
        quantities,
        bool(second),
    )

    b, s = broker()
    b.place_order(s, req("stale-tick"))
    stale = replace(tick(2, [lv(10, 99, 10, 100)]), event_time=at(-86400))
    fills = b.on_tick(stale)
    record(
        "F03",
        "A one-day-old market tick cannot execute a new paper order",
        {"fill_count": len(fills), "event_age_seconds": 86402},
        bool(fills),
    )

    b, s = broker(replace(A0, order_ttl_seconds=D("10")))
    status = b.place_order(s, req("ttl-without-symbol-tick"))
    b.on_tick(tick(100, [], inst="OTHER"))
    state = b.get_order_status(s, status.broker_order_id).state.value
    record(
        "F04",
        "TTL is enforced even if this instrument stops producing ticks",
        {"elapsed_seconds": 100, "ttl_seconds": 10, "state": state},
        state == "ACKNOWLEDGED",
    )

    q = QualityEngine(policy())
    first = q.assess(obs(lag=600))
    revised = q.assess(obs(lag=601, revision=1))
    record(
        "F05",
        "A higher revision must not bypass the maximum delivery-lag rule",
        {
            "original": first.verdict.value,
            "revision": revised.verdict.value,
            "revision_usable": revised.usable,
        },
        revised.usable,
    )

    pipe = FeedPipeline(
        UpstoxV3Mapper({}, DataProvenance.REPLAY, clock=lambda: T0),
        FeedSupervisor(timedelta(seconds=5)),
    )
    result = pipe.process(FeedFrame(T0, b"\xff", "audit", 1))
    record(
        "F06",
        "Malformed bytes alone cannot establish usable market data",
        {"rejections": [r.reason for r in result.rejections], "usable": pipe.usable(T0)},
        bool(result.rejections) and pipe.usable(T0),
    )

    with tempfile.TemporaryDirectory() as d:
        h = ConfirmatoryHoldoutRegistry(d, MarketLane.IN_EQUITIES)
        h.declare("h1", T0, T0 + timedelta(days=30))
        h.mark_exposed("h1", "already inspected")
        before = h.overlaps_exposed(T0, T0 + timedelta(days=30))
        h.declare("h1", T0, T0 + timedelta(days=30))
        after = h.overlaps_exposed(T0, T0 + timedelta(days=30))
        record(
            "F07",
            "Redeclaring a holdout cannot erase its exposure history",
            {"blocked_before": before, "blocked_after": after},
            before and not after,
        )

    e = RiskEngine(
        risk_config(
            max_position_fraction=D("0.8"),
            max_gross_exposure_fraction=D("0.8"),
            max_leverage=D("1"),
        )
    )
    pf = PortfolioState(
        as_of_timestamp=T,
        positions=(Position(B, 4000.0, 200.0),),
        cash_balance=200000.0,
        source=PortfolioStateSource.SYSTEM_BELIEF,
    )
    c = cand(hint=0.2)
    rd = e.evaluate(c, ctx(e, portfolio=pf, pending_intents=(PendingIntent(B, Action.SELL, 1000),)))
    record(
        "F08",
        "Unfilled sells must not release exposure headroom for independent buys",
        {
            "verdict": rd.final_verdict.value,
            "held_notional": "800000",
            "new_buy_target": "200000",
            "gross_limit": "800000",
        },
        rd.final_verdict.value == "APPROVE",
    )

    b, s = broker()
    b.place_order(s, req("conflicting-key", qty=10.0))
    repeated = b.place_order(s, req("conflicting-key", qty=20.0))
    record(
        "F09",
        "An idempotency key reused with a different order payload is rejected",
        {
            "duplicate": repeated.duplicate,
            "returned_quantity": repeated.quantity,
            "requested_quantity": 20,
        },
        repeated.duplicate and repeated.quantity == 10,
    )

    with tempfile.TemporaryDirectory() as d:
        ledger = PredictionLedger(d, MarketLane.US_EQUITIES)
        original = pred()
        ledger.record(original, T0)
        future_created = replace(
            original, created_at=T0 + timedelta(hours=2), input_available_at=T0 + timedelta(hours=2)
        )
        ledger.correct(future_created, T0 + timedelta(seconds=1), "audit inconsistent correction")
        effective = LedgerReader(d, MarketLane.US_EQUITIES).views()[0]
        record(
            "F10",
            "A correction cannot be recorded before its own creation and inputs",
            {
                "scoreable": effective.scoreable,
                "created_after_window_end": effective.record.created_at
                > effective.record.valid_until,
            },
            effective.scoreable and effective.record.created_at > effective.record.valid_until,
        )

    conf = tomllib.loads((ROOT / "pyproject.toml").read_text())
    included = set(conf["tool"]["setuptools"]["packages"])
    required = {
        "data.live",
        "data.disclosures",
        "data.features",
        "feed_transports",
        "markets",
        "prediction_ledger",
        "console_api",
        "model_providers",
        "simulation.multi_market",
        "risk_execution.external_paper",
        "research.ai_eval",
        "research.confirmatory",
    }
    missing = sorted(required - included)
    record(
        "F11",
        "Installable distribution includes the implemented runtime packages",
        {"missing_explicit_packages": missing},
        bool(missing),
    )

    data = weekly_bars()
    late_ledger = AvailabilityLedger(
        [
            VersionedObservation(
                m,
                available_at=TEST_START + timedelta(days=2000),
                basis=AvailabilityBasis.SYNTHETIC_DECLARED,
            )
            for m in data
        ]
    )
    strategy, builder = tier2()
    run = JournaledHarness(availability=late_ledger).run(
        config(), strategy, data, [universe()], pipeline(builder)
    )
    record(
        "F12",
        "The execution harness must respect its supplied availability ledger",
        {
            "status": run.run.status.value,
            "orders_submitted": run.summary["orders_submitted"],
            "available_records_during_window": len(
                late_ledger.resolve(TEST_START + timedelta(days=150))
            ),
        },
        run.summary["orders_submitted"] > 0,
    )

    b, s = broker(cash="2000000", trade_type=TradeType.INTRADAY)
    b.place_order(s, req("partial-fees", qty=10000.0))
    for second in (1, 2):
        b.on_tick(tick(second, [lv(10000, 99, 5000, 100)]))
    booked = sum(f.cost.amount("IN_BROKERAGE") for f in b.paper_fills)
    one_order = b._neutral.estimate(TransactionSide.BUY, TradeType.INTRADAY, 10000, D("100"))
    expected = one_order.amount("IN_BROKERAGE")
    record(
        "F13",
        "An intraday per-order brokerage cap does not reset on every partial fill",
        {"booked_brokerage": str(booked), "same_order_cap": str(expected)},
        booked > expected,
    )
    return out


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "evidence": "SYNTHETIC_OFFLINE_DIAGNOSTIC",
                "note": "Reproduced means a defect was observed, not a safety gate passed.",
                "findings": diagnostics(),
            },
            indent=2,
        )
    )
