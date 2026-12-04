"""Offline synthetic capacity/STOP qualification; requires the development checkout.

No provider, existing account, credential path or executable recovery is accepted.
All numeric settings are explicit engineering test bounds, never operating defaults.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import resource
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path
from threading import Event, Thread
from time import monotonic

from governance.config.paper_account import (
    AccountBindingError,
    AccountLedgerPolicy,
    AccountLedgerStore,
)
from governance.config.paper_session import PaperSessionLease
from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
from markets.lane import MarketLane
from risk_execution.broker import paper_journal
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.adapters.paper_internal import InternalPaperBroker
from shared.versioning.runtime_artifact import source_fingerprint
from simulation import paper_feed_journal, paper_risk_journal, paper_settlement
from simulation.paper_account_recovery import inspect_account_session
from simulation.paper_dispatcher import DispatchBlocked, PaperDispatcher, dispatcher_policy
from simulation.paper_features import CapturedFeaturePolicy
from simulation.paper_startup import bind_paper_configuration
from simulation.paper_supervision import inspect_denial, launch_supervisor, supervisor_policy
from tests.remediation.test_paper_account_binding import signed
from tests.remediation.test_paper_dispatcher import TimeSource
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.remediation.test_paper_feed_recovery import frame, quality_policy
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13.helpers import obs
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._pipeline_helpers import risk_config, sizing_config


@dataclass(frozen=True)
class SoakPlan:
    scenario: str
    cycles: int
    idle_seconds: float
    stop_budget_seconds: float
    max_wall_seconds: float
    max_peak_rss_growth_bytes: int
    supervision_checks: int

    def __post_init__(self):
        if self.scenario not in {"normal", "monitor_capacity", "risk_capacity"}:
            raise ValueError("synthetic scenario required")
        for value, maximum in (
            (self.cycles, 512),
            (self.supervision_checks, 1000000),
            (self.max_peak_rss_growth_bytes, 2**40),
        ):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("explicit bounded integer soak settings required")
        for value in (self.idle_seconds, self.stop_budget_seconds, self.max_wall_seconds):
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 3600:
                raise ValueError("explicit finite positive test time bounds required")


class _RepeatingStrategy(Tier1EqualWeightBuyHold):
    def generate_candidate_trades(self, snapshots, universe, previous_universe):
        return super().generate_candidate_trades(snapshots, universe, None)


def _require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _rss():
    # ru_maxrss is a process high-water mark, not current memory or a leak measurement.
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value if sys.platform == "darwin" else value * 1024)


def _hashes(paths):
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


class _SyntheticSession:
    def __init__(self, root, plan, key_root):
        private, public = key_root / "TEST-ONLY-operator.key", key_root / "operator.pub"
        subprocess.run(
            [
                "openssl",
                "genpkey",
                "-algorithm",
                "RSA",
                "-pkeyopt",
                "rsa_keygen_bits:2048",
                "-out",
                str(private),
            ],
            check=True,
            capture_output=True,
            timeout=20,
        )
        subprocess.run(
            ["openssl", "pkey", "-in", str(private), "-pubout", "-out", str(public)],
            check=True,
            capture_output=True,
            timeout=20,
        )
        (root / "operator.pub").write_bytes(public.read_bytes())
        self.rig = rig = JournalRig(root / "controls", (private, public.read_bytes()))
        # Logical fixture time is separate from OS-monotonic measured latency.
        rig.scope["expires_at"] = at(1000).isoformat()
        account = AccountLedgerPolicy(
            root / "accounts",
            rig.ledger,
            rig.config.label,
            "test-operator",
            public.read_bytes(),
        )
        (root / "monitor").mkdir()
        self.policy = supervisor_policy(
            (root / "monitor").resolve(),
            progress_timeout=timedelta(seconds=3),
            response_timeout=timedelta(seconds=0.4),
            max_checks=plan.supervision_checks,
            channel_id="synthetic-capacity-soak",
        )
        self.components = dict(
            strategy=_RepeatingStrategy(),
            risk_config=risk_config(
                permitted_account_scope=rig.config.label, max_position_fraction="1"
            ),
            sizing_config=sizing_config(),
            mapper=BoundMapper(),
            quality_policy=quality_policy(),
            max_silence=timedelta(seconds=10),
            account_policy=account,
            feature_policy=CapturedFeaturePolicy("context", timedelta(seconds=5), 256),
            dispatch_policy=dispatcher_policy(
                timedelta(seconds=3), timedelta(seconds=0.05), supervision_policy=self.policy
            ),
        )
        bound = bind_paper_configuration(rig.config, rig.model(), **self.components)
        rig.hashes = bound.hashes
        rig.scope["configuration_hashes"] = {**bound.hashes, "broker": bound.broker_hash}
        rig.append("AUTHORIZE", rig.scope)
        self.identity = DurablePaperBroker.session_identity(
            rig.config, rig.model(), rig.authority()
        )
        PaperSessionLease.initialize(rig.ledger, self.identity)
        paper_journal.PaperExecutionJournal.initialize(rig.ledger, self.identity)
        self.store = AccountLedgerStore(account, self.identity)
        self.minimum = self.store.initialize(signed(private, self.store.binding_payload()))
        self.source, self.driver, self.monitor = TimeSource(), None, None
        self.stop_writer = None
        try:
            self.monitor = launch_supervisor(self.identity, self.policy)
            self.driver = PaperDispatcher(
                rig.config,
                rig.model(),
                authority=rig.authority(),
                root=rig.ledger,
                identity=self.identity,
                utc_clock=self.source.wall,
                monotonic_clock=self.source.monotonic,
                action_timeout=timedelta(seconds=3),
                heartbeat_interval=timedelta(seconds=0.05),
                account_minimum_head=self.minimum,
                supervision=self.monitor.channel,
                **self.components,
            )
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.driver is not None:
            _require(self.driver.close(), "owner did not close within its configured bound")
        if self.monitor is not None:
            self.monitor.close()
        if self.stop_writer is not None:
            self.stop_writer.join(timeout=2)
            _require(not self.stop_writer.is_alive(), "STOP writer did not finish during cleanup")
        self.rig.close()

    def financial(self):
        broker = self.driver._session._broker
        return {
            "ledger": InternalPaperBroker.ledger_snapshot(broker),
            "fills": deepcopy(tuple(broker.paper_fills)),
        }

    def paths(self):
        return [p for p in self.rig.ledger.iterdir() if p.is_file()] + [self.store.path]

    def metrics(self):
        from governance.config import paper_account

        result = {}
        for name, module, path in (
            ("broker", paper_journal, self.rig.ledger / paper_journal.FILENAME),
            ("settlement", paper_settlement, self.rig.ledger / paper_settlement.FILENAME),
            ("feed", paper_feed_journal, self.rig.ledger / paper_feed_journal.FILENAME),
            ("risk", paper_risk_journal, self.rig.ledger / paper_risk_journal.FILENAME),
            ("account", paper_account, self.store.path),
        ):
            size = path.stat().st_size
            _require(size <= module.MAX_BYTES, name + " exceeded its byte capacity")
            document = json.loads(path.read_bytes())
            count = len(document["records"])
            _require(count <= module.MAX_RECORDS, name + " exceeded its record capacity")
            result[name] = dict(
                bytes=size,
                records=count,
                max_bytes=module.MAX_BYTES,
                max_records=module.MAX_RECORDS,
            )
        return result

    def inspect(self, requests):
        return inspect_account_session(
            self.rig.ledger,
            self.identity,
            self.rig.config,
            self.rig.model(),
            authority=self.rig.authority(),
            account_minimum_head=self.driver.status()["account_head"],
            requests=requests,
            **self.components,
        )


def _stop(session, budget):
    driver, rig = session.driver, session.rig
    requested = monotonic()
    state, written = {}, Event()

    def write():
        try:
            rig.append("STOP", {"reason": "SYNTHETIC capacity qualification stop"})
            state["committed_at"] = monotonic()
        except BaseException as exc:
            state["error"] = type(exc).__name__
        finally:
            written.set()

    writer = Thread(target=write, daemon=True)
    session.stop_writer = writer
    writer.start()
    fenced, cancelled = None, None
    while monotonic() - requested < budget:
        status = driver.status()
        if status["fenced"] and fenced is None:
            fenced = monotonic()
        if status["cancellation_confirmed"]:
            cancelled = monotonic()
            break
        Event().wait(0.005)
    writer.join(timeout=max(0, budget - (monotonic() - requested)))
    refused = False
    if fenced is not None:
        try:
            driver.decide_captured()
        except DispatchBlocked:
            refused = True
    committed = "committed_at" in state
    return {
        "committed": committed,
        "cancellation_confirmed": cancelled is not None,
        "writer_pending_at_deadline": not written.is_set(),
        "writer_error": state.get("error"),
        "new_risk_refused": refused,
        "within_budget": (
            committed
            and "error" not in state
            and fenced is not None
            and cancelled is not None
            and refused
            and cancelled - requested < budget
        ),
        "request_to_commit_seconds": state["committed_at"] - requested if committed else None,
        "request_to_fence_seconds": fenced - requested if fenced is not None else None,
        "request_to_cancellation_seconds": cancelled - requested if cancelled is not None else None,
        "commit_to_fence_observed_seconds": (
            fenced - state["committed_at"] if committed and fenced is not None else None
        ),
        "observation_poll_seconds": 0.005,
    }


def run_soak(plan, output):
    """Retain public fixture journals/report; generate/delete keys outside the output tree."""
    if type(plan) is not SoakPlan:
        raise ValueError("concrete validated soak plan required")
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    started, baseline_rss = monotonic(), _rss()
    report = {
        "schema": "paper-capacity-soak-v1",
        "evidence_class": "SYNTHETIC_ENGINEERING",
        "plan": asdict(plan),
        "status": "FAIL",
        "operating_lane_qualified": False,
        "completed_cycles": 0,
        "completed_actions": 0,
        "duplicate_effects": 0,
        "samples": [],
        "stop": None,
        "runtime": {"python": sys.version.split()[0], "platform": sys.platform},
        "implementation": source_fingerprint(run_soak),
        "rate_denominator": "wall_time_including_startup_stop_reconstruction_cleanup",
        "memory_measurement": "process_ru_maxrss_high_water_increase_not_current_rss_or_leak_test",
    }
    session = None
    try:
        with ExitStack() as cleanup:
            keys = cleanup.enter_context(
                tempfile.TemporaryDirectory(prefix="netos-TEST-ONLY-soak-keys-")
            )
            session = _SyntheticSession(output, plan, Path(keys))
            cleanup.callback(session.close)
            driver, source, requests = session.driver, session.source, {}
            initial = session.financial()
            capacity_error = None

            def sample():
                elapsed = monotonic() - started
                growth = max(0, _rss() - baseline_rss)
                _require(elapsed < plan.max_wall_seconds, "soak wall budget exceeded")
                _require(growth <= plan.max_peak_rss_growth_bytes, "owner peak RSS growth exceeded")
                journals = session.metrics()
                report["samples"].append(
                    {
                        "elapsed_seconds": elapsed,
                        "journals": journals,
                        "owner_process_peak_rss_bytes": _rss(),
                        "peak_rss_increase_bytes": growth,
                        "supervision_requests": session.monitor.channel._sequence,
                    }
                )

            sample()
            for cycle in range(1, plan.cycles + 1):
                try:
                    if plan.scenario == "normal":
                        source.set(cycle)
                    observation = obs(MarketLane.IN_EQUITIES, "RELIANCE", t=source.wall())
                    driver.dispatch("assess", observation)
                    report["completed_actions"] += 1
                    if plan.scenario == "normal":
                        driver.dispatch("process", frame(cycle, seq=cycle, event=cycle, book=cycle))
                        report["completed_actions"] += 1
                        for row in driver.decide_captured():
                            if row.submission is not None:
                                request = row.sizing.order_request
                                requests[request.idempotency_key] = request
                        report["completed_actions"] += 1
                        driver.dispatch("execute_quote", "RELIANCE")
                        report["completed_actions"] += 1
                        before = session.financial()
                        duplicate = driver.dispatch("execute_quote", "RELIANCE")
                        report["completed_actions"] += 1
                        if duplicate.fills or session.financial() != before:
                            report["duplicate_effects"] += 1
                        _require(
                            report["duplicate_effects"] == 0, "duplicate created financial effects"
                        )
                except Exception as exc:
                    if plan.scenario == "normal":
                        raise
                    capacity_error = exc
                    break
                report["completed_cycles"] = cycle
                sample()
            if plan.scenario == "normal":
                before_idle = _hashes(session.paths())
                deadline = monotonic() + plan.idle_seconds
                while monotonic() < deadline:
                    _require(not driver.status()["fenced"], "idle owner unexpectedly fenced")
                    Event().wait(min(0.02, max(0, deadline - monotonic())))
                report["idle_journals_unchanged"] = _hashes(session.paths()) == before_idle
                _require(report["idle_journals_unchanged"], "idle heartbeat grew durable histories")
                before_stop = session.financial()
                report["stop"] = _stop(session, plan.stop_budget_seconds)
                _require(report["stop"]["within_budget"], "STOP exceeded the explicit test budget")
                _require(session.financial() == before_stop, "STOP altered financial state")
            else:
                _require(capacity_error is not None, "requested capacity boundary was not reached")
                report["capacity_refusal"] = type(capacity_error).__name__
                report["capacity_refusal_message"] = str(capacity_error)
                _require(driver.status()["fenced"], "capacity exhaustion did not fence owner")
                report["financial_state_unchanged"] = session.financial() == initial
                _require(report["financial_state_unchanged"], "capacity refusal changed finances")
            report["fills"] = len(session.driver._session._broker.paper_fills)
            if plan.scenario == "normal":
                _require(report["fills"] > 0, "normal profile did not exercise a partial fill")
            session.close()
            session.monitor.process.wait(timeout=2)
            denial = inspect_denial(session.policy, session.identity)
            report["terminal_reason"] = denial.reason
            _require(
                not denial.cancellation_confirmed and not denial.execution_reopen_allowed,
                "monitor claimed cleanup/reopening",
            )
            if plan.scenario == "monitor_capacity":
                _require(denial.reason == "CAPACITY", "monitor did not deny at configured capacity")
            if plan.scenario == "risk_capacity":
                _require(
                    isinstance(capacity_error, paper_risk_journal.RiskMemoryError)
                    and "capacity" in str(capacity_error),
                    "wrong saturation boundary",
                )
            hashes = _hashes(session.paths())
            try:
                recovered = session.inspect(requests)
            except AccountBindingError as exc:
                if plan.scenario == "normal":
                    raise
                _require(
                    str(exc) == "account session evidence is incomplete",
                    "unexpected account inspection refusal",
                )
                report["account_reconstruction"] = "REFUSED_INCOMPLETE"
                report["inspection_refusal"] = str(exc)
            else:
                _require(
                    plan.scenario == "normal", "incomplete capacity run reconstructed as complete"
                )
                _require(not recovered.execution_reopen_allowed, "inspection granted execution")
                report["account_reconstruction"] = "READ_ONLY_COMPLETE"
                report["account_evidence_hash"] = recovered.evidence_hash
            _require(_hashes(session.paths()) == hashes, "inspection modified histories")
            try:
                with session.store.acquire(driver.status()["account_head"]):
                    raise RuntimeError("used account reopened")
            except AccountBindingError:
                report["used_account_reopen_refused"] = True
            sample()
            report["journals"] = session.metrics()
            report["evidence_sha256"] = {
                str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in output.rglob("*")
                if p.is_file()
            }
            report["status"] = "PASS"
    except Exception as exc:
        report["error"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        if session is not None:
            try:
                session.close()
            except Exception as exc:
                report["status"] = "FAIL"
                report["cleanup_error"] = type(exc).__name__
        report["elapsed_seconds"] = monotonic() - started
        report["observed_actions_per_second"] = (
            report["completed_actions"] / report["elapsed_seconds"]
        )
        report["owner_process_peak_rss_bytes"] = _rss()
        report["peak_rss_increase_bytes"] = max(0, _rss() - baseline_rss)
        if (
            report["elapsed_seconds"] >= plan.max_wall_seconds
            or report["peak_rss_increase_bytes"] > plan.max_peak_rss_growth_bytes
        ):
            report["status"] = "FAIL"
            report["final_budget_failure"] = True
        with (output / "report.json").open("x") as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument(
        "--scenario", required=True, choices=["normal", "monitor_capacity", "risk_capacity"]
    )
    parser.add_argument("--cycles", required=True, type=int)
    parser.add_argument("--idle-seconds", required=True, type=float)
    parser.add_argument("--stop-budget-seconds", required=True, type=float)
    parser.add_argument("--max-wall-seconds", required=True, type=float)
    parser.add_argument("--max-peak-rss-growth-mib", required=True, type=int)
    parser.add_argument("--supervision-checks", required=True, type=int)
    args = parser.parse_args()
    plan = SoakPlan(
        args.scenario,
        args.cycles,
        args.idle_seconds,
        args.stop_budget_seconds,
        args.max_wall_seconds,
        args.max_peak_rss_growth_mib * 1024 * 1024,
        args.supervision_checks,
    )
    report = run_soak(plan, args.out)
    print(json.dumps({k: report[k] for k in ("status", "completed_cycles", "elapsed_seconds")}))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
