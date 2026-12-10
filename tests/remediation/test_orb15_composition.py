"""Manufactured ORB-15 composition checks; no operating or economic qualification."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D

import pytest

from research.contamination.point_in_time import AvailabilityLedger
from research.harness.failures import RunStatus
from research.harness.runner import ResearchHarness
from shared.costs import TradeType
from tests.remediation.test_intraday_execution import INST, OPEN, BuyOnce, at, policy, quote
from tests.remediation.test_intraday_research_screen import observations, plan
from tests.unit._pipeline_helpers import (
    JournaledHarness,
    broker_config,
    config,
    pipeline,
    risk_config,
    universe,
)


def execute(
    kind,
    *,
    rows=None,
    quotes=None,
    plan_over=None,
    cfg_over=None,
    strategy_override=None,
    pc_over=None,
):
    from research.orb15 import Orb15Spec, Orb15Strategy

    rows = observations() if rows is None else rows
    rows = [replace(o, market_data=replace(o.market_data, instrument_id=INST)) for o in rows]
    ledger = AvailabilityLedger(rows)
    spec = Orb15Spec(INST, "synthetic", at(960), plan(**(plan_over or {})))
    p = policy(
        entry_cutoff=at(1200),
        square_off=at(1260),
        flat_deadline=at(1320),
        max_book_age_seconds=600,
        max_signal_age_seconds=3600,
        orb15=spec,
    )
    cfg = config(
        initial_capital="10000",
        trade_type=TradeType.INTRADAY,
        execution_assumption="NEXT_OBSERVED_BOOK_INTRADAY_V1",
        intraday=p,
    )
    cfg = replace(
        cfg, split=replace(cfg.split, test_start=OPEN, test_end=at(1320)), **(cfg_over or {})
    )
    qs = (
        quotes
        if quotes is not None
        else [
            quote(962, 101, 101.05),
            quote(963, 101.95, 102),
            quote(1200, 103, 103.05),
            quote(1260, 103, 103.05),
            quote(1261, 103, 103.05),
            quote(1320, 103, 103.05),
        ]
    )
    harness = (ResearchHarness if kind == "research" else JournaledHarness)(
        availability=ledger, execution_quotes=qs
    )
    strategy = strategy_override or Orb15Strategy(ledger, spec, session_open=OPEN)
    args = (
        cfg,
        strategy,
        [o.market_data for o in rows],
        [universe((INST,), effective=OPEN - timedelta(days=1))],
    )
    if kind == "research":
        r = harness.run(*args)
        return r, r
    r = harness.run(
        *args,
        pipeline(
            broker=broker_config(initial_cash=D(10000), trade_type=TradeType.INTRADAY),
            **({"risk": risk_config(max_position_fraction=D("0.5"))} | (pc_over or {})),
        ),
    )
    return r.run, r


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_orb_signal_executes_later_and_recomputes_geometry_and_loss_budget(kind):
    r, _ = execute(kind)
    assert r.status is RunStatus.COMPLETED, r.failure
    buy = next(x for x in r.trades if x["side"] == "BUY")
    assert buy["decision_timestamp"] == at(962)
    assert buy["fill_timestamp"] == at(963)
    assert buy["fill_price"] == D(102)
    orb = r.contamination_report["intraday"]["orb15"]
    assert orb["screen"]["signal"]["target_reference"] == D(104)
    assert orb["bracket"]["stop"] == D("99.5")
    assert orb["bracket"]["target"] == D(107)
    assert orb["entry_checks"][0]["modelled_loss_INR"] <= D(100)
    assert buy["quantity"] < orb["screen"]["signal"]["hypothetical_quantity"]
    assert not r.final_positions


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_range_stop_uses_later_gap_book_not_stop_price(kind):
    r, _ = execute(
        kind,
        quotes=[
            quote(962, 101, 101.05),
            quote(963, 101.95, 102),
            quote(970, 99.5, 99.55),
            quote(971, 99, 99.05),
        ],
    )
    assert r.status is RunStatus.COMPLETED, r.failure
    sell = next(x for x in r.trades if x["side"] == "SELL")
    assert (sell["decision_timestamp"], sell["fill_timestamp"], sell["fill_price"]) == (
        at(970),
        at(971),
        D(99),
    )
    assert "STOP" in sell["rationale"]


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_range_geometry_replaces_percentage_brackets(kind):
    qs = [
        quote(962, 101, 101.05),
        quote(963, 101.95, 102),
        quote(970, 99.8, 99.85),
        quote(980, 106.5, 106.55),
        quote(990, 107, 107.05),
        quote(991, 106.9, 106.95),
    ]
    r, _ = execute(kind, quotes=qs)
    assert r.status is RunStatus.COMPLETED, r.failure
    sell = next(x for x in r.trades if x["side"] == "SELL")
    assert sell["decision_timestamp"] == at(990)
    assert sell["fill_price"] == D("106.9")
    assert "TARGET" in sell["rationale"]


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_timer_decision_exists_without_a_quote_at_signal_time(kind):
    qs = [
        quote(963, 101.95, 102),
        quote(1200, 103, 103.05),
        quote(1260, 103, 103.05),
        quote(1261, 103, 103.05),
    ]
    r, _ = execute(kind, quotes=qs)
    assert r.status is RunStatus.COMPLETED, r.failure
    assert r.trades[0]["decision_timestamp"] == at(962)
    assert r.trades[0]["fill_timestamp"] == at(963)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_late_required_minute_cannot_be_used_at_later_arrival(kind):
    rows = observations()
    rows[0] = replace(rows[0], available_at=at(63))
    r, _ = execute(kind, rows=rows)
    assert r.status is RunStatus.FAILED
    assert not r.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_late_revision_changes_identity_without_rewriting_entry(kind):
    rows = observations()
    poisoned = replace(
        rows[0],
        revision=1,
        available_at=at(1000),
        market_data=replace(rows[0].market_data, high=999),
    )
    a, _ = execute(kind, rows=rows)
    b, _ = execute(kind, rows=rows + [poisoned])
    assert a.status is b.status is RunStatus.COMPLETED
    assert a.run_id != b.run_id

    def prefix(r):
        return [
            (x["decision_timestamp"], x["fill_timestamp"], x["quantity"], x["fill_price"])
            for x in r.trades
            if x["side"] == "BUY"
        ]

    assert prefix(a) == prefix(b)
    assert (
        a.contamination_report["intraday"]["orb15"]["screen"]["consumed_prefix_sha256"]
        == b.contamination_report["intraday"]["orb15"]["screen"]["consumed_prefix_sha256"]
    )


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_no_breakout_is_a_flat_no_trade_result(kind):
    r, _ = execute(kind, rows=observations(breakout=False))
    assert r.status is RunStatus.COMPLETED, r.failure
    assert not r.trades and not r.final_positions
    assert r.contamination_report["intraday"]["orb15"]["screen"]["status"] == "NO_SIGNAL"


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_caller_cannot_substitute_an_unrelated_buy_for_orb_signal(kind):
    r, _ = execute(kind, strategy_override=BuyOnce())
    assert r.status is RunStatus.FAILED
    assert not r.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_entry_below_range_stop_is_refused(kind):
    r, _ = execute(kind, quotes=[quote(962, 101, 101.05), quote(963, 99, 99.05)])
    assert r.status is RunStatus.FAILED
    assert not r.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_partials_recompute_weighted_entry_target_and_cumulative_budget(kind):
    qs = [
        quote(962, 101, 101.05),
        quote(963, 101.95, 102, quantity=2),
        quote(964, 102.95, 103, quantity=3),
        quote(970, 99.5, 99.55),
        quote(971, 98.5, 98.55),
    ]
    r, _ = execute(kind, quotes=qs)
    assert r.status is RunStatus.COMPLETED, r.failure
    buys = [x for x in r.trades if x["side"] == "BUY"]
    assert [x["quantity"] for x in buys] == [2, 3]
    orb = r.contamination_report["intraday"]["orb15"]
    assert orb["bracket"]["average_entry"] == D("102.6")
    assert orb["bracket"]["target"] == D("108.8")
    assert all(x["modelled_loss_INR"] <= D(100) for x in orb["entry_checks"])
    assert not r.final_positions


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_entry_ceiling_does_not_grow_after_a_cheaper_book(kind):
    qs = [
        quote(962, 101, 101.05),
        quote(963, 101.95, 102),
        quote(970, 100, 100.05),
        quote(1260, 103, 103.05),
        quote(1261, 103, 103.05),
    ]
    r, _ = execute(kind, quotes=qs)
    assert r.status is RunStatus.COMPLETED, r.failure
    buys = [x for x in r.trades if x["side"] == "BUY"]
    assert len(buys) == 1
    assert (
        buys[0]["quantity"] == r.contamination_report["intraday"]["orb15"]["accepted_total_ceiling"]
    )
    assert any(
        x["reason"] == "ORB_ENTRY_LIMIT_REACHED"
        for x in r.contamination_report["intraday"]["entry_cancellations"]
    )


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_visible_revision_changes_frozen_range_instead_of_using_final_vintage(kind):
    rows = observations()
    revised = replace(
        rows[0], revision=1, available_at=at(61), market_data=replace(rows[0].market_data, high=999)
    )
    r, _ = execute(kind, rows=rows + [revised])
    assert r.status is RunStatus.COMPLETED, r.failure
    assert not r.trades
    assert r.contamination_report["intraday"]["orb15"]["screen"]["status"] == "NO_SIGNAL"


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize("change", ["missing", "wrong_source", "unknown", "adjusted"])
def test_unqualified_required_source_never_produces_a_trade(kind, change):
    from research.contamination.point_in_time import AvailabilityBasis

    rows = observations()
    if change == "missing":
        rows = rows[1:]
    elif change == "wrong_source":
        rows[0] = replace(rows[0], market_data=replace(rows[0].market_data, source="other"))
    elif change == "unknown":
        rows[0] = replace(rows[0], available_at=None, basis=AvailabilityBasis.UNKNOWN)
    else:
        rows[0] = replace(rows[0], market_data=replace(rows[0].market_data, adjusted=True))
    r, _ = execute(kind, rows=rows)
    assert r.status is RunStatus.FAILED
    assert not r.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize(
    "over",
    [
        dict(capital=D(9000)),
        dict(cost_schedule_version="other"),
        dict(target_multiple=D(3)),
        dict(tick_size=D(".1")),
    ],
)
def test_mismatched_plan_does_not_activate(kind, over):
    r, _ = execute(kind, plan_over=over)
    assert r.status is RunStatus.FAILED
    assert not r.trades


def test_pipeline_risk_policy_can_reject_orb_allocation_without_an_override():
    r, p = execute("pipeline", pc_over={"risk": risk_config(max_position_fraction=D(".4"))})
    assert not r.trades
    assert p.summary["risk_vetoes"] == 1
    assert any("per-position limit" in x for d in p.risk_decisions for x in d["reasons"])


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_actual_stop_gap_can_exceed_the_declared_scenario_budget(kind):
    r, _ = execute(
        kind,
        quotes=[
            quote(962, 101, 101.05),
            quote(963, 101.95, 102),
            quote(970, 99.5, 99.55),
            quote(971, 90, 90.05),
        ],
    )
    assert r.status is RunStatus.COMPLETED, r.failure
    net = sum(
        (
            x["quantity"] * x["fill_price"] * (1 if x["side"] == "SELL" else -1)
            - x["cost_estimate"].total_cost
            for x in r.trades
        ),
        D(0),
    )
    assert net < -D(100)
    assert r.contamination_report["intraday"]["orb15"]["entry_checks"][0]["modelled_loss_INR"] <= D(
        100
    )


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_candidate_from_another_ledger_prefix_is_refused(kind):
    from research.orb15 import Orb15Spec, Orb15Strategy

    rows = [
        replace(x, market_data=replace(x.market_data, instrument_id=INST)) for x in observations()
    ]
    rows[0] = replace(rows[0], market_data=replace(rows[0].market_data, high=100.4))
    other = Orb15Strategy(
        AvailabilityLedger(rows), Orb15Spec(INST, "synthetic", at(960), plan()), session_open=OPEN
    )
    r, _ = execute(kind, strategy_override=other)
    assert r.status is RunStatus.FAILED
    assert not r.trades


@pytest.mark.parametrize("kind", ["research", "pipeline"])
@pytest.mark.parametrize("bad", ["type", "plan", "time"])
def test_malformed_orb_policy_is_a_recorded_configuration_failure(kind, bad):
    from research.orb15 import Orb15Spec

    spec = Orb15Spec(INST, "synthetic", at(960), plan())
    if bad == "type":
        spec = "invalid"
    elif bad == "plan":
        spec = replace(spec, plan="invalid")
    else:
        spec = replace(spec, last_signal_close=at(960).replace(tzinfo=None))
    p = policy(entry_cutoff=at(1200), square_off=at(1260), flat_deadline=at(1320), orb15=spec)
    r, _ = execute(kind, cfg_over={"intraday": p})
    assert r.status is RunStatus.FAILED
    assert r.failure.category.value == "INVALID_CONFIGURATION"
    assert not r.trades
