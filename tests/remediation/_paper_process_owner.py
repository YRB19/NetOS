"""Disposable synthetic owner used only by process-supervision acceptance tests.

Input is a locally generated public-context pickle. The child never receives the
operator signing key. Its parent controls only this Popen child, not external PIDs.
"""

import json
import os
import pickle
import signal
import sys
from dataclasses import asdict
from datetime import timedelta
from pathlib import Path
from threading import current_thread

from risk_execution.broker.adapters.paper_internal import InternalPaperBroker
from simulation.paper_dispatcher import PaperDispatcher
from tests.remediation.test_fresh_paper_session import snapshots
from tests.remediation.test_paper_dispatcher import TimeSource, ready
from tests.remediation.test_paper_feed_recovery import frame


def emit(event, **values):
    print(json.dumps({"event": event, **values}, default=asdict), flush=True)


def main():
    context_path, stage, preparation = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    with context_path.open("rb") as stream:
        context = pickle.load(stream)
    monitor = None
    supervision_policy = context["components"]["dispatch_policy"].get("supervision")
    if supervision_policy is not None:
        from simulation.paper_supervision import launch_supervisor

        monitor = launch_supervisor(context["identity"], supervision_policy)
    source = TimeSource()  # Explicitly frozen injected clocks during suspension.
    driver = PaperDispatcher(
        context["config"],
        context["model"],
        authority=context["authority"],
        root=context["root"],
        identity=context["identity"],
        utc_clock=source.wall,
        monotonic_clock=source.monotonic,
        action_timeout=timedelta(seconds=3),
        heartbeat_interval=timedelta(seconds=0.05),
        account_minimum_head=context["minimum"],
        supervision=monitor.channel if monitor is not None else None,
        **context["components"],
    )
    ready((None, driver, source, context["components"]))

    def decide():
        return (
            driver.decide_captured()
            if context["components"].get("feature_policy") is not None
            else driver.dispatch("decide", snapshots(source.wall()))
        )

    if preparation in {"pending", "partial"} or stage == "fill_cost":
        decide()
    if preparation == "partial" or stage == "fill_cost":
        source.set(2)
        driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    if preparation == "partial":
        assert driver.dispatch("execute_quote", "RELIANCE").fills
    before = driver.snapshot()
    before_ledger = InternalPaperBroker.ledger_snapshot(driver._session._broker)
    paused = False

    def suspend():
        nonlocal paused
        if not paused:
            paused = True
            emit("SUSPENDING")
            os.kill(os.getpid(), signal.SIGSTOP)

    if stage == "strategy":
        strategy = context["components"]["strategy"]
        original = strategy.generate_candidate_trades

        def generate(*args):
            suspend()
            return original(*args)

        strategy.generate_candidate_trades = generate
    elif stage == "control":
        probe = driver._probe

        def delayed_probe(*args):
            if current_thread().name == "paper-owner":
                suspend()
            return probe(*args)

        driver._probe = delayed_probe
    elif stage == "account_intent":
        write = driver._account.store._write

        def delayed_write(document):
            result = write(document)
            if document["records"][-1]["body"]["kind"] == "INTENT":
                suspend()
            return result

        driver._account.store._write = delayed_write
    elif stage == "broker_intent":
        begin = driver._session._broker._journal.begin

        def delayed_begin(intent):
            result = begin(intent)
            if intent["operation"] == "PLACE":
                suspend()
            return result

        driver._session._broker._journal.begin = delayed_begin
    elif stage == "fill_cost":
        model = driver._session._broker._neutral
        estimate = model.legacy_estimate

        def delayed_estimate(*args, **kwargs):
            result = estimate(*args, **kwargs)
            suspend()
            return result

        model.legacy_estimate = delayed_estimate
    elif stage == "risk_effect":
        commit = driver._risk.commit

        def delayed_commit():
            result = commit()
            suspend()
            return result

        driver._risk.commit = delayed_commit
    elif stage == "account_effect":
        commit = driver._account.commit

        def delayed_commit(heads):
            result = commit(heads)
            suspend()
            return result

        driver._account.commit = delayed_commit
    elif stage != "idle":
        raise AssertionError("unknown test process boundary")

    state_path = context_path.with_suffix(".state.pkl")
    state_path.write_bytes(pickle.dumps({"before": before, "before_ledger": before_ledger}))
    emit("READY", status=driver.status())
    assert sys.stdin.readline().strip() == "go"
    error, acknowledged, possible_outcome = None, False, None
    try:
        if stage == "idle":
            suspend()
            driver.pulse()
        elif stage == "fill_cost":
            driver.dispatch("execute_quote", "RELIANCE")
            acknowledged = True
        else:
            decide()
            acknowledged = True
    except BaseException as exc:
        error = type(exc).__name__
        possible_outcome = getattr(exc, "outcome_may_exist", None)
    driver.pulse()
    driver.close()
    if monitor is not None:
        monitor.close()
    broker = driver._session._broker
    evidence = {
        "before": before,
        "before_ledger": before_ledger,
        "ledger": InternalPaperBroker.ledger_snapshot(broker),
        "requests": tuple(r.request for r in driver._session._settlement._manager.records()),
        "broker_head": broker._journal.head,
        "risk_head": driver._risk.head,
        "status": driver.status(),
        "acknowledged": acknowledged,
        "error": error,
        "outcome_may_exist": possible_outcome,
    }
    state_path.write_bytes(pickle.dumps(evidence))
    emit("FINISHED", status=driver.status(), acknowledged=acknowledged, error=error)


if __name__ == "__main__":
    main()
