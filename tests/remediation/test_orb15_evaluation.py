"""Paired research checks with manufactured input; never performance evidence."""

import json
import subprocess
import sys
from dataclasses import asdict, replace
from datetime import timedelta
from decimal import Decimal as D

import pytest

from research.contamination.point_in_time import AvailabilityLedger
from research.harness.config import config_payload
from research.harness.jsonio import jsonable
from research.harness.runner import ResearchHarness
from research.orb15 import Orb15Spec
from shared.costs import TradeType
from tests.remediation.test_intraday_execution import INST, OPEN, at, policy, quote
from tests.remediation.test_intraday_research_screen import observations, plan
from tests.unit._pipeline_helpers import (
    JournaledHarness,
    broker_config,
    config,
    pipeline,
    risk_config,
    universe,
)


def inputs(kind="research", *, breakout=True, quotes=None, rows=None, pc_over=None):
    rows = observations(breakout=breakout) if rows is None else rows
    rows = [replace(x, market_data=replace(x.market_data, instrument_id=INST)) for x in rows]
    ledger = AvailabilityLedger(rows)
    spec = Orb15Spec(INST, "synthetic", at(960), plan())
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
    cfg = replace(cfg, split=replace(cfg.split, test_start=OPEN, test_end=at(1320)))
    qs = (
        quotes
        if quotes is not None
        else [
            quote(962, 100, 100.05),
            quote(963, 100.95, 101),
            quote(1200, 102, 102.05),
            quote(1260, 102, 102.05),
            quote(1261, 102, 102.05),
        ]
    )
    h = (ResearchHarness if kind == "research" else JournaledHarness)(
        availability=ledger, execution_quotes=qs
    )
    kwargs = (
        {}
        if kind == "research"
        else {
            "pipeline": pipeline(
                broker=broker_config(initial_cash=D(10000), trade_type=TradeType.INTRADAY),
                **({"risk": risk_config(max_position_fraction=D(".5"))} | (pc_over or {})),
            )
        }
    )
    return (
        h,
        cfg,
        [x.market_data for x in rows],
        [universe((INST,), effective=OPEN - timedelta(days=1))],
        kwargs,
    )


def evaluate(kind="research", **over):
    from research.orb15_evaluation import run_orb15_comparison

    h, cfg, bars, unis, kwargs = inputs(kind, **over)
    return run_orb15_comparison(h, cfg, bars, unis, **kwargs)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_all_three_arms_use_existing_harness_and_net_flat_metrics(kind):
    result = evaluate(kind)
    report = result.report
    assert set(result.runs) == {"orb15", "cash", "first_close"}
    assert report["paired_status"] == "COMPLETE"
    assert report["evidence_class"] == "SYNTHETIC_ENGINEERING"
    assert report["data_qualification"] == "NOT_ESTABLISHED"
    assert not report["execution_authorized"] and not report["profitability_established"]
    for arm in report["arms"].values():
        assert arm["status"] == "COMPLETED" and arm["session_flat_confirmed"]
        assert arm["net_session"]["fees"] >= 0
    assert report["arms"]["cash"]["net_session"]["net_pnl"] == 0
    assert (
        report["comparisons"]["cash"]["net_pnl_difference"]
        == report["arms"]["orb15"]["net_session"]["net_pnl"]
    )


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_fixed_entry_baseline_does_not_require_an_orb_breakout(kind):
    r = evaluate(kind, breakout=False)
    assert r.report["paired_status"] == "COMPLETE"
    assert not r.runs["orb15"].trades
    assert r.runs["first_close"].trades
    assert r.runs["first_close"].trades[0]["decision_timestamp"] == at(962)
    assert r.runs["first_close"].trades[0]["fill_timestamp"] == at(963)


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_missing_squareoff_book_retains_failed_arms_and_suppresses_comparisons(kind):
    r = evaluate(
        kind, quotes=[quote(962, 100, 100.05), quote(963, 100.95, 101), quote(1260, 102, 102.05)]
    )
    assert r.report["paired_status"] == "INCOMPLETE"
    assert r.report["comparisons"] is None
    assert r.report["arms"]["orb15"]["status"] == "FAILED"
    assert r.report["arms"]["orb15"]["net_session"] is None
    assert r.report["arms"]["orb15"]["failure"]
    assert r.report["input_checks"]["status"] == "FAILED"


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_late_source_is_not_scored_as_zero_return(kind):
    rows = observations()
    rows[0] = replace(rows[0], available_at=at(63))
    r = evaluate(kind, rows=rows)
    assert r.report["paired_status"] == "INCOMPLETE"
    assert r.report["comparisons"] is None
    assert all(a["net_session"] is None for a in r.report["arms"].values())


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_rerun_report_and_pair_identity_are_deterministic(kind):
    a = evaluate(kind)
    b = evaluate(kind)
    assert a.report == b.report
    assert len({r.run_id for r in a.runs.values()}) == 3


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_future_revision_cannot_rewrite_entry_prefix_in_any_trading_arm(kind):
    rows = observations()
    poisoned = replace(
        rows[0],
        revision=1,
        available_at=at(1000),
        market_data=replace(rows[0].market_data, high=999),
    )
    a = evaluate(kind, rows=rows)
    b = evaluate(kind, rows=rows + [poisoned])
    assert a.report["pairing_id"] != b.report["pairing_id"]

    def prefix(r):
        return [
            (t["decision_timestamp"], t["fill_timestamp"], t["fill_price"], t["quantity"])
            for t in r.trades
            if t["side"] == "BUY"
        ]

    for arm in ("orb15", "first_close"):
        assert prefix(a.runs[arm]) == prefix(b.runs[arm])


def test_general_comparator_still_refuses_different_entry_policies():
    from research.harness.comparison import ComparisonError, compare_runs

    r = evaluate()
    with pytest.raises(ComparisonError):
        compare_runs(r.runs["orb15"], r.runs["first_close"])


def test_pipeline_risk_veto_is_reported_without_changing_policy():
    r = evaluate("pipeline", pc_over={"risk": risk_config(max_position_fraction=D(".4"))})
    assert all(not x.trades for x in r.runs.values())
    assert r.report["arms"]["orb15"]["risk_vetoes"] == 1
    assert r.report["arms"]["first_close"]["risk_vetoes"] == 1


def canonical_input():
    h, cfg, _, unis, _ = inputs()
    return jsonable(
        {
            "schema": "orb15-comparison-input-v1",
            "run_config": config_payload(cfg),
            "observations": [asdict(o) for o in h._availability.observations],
            "quotes": [q.to_dict() for q in h._execution_quotes],
            "universe_schedule": [
                {"instrument_ids": list(u.instrument_ids), "effective_from": u.effective_from}
                for u in unis
            ],
        }
    )


def cli(tmp_path, payload=None, out_name="result"):
    source, out = tmp_path / "input.json", tmp_path / out_name
    source.write_text(json.dumps(canonical_input() if payload is None else payload))
    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "tools.research_orb15_comparison",
            "--input",
            str(source),
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return process, out


def test_canonical_cli_writes_three_existing_run_artifacts_and_private_report(tmp_path):
    from research.experiments.store import read_run_summary

    process, out = cli(tmp_path)
    assert process.returncode == 0, process.stderr
    report = json.loads((out / "comparison.json").read_text())
    assert report["paired_status"] == "COMPLETE"
    assert report["mode"] == "RESEARCH_ACCOUNTING_ONLY"
    assert report["data_qualification"] == "NOT_ESTABLISHED"
    assert not report["execution_authorized"] and not report["profitability_established"]
    assert (out.stat().st_mode & 0o777) == 0o700
    for arm in report["arms"].values():
        assert read_run_summary(out, arm["run_id"])["run_id"] == arm["run_id"]


def test_cli_refuses_to_overwrite_existing_result(tmp_path):
    process, out = cli(tmp_path)
    assert process.returncode == 0, process.stderr
    original = (out / "comparison.json").read_bytes()
    repeated, _ = cli(tmp_path)
    assert repeated.returncode != 0
    assert (out / "comparison.json").read_bytes() == original


@pytest.mark.parametrize("change", ["empty", "authorization", "boolean_bar", "boolean_depth"])
def test_cli_invalid_input_keeps_failure_report_and_never_grants_qualification(tmp_path, change):
    payload = canonical_input()
    if change == "empty":
        payload["observations"] = []
    elif change == "authorization":
        payload["execution_authorized"] = True
    elif change == "boolean_bar":
        payload["observations"][0]["market_data"].update(low=True, open=True)
    else:
        payload["quotes"][0]["depth"][0]["bid_price"] = True
    process, out = cli(tmp_path, payload)
    assert process.returncode == 2, process.stderr
    report = json.loads((out / "comparison.json").read_text())
    assert report["paired_status"] == "FAILED"
    assert not report["execution_authorized"] and not report["profitability_established"]


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_gap_losses_are_kept_in_comparison_without_clamping_to_scenario_budget(kind):
    r = evaluate(
        kind,
        quotes=[
            quote(962, 100, 100.05),
            quote(963, 100.95, 101),
            quote(1000, 80, 80.05),
            quote(1001, 79, 79.05),
            quote(1261, 80, 80.05),
        ],
    )
    arm = r.report["arms"]["orb15"]
    assert r.report["paired_status"] == "COMPLETE"
    assert arm["net_session"]["net_pnl"] < -plan().modelled_loss_budget
    assert r.report["comparisons"]["cash"]["net_pnl_difference"] < 0


def test_missing_book_time_is_unqualified_and_never_gets_a_comparison():
    r = evaluate(quotes=[replace(quote(963, 101, 101.05), book_time=None)])
    assert r.report["paired_status"] == "INCOMPLETE"
    assert r.report["comparisons"] is None
    assert r.report["input_checks"]["status"] == "FAILED"


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_books_before_a_later_signal_cannot_pass_entry_coverage(kind):
    from research.orb15_evaluation import run_orb15_comparison

    rows = observations(breakout=False, count=17)
    rows[-1] = replace(rows[-1], market_data=replace(rows[-1].market_data, high=101, close=101))
    h, cfg, bars, unis, kwargs = inputs(
        kind,
        rows=rows,
        quotes=[
            quote(962, 100, 100.05),
            quote(963, 100.95, 101),
            quote(1261, 102, 102.05),
        ],
    )
    cfg = replace(
        cfg,
        intraday=replace(
            cfg.intraday, orb15=replace(cfg.intraday.orb15, last_signal_close=at(1020))
        ),
    )
    result = run_orb15_comparison(h, cfg, bars, unis, **kwargs)
    assert result.report["input_checks"]["coverage"]["signal_decision_at"] == at(1022)
    assert result.report["input_checks"]["status"] == "FAILED"
    assert result.report["paired_status"] == "INCOMPLETE"
    assert result.report["comparisons"] is None


@pytest.mark.parametrize("kind", ["research", "pipeline"])
def test_declared_source_time_and_replayed_quotes_do_not_qualify_actual_data(kind):
    from markets.lane import DataProvenance
    from research.contamination.point_in_time import AvailabilityBasis

    rows = [replace(o, basis=AvailabilityBasis.SOURCE_PUBLISHED) for o in observations()]
    quotes = [
        replace(quote(t, 102, 102.05), provenance=DataProvenance.REPLAY) for t in (962, 963, 1261)
    ]
    r = evaluate(kind, rows=rows, quotes=quotes)
    assert r.report["paired_status"] == "COMPLETE"
    assert r.report["evidence_class"] == "UNQUALIFIED_INPUT_EXPLORATORY"
    assert r.report["data_qualification"] == "NOT_ESTABLISHED"
    assert not r.report["operating_qualification"]
    assert r.report["input_checks"]["use_rights"] == "NOT_VERIFIED"


def test_comparison_keeps_real_pipeline_missing_journal_refusal():
    from research.orb15_evaluation import run_orb15_comparison
    from simulation.runner import PipelineHarness

    fixture, cfg, bars, unis, kwargs = inputs("pipeline")
    h = PipelineHarness(
        availability=fixture._availability, execution_quotes=fixture._execution_quotes
    )
    r = run_orb15_comparison(h, cfg, bars, unis, **kwargs)
    assert r.report["paired_status"] == "INCOMPLETE"
    assert r.report["comparisons"] is None
    assert all(x.status.value == "FAILED" for x in r.runs.values())
    assert all(not x.trades for x in r.runs.values())


def test_shared_input_mutation_suppresses_comparison_instead_of_pairing_different_data():
    from research.orb15_evaluation import run_orb15_comparison

    h, cfg, bars, unis, kwargs = inputs()
    original = h.run

    def mutating(*args, **kwargs):
        result = original(*args, **kwargs)
        h._execution_quotes = [*h._execution_quotes, quote(1300, 105, 105.05)]
        return result

    h.run = mutating
    r = run_orb15_comparison(h, cfg, bars, unis, **kwargs)
    assert not r.report["inputs_unchanged"]
    assert r.report["paired_status"] == "INCOMPLETE"
    assert r.report["comparisons"] is None
