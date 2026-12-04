"""Research feasibility regressions, not economic validation."""

import json
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D

import pytest

from domain.models.market_data import MarketData
from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    VersionedObservation,
)
from research.harness.config import ResearchConfig, validate_config
from research.intraday_screen import ScreenPlan, screen_session
from shared.costs.calculator import CostModel
from shared.costs.models import TradeType
from tools.research_intraday_candidate import synthetic_input

OPEN = datetime(2026, 12, 4, 3, 45, tzinfo=UTC)
SCHEDULE = "india-equity-v2-2026-03-verified"


def plan(**changes):
    return replace(
        ScreenPlan(
            D("10000"),
            D("0.5"),
            D("200"),
            D("100"),
            D("2"),
            D("10"),
            (D("0"), D("5"), D("10"), D("25")),
            D("0.05"),
            2,
            SCHEDULE,
        ),
        **changes,
    )


def observations(*, breakout=True, count=16):
    rows = []
    for index in range(count):
        start = OPEN + timedelta(minutes=index)
        close = 101.0 if index == 15 and breakout else 100.0
        bar = MarketData(
            "SYNTHETIC_ONLY",
            start,
            100.0,
            max(100.5, close),
            99.5,
            close,
            10000,
            "synthetic",
            start + timedelta(minutes=1),
            "synthetic-orb15-v1",
        )
        rows.append(
            VersionedObservation(
                bar,
                available_at=start + timedelta(minutes=1),
                basis=AvailabilityBasis.SYNTHETIC_DECLARED,
            )
        )
    return rows


def run(rows=None, **overrides):
    inputs = dict(
        instrument_id="SYNTHETIC_ONLY",
        source="synthetic",
        session_open=OPEN,
        last_signal_close=OPEN + timedelta(minutes=16),
        as_of=OPEN + timedelta(hours=2),
        plan=plan(),
        costs=CostModel(),
    )
    inputs.update(overrides)
    return screen_session(AvailabilityLedger(observations() if rows is None else rows), **inputs)


def test_first_completed_breakout_and_shared_costs_are_reference_scenarios():
    result = run()
    assert result["status"] == "CANDIDATE"
    assert result["signal"]["decision_at"] == OPEN + timedelta(minutes=16, seconds=2)
    assert result["signal"]["stop_reference"] == D("99.5")
    assert result["signal"]["target_reference"] == D("104")
    assert result["signal"]["hypothetical_quantity"] == 49
    for field in ("execution_authorized", "profitability_established", "backtest_performed"):
        assert result[field] is False
    scenarios = result["signal"]["stop_scenarios"]
    assert -scenarios[2]["hypothetical_net_change_INR"] <= D("100")
    assert scenarios[0]["hypothetical_net_change_INR"] > scenarios[3]["hypothetical_net_change_INR"]
    assert scenarios[0]["buy_cost"]["trade_type"] is TradeType.INTRADAY
    assert scenarios[0]["buy_cost"]["stt"] == 0
    assert scenarios[0]["sell_cost"]["stt"] > 0
    assert scenarios[0]["fees"] == (
        scenarios[0]["buy_cost"]["total_cost"] + scenarios[0]["sell_cost"]["total_cost"]
    )
    # A more severe scenario exceeds the proposed budget; a stop is not a loss guarantee.
    assert -scenarios[3]["hypothetical_net_change_INR"] > D("100")


def test_future_poison_cannot_change_signal_or_consumed_prefix():
    original = run()
    rows = observations()
    late = replace(
        rows[0],
        revision=1,
        available_at=OPEN + timedelta(hours=1),
        market_data=replace(rows[0].market_data, high=1000.0),
    )
    assert run(rows + [late]) == original


def test_revision_visible_before_own_deadline_changes_signal():
    rows = observations()
    revised = replace(
        rows[0],
        revision=1,
        available_at=rows[0].available_at + timedelta(seconds=1),
        market_data=replace(rows[0].market_data, high=102.0),
    )
    assert run(rows + [revised])["status"] == "NO_SIGNAL"


def test_revision_after_own_deadline_cannot_rewrite_frozen_opening_range():
    rows = observations()
    revised = replace(
        rows[0],
        revision=1,
        available_at=OPEN + timedelta(minutes=10),
        market_data=replace(rows[0].market_data, high=102.0),
    )
    assert run(rows + [revised]) == run(rows)


@pytest.mark.parametrize("index", [0, 7, 14, 15])
def test_missing_required_minute_blocks(index):
    rows = observations()
    del rows[index]
    assert run(rows)["status"] == "BLOCKED"


@pytest.mark.parametrize(
    "mutation",
    ["late", "unknown", "premature", "adjusted", "zero_volume", "wrong_source", "off_tick"],
)
def test_unusable_bar_blocks_without_promoting_ingestion_time(mutation):
    rows = observations()
    row = rows[0]
    if mutation == "late":
        row = replace(row, available_at=row.available_at + timedelta(seconds=3))
    elif mutation == "unknown":
        row = replace(row, available_at=None, basis=AvailabilityBasis.UNKNOWN)
    elif mutation == "premature":
        row = replace(row, available_at=row.market_data.timestamp)
    else:
        changes = {
            "adjusted": {"adjusted": True},
            "zero_volume": {"volume": 0},
            "wrong_source": {"source": "other"},
            "off_tick": {"low": 99.51},
        }
        row = replace(row, market_data=replace(row.market_data, **changes[mutation]))
    rows[0] = row
    assert run(rows)["status"] == "BLOCKED"


def test_incomplete_close_cannot_signal():
    assert run(as_of=OPEN + timedelta(minutes=16, seconds=1))["status"] == "AWAITING_DATA"


def test_touch_of_range_high_is_not_a_breakout():
    rows = observations()
    rows[-1] = replace(rows[-1], market_data=replace(rows[-1].market_data, close=100.5))
    assert run(rows)["status"] == "NO_SIGNAL"


def test_cost_and_slippage_can_make_one_share_unaffordable():
    assert run(plan=plan(modelled_loss_budget=D("0.01")))["status"] == "UNAFFORDABLE"


def test_largest_quantity_respects_fee_inclusive_cash_and_loss_limits():
    result = run(plan=plan(position_fraction=D("1"), cash_reserve=D("9950")))
    assert result["status"] == "UNAFFORDABLE"
    result = run(plan=plan(position_fraction=D("1"), modelled_loss_budget=D("10")))
    signal = result["signal"]
    assert signal["hypothetical_quantity"] > 0
    assert -signal["stop_scenarios"][2]["hypothetical_net_change_INR"] <= D("10")


def test_empty_or_future_ingestion_provenance_never_establishes_availability():
    rows = observations()
    rows[0] = replace(
        rows[0],
        available_at=None,
        basis=AvailabilityBasis.UNKNOWN,
        market_data=replace(rows[0].market_data, ingestion_time=OPEN),
    )
    assert run(rows)["status"] == "BLOCKED"


def test_new_session_cannot_borrow_previous_days_opening_range():
    assert (
        run(
            session_open=OPEN + timedelta(days=1),
            last_signal_close=OPEN + timedelta(days=1, minutes=16),
            as_of=OPEN + timedelta(days=1, hours=2),
        )["status"]
        == "BLOCKED"
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"capital": D("NaN")},
        {"capital": 10000},
        {"position_fraction": D("1.01")},
        {"delivery_lag_seconds": True},
        {"delivery_lag_seconds": 60},
        {"cash_reserve": D("10000")},
        {"modelled_loss_budget": D("-1")},
        {"sizing_slippage_bps": D("10000")},
        {"scenario_slippage_bps": (D("0"),)},
        {"scenario_slippage_bps": (D("10"), D("Infinity"))},
        {"tick_size": D("0")},
    ],
)
def test_invalid_research_assumptions_fail(changes):
    with pytest.raises(ValueError):
        plan(**changes)


def test_execution_harness_still_refuses_unmodelled_intraday_square_off():
    # Do not accidentally turn the advisory screen into execution support.
    config = ResearchConfig(
        "hypothesis", "criteria", "10000", SCHEDULE, None, None, trade_type=TradeType.INTRADAY
    )
    assert any(
        "intraday square-off is not modeled" in e for e in validate_config(config, {SCHEDULE})
    )


def invoke(*args):
    return subprocess.run(
        [sys.executable, "-m", "tools.research_intraday_candidate", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_is_reproducible_and_never_overwrites(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert invoke("--synthetic-demo", "--out", str(a)).returncode == 0
    assert invoke("--synthetic-demo", "--out", str(b)).returncode == 0
    assert a.read_bytes() == b.read_bytes()
    original = a.read_bytes()
    assert invoke("--synthetic-demo", "--out", str(a)).returncode != 0
    assert a.read_bytes() == original
    assert json.loads(original)["evidence_class"] == "SYNTHETIC_ENGINEERING"


def test_explicit_json_never_promotes_declared_real_input_to_verified(tmp_path):
    data, out = tmp_path / "input.json", tmp_path / "out.json"
    payload = synthetic_input()
    for row in payload["observations"]:
        row["basis"] = "SOURCE_PUBLISHED"
    data.write_text(json.dumps(payload))
    assert invoke("--input", str(data), "--out", str(out)).returncode == 0
    result = json.loads(out.read_text())
    assert result["evidence_class"] == "UNVERIFIED_INPUT_FEASIBILITY"
    assert result["execution_authorized"] is False


@pytest.mark.parametrize("mutation", ["duplicate", "empty", "bad_money", "malformed"])
def test_cli_retains_failed_input_report(tmp_path, mutation):
    data, out = tmp_path / "input.json", tmp_path / "out.json"
    payload = synthetic_input()
    if mutation == "duplicate":
        payload["observations"].append(payload["observations"][0])
    elif mutation == "empty":
        payload["observations"] = []
    elif mutation == "bad_money":
        payload["plan"]["capital"] = 10000.0
    data.write_text("{" if mutation == "malformed" else json.dumps(payload))
    assert invoke("--input", str(data), "--out", str(out)).returncode == 2
    result = json.loads(out.read_text())
    assert result["status"] == "FAILED"
    assert result["backtest_performed"] is False
    assert result["provenance"]["input_sha256"]
