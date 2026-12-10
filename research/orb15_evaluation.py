"""Paired offline ORB research; structural checks never grant source or trading rights."""

from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from domain.models.enums import Action
from markets.lane import DataProvenance
from research.contamination.point_in_time import AvailabilityBasis
from research.experiments.store import _files_for, content_digest
from research.harness.config import config_payload, validate_config, window_bounds
from research.harness.failures import ResearchRunFailure, RunStatus
from research.harness.intraday import IntradayReplay
from research.harness.jsonio import jsonable
from research.harness.result import ResearchRunResult
from research.harness.runner import ResearchHarness, UniverseTimeline
from research.orb15 import CashBaseline, FirstPostRangeSpec, Orb15Spec, Orb15Strategy
from shared.versioning.content_hash import hash_json_stable

SCHEMA = "orb15-paired-session-comparison-v1"


@dataclass(frozen=True)
class Orb15Comparison:
    report: dict
    runs: dict[str, ResearchRunResult]
    pipeline_runs: dict


def inspect_intraday_inputs(harness, config, universes):
    """Exercise the same validators without orders; declarations remain unqualified."""
    result = {
        "status": "FAILED",
        "data_qualification": "NOT_ESTABLISHED",
        "use_rights": "NOT_VERIFIED",
        "independent_clock_review": "NOT_VERIFIED",
        "operating_qualification": False,
        "problem": None,
        "coverage": {},
    }
    try:
        errors = validate_config(config, set(harness._registry._schedules))
        if errors:
            raise ValueError("; ".join(errors))
        replay = IntradayReplay(
            harness._availability,
            harness._execution_quotes,
            config.intraday,
            {},
            harness._cost_model,
        )
        timeline = UniverseTimeline(universes)
        replay.require_instruments(timeline.all_instrument_ids())
        cycles = replay.decision_timestamps(*window_bounds(config))
        first = config.intraday.session_open + timedelta(
            minutes=16, seconds=config.intraday.orb15.plan.delivery_lag_seconds
        )
        eligible, entry, squareoff = [], [], []
        for t in cycles:
            replay.observe(t)
            inst = config.intraday.orb15.instrument_id
            if replay.quote(inst, t) is not None and replay.capacity(inst, Action.BUY, t) > 0:
                eligible.append(t)
                if first < t < config.intraday.entry_cutoff:
                    entry.append(t)
            if (
                replay.quote(inst, t) is not None
                and replay.capacity(inst, Action.SELL, t) > 0
                and config.intraday.square_off < t <= config.intraday.flat_deadline
            ):
                squareoff.append(t)
        signal = replay.report["orb15"]["screen"].get("signal")
        if signal is not None:
            entry = [t for t in entry if t > signal["decision_at"]]
        result["coverage"] = {
            "eligible_new_books": len(eligible),
            "post_first_decision_entry_books": len(entry),
            "signal_decision_at": signal["decision_at"] if signal else None,
            "post_squareoff_exit_books": len(squareoff),
        }
        if not entry or not squareoff:
            raise ValueError("missing post-decision entry or subsequent square-off book coverage")
        result["status"] = "INPUT_CHECKS_PASSED"
    except (ResearchRunFailure, ValueError, TypeError, AttributeError) as error:
        result["problem"] = {"type": type(error).__name__, "message": str(error)}
    return result


def _net_session(run):
    if (
        run.status is not RunStatus.COMPLETED
        or run.final_positions
        or run.metrics is None
        or not run.contamination_report.get("intraday", {}).get("session_flat_confirmed")
    ):
        return None
    cash = run.metrics["ending_cash"]
    initial = Decimal(run.initial_capital)
    return {
        "basis": "COMPLETED_FLAT_SESSION__NET_OF_BOOKED_FEES",
        "initial_capital": initial,
        "ending_cash": cash,
        "net_pnl": cash - initial,
        "fees": run.metrics["total_transaction_costs"],
        "transactions": len(run.trades),
        "turnover": run.metrics["turnover"],
    }


def run_orb15_comparison(
    harness,
    config,
    market_data,
    universe_schedule,
    *,
    pipeline=None,
    journal_factory=None,
    created_at=None,
):
    """Fresh arms, shared inputs/risk/journal policy; no mutation of the strict comparator."""
    if not isinstance(harness, ResearchHarness):
        raise TypeError("comparison requires the existing research or pipeline harness")
    if config.intraday is None or type(config.intraday.orb15) is not Orb15Spec:
        raise ValueError("comparison requires an explicit base Orb15Spec")
    bars, universes = list(market_data), list(universe_schedule)
    ledger, quotes = harness._availability, harness._execution_quotes
    spec, session_open = config.intraday.orb15, config.intraday.session_open
    benchmark = FirstPostRangeSpec(
        spec.instrument_id, spec.source, spec.last_signal_close, spec.plan
    )
    benchmark_config = replace(config, intraday=replace(config.intraday, orb15=benchmark))
    arm_inputs = {
        "orb15": (
            config,
            Orb15Strategy(ledger, spec, session_open=session_open, costs=harness._cost_model),
        ),
        "cash": (config, CashBaseline()),
        "first_close": (
            benchmark_config,
            Orb15Strategy(ledger, benchmark, session_open=session_open, costs=harness._cost_model),
        ),
    }

    def shared():
        return {
            "config": config_payload(config),
            "data_snapshot_version": harness._data_snapshot_version(bars),
            "universe_schedule": UniverseTimeline(universes).schedule(),
            "pipeline": pipeline.payload() if pipeline is not None else None,
        }

    context = shared()
    identity = hash_json_stable(
        jsonable({"schema": SCHEMA, "shared": context, "benchmark": benchmark.payload()})
    )
    checks = inspect_intraday_inputs(harness, config, universes)
    synthetic = (
        ledger is not None
        and all(o.basis is AvailabilityBasis.SYNTHETIC_DECLARED for o in ledger.observations)
        and all(q.provenance is DataProvenance.SYNTHETIC for q in (quotes or ()))
    )
    evidence = "SYNTHETIC_ENGINEERING" if synthetic else "UNQUALIFIED_INPUT_EXPLORATORY"
    baseline_ids = tuple(x[1].strategy_version_id for k, x in arm_inputs.items() if k != "orb15")
    runs, pipelines, arms, unchanged = {}, {}, {}, True
    for name, (arm_config, strategy) in arm_inputs.items():
        kwargs = {"baseline_strategy_version_ids": baseline_ids, "created_at": created_at}
        if pipeline is not None:
            kwargs.update(
                pipeline=pipeline, journal_factory=journal_factory, evidence_class=evidence
            )
        original = harness.run(arm_config, strategy, bars, universes, **kwargs)
        run = original if isinstance(original, ResearchRunResult) else original.run
        runs[name] = run
        if not isinstance(original, ResearchRunResult):
            pipelines[name] = original
        unchanged &= (
            shared() == context and run.data_snapshot_version == context["data_snapshot_version"]
        )
        arms[name] = {
            "run_id": run.run_id,
            "strategy_version_id": run.strategy_version_id,
            "status": run.status.value,
            "failure": run.failure.to_dict() if run.failure else None,
            "session_flat_confirmed": run.contamination_report.get("intraday", {}).get(
                "session_flat_confirmed", False
            ),
            "final_positions": run.final_positions,
            "net_session": _net_session(run),
            "risk_vetoes": original.summary["risk_vetoes"] if name in pipelines else None,
            "artifact_digest": content_digest(_files_for(run)),
            "entry_rule": "NO_TRADES"
            if name == "cash"
            else ("BREAKOUT" if name == "orb15" else "FIRST_POST_RANGE_CLOSE"),
        }
    complete = (
        unchanged
        and checks["status"] == "INPUT_CHECKS_PASSED"
        and all(a["net_session"] is not None for a in arms.values())
    )
    comparisons = None
    if complete:
        a = arms["orb15"]["net_session"]
        comparisons = {
            name: {
                "net_pnl_difference": a["net_pnl"] - arms[name]["net_session"]["net_pnl"],
                "fee_difference": a["fees"] - arms[name]["net_session"]["fees"],
            }
            for name in ("cash", "first_close")
        }
    report = {
        "schema": SCHEMA,
        "pairing_id": "pair_" + identity[:32],
        "paired_status": "COMPLETE" if complete else "INCOMPLETE",
        "evidence_class": evidence,
        "data_qualification": "NOT_ESTABLISHED",
        "execution_authorized": False,
        "profitability_established": False,
        "statistical_significance": "NOT_ASSESSED",
        "operating_qualification": False,
        "shared_inputs": context,
        "inputs_unchanged": unchanged,
        "input_checks": checks,
        "arms": arms,
        "comparisons": comparisons,
        "policy_difference": (
            "Only declared entry selector differs; range-low brackets and caps shared"
        ),
        "limitations": [
            "One declared session; not independent strategy evidence",
            "Source labels and structural checks do not establish rights or clock trust",
            "Scenario loss budget cannot guarantee losses through gaps",
            "Failed/incomplete arms are retained and never scored as zero returns",
        ],
    }
    report["report_hash"] = hash_json_stable(jsonable(report))
    return Orb15Comparison(report, runs, pipelines)
