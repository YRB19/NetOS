"""Durable observed risk memory, not permission to reopen an execution session."""

import json
from copy import deepcopy
from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from governance.config.paper_session import PaperSessionLease, SessionOwnershipError
from risk_execution.broker.paper_journal import JournalHead
from simulation.paper_feed_recovery import inspect_feed_recovery
from simulation.paper_risk_journal import FILENAME, RiskMemoryError
from simulation.paper_risk_memory import inspect_risk_memory
from simulation.paper_settlement import digest
from tests.remediation.test_fresh_paper_session import snapshots
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_dispatcher import dispatch as dispatch
from tests.remediation.test_paper_dispatcher import ready
from tests.remediation.test_paper_feed_recovery import frame
from tests.slice13c.test_internal_paper_broker import at


def arguments(value, receipt, requests):
    rig, driver, _, components = value
    return dict(
        authority=rig.authority(),
        **{**components, "mapper": deepcopy(components["mapper"])},
        broker_minimum_head=receipt["broker_head"],
        settlement_minimum_head=receipt["settlement_head"],
        feed_minimum_head=receipt["feed_head"],
        risk_minimum_head=receipt["risk_head"],
        requests={q.idempotency_key: q for q in requests},
    )


def recover(value, receipt, requests):
    rig, driver, _, _ = value
    return inspect_risk_memory(
        rig.ledger, driver._identity, rig.config, rig.model(), **arguments(value, receipt, requests)
    )


def completed(value, *, filled=False, drawdown=False):
    _, driver, source, _ = value
    ready(value)
    row = (
        driver.decide_captured()
        if driver._components.get("feature_policy") is not None
        else driver.dispatch("decide", snapshots(at(1)))
    )[0]
    if filled or drawdown:
        source.set(2)
        driver.dispatch("process", frame(2, seq=2, event=2, book=2))
        assert driver.dispatch("execute_quote", "RELIANCE").fills
    if drawdown:
        source.set(3)
        assert driver.pulse()  # Expire the synthetic unfilled remainder before repricing.
        for second, price in ((3, 100000), (4, 100), (5, 100000)):
            source.set(second)
            driver.dispatch(
                "process", frame(second, seq=second, event=second, book=second, price=price)
            )
    receipt = driver.snapshot()
    assert driver.close()
    return receipt, [row.sizing.order_request]


def journal(value):
    path = value[0].ledger / FILENAME
    return path, json.loads(path.read_text())


def rewrite(path, document):
    previous = digest(document["header"])
    for index, record in enumerate(document["records"]):
        body = record["body"]
        body["previous"] = previous
        if index % 2:
            body["payload"]["intent_digest"] = document["records"][index - 1]["digest"]
        record["digest"] = previous = digest(body)
    path.write_text(json.dumps(document))


def genesis(receipt, document):
    return {**receipt, "risk_head": JournalHead(0, digest(document["header"]))}


def test_submitted_order_rate_and_dispatch_receipts_reconstruct_without_reopening(dispatch):
    _, driver, _, _ = dispatch
    ready(dispatch)
    row = driver.dispatch("decide", snapshots(at(1)))[0]
    receipt = driver.snapshot()
    assert driver.close()
    result = recover(dispatch, receipt, [row.sizing.order_request])
    assert result.peak_equity == 1000000
    assert result.recent_order_timestamps == (at(1),)
    assert result.dispatch_receipts
    assert not result.execution_reopen_allowed


@pytest.mark.parametrize(
    "dispatch", [{"ttl": "1", "risk": {"max_drawdown_fraction": "0.1"}}], indirect=True
)
def test_fresh_broker_feed_replay_preserves_high_water_and_latch_after_price_recovery(dispatch):
    receipt, requests = completed(dispatch, drawdown=True)
    result = recover(dispatch, receipt, requests)
    assert result.peak_equity > Decimal("1399000")
    assert result.drawdown_halt_latched
    assert result.peak_equity == receipt["peak_equity"]
    assert result.recent_order_timestamps == receipt["recent_order_timestamps"]
    assert json.loads(result.previous_universe)["instrument_ids"] == ["RELIANCE"]
    with pytest.raises(FrozenInstanceError):
        result.drawdown_halt_latched = False
    with pytest.raises(SessionOwnershipError):
        PaperSessionLease.acquire(dispatch[0].ledger, dispatch[1]._identity)


@pytest.mark.parametrize("command", ["STOP", "REVOKE", "expiry"])
def test_read_only_historical_inspection_after_current_permission_is_denied(dispatch, command):
    rig, driver, source, _ = dispatch
    receipt, requests = completed(dispatch, filled=True)
    if command == "expiry":
        source.set(1000)
    else:
        payload = {"reason": "synthetic read-only recovery"}
        if command == "REVOKE":
            payload["authorization_id"] = "grant-1"
        rig.append(command, payload)
    assert not recover(dispatch, receipt, requests).execution_reopen_allowed


def test_live_writer_prevents_joint_inspection(dispatch):
    ready(dispatch)
    with pytest.raises(RiskMemoryError):
        recover(dispatch, dispatch[1].snapshot(), [])


@pytest.mark.parametrize(
    "field,value",
    [
        ("peak_equity", "1"),
        ("drawdown_halt_latched", True),
        ("recent_order_timestamps", []),
        ("previous_universe", None),
    ],
)
def test_rechained_checkpoint_cannot_override_derived_memory(dispatch, field, value):
    receipt, requests = completed(dispatch)
    path, document = journal(dispatch)
    document["records"][-1]["body"]["payload"]["memory"][field] = value
    rewrite(path, document)
    with pytest.raises(RiskMemoryError):
        recover(dispatch, genesis(receipt, document), requests)


@pytest.mark.parametrize(
    "mutation",
    [
        "equity",
        "missing_valuation",
        "rate",
        "unknown_kind",
        "window",
        "expired",
        "monotonic",
        "scope",
        "anchor",
        "universe",
        "missing_dispatch",
        "schema",
    ],
)
def test_semantic_tampering_fails_even_with_only_genesis_risk_minimum(dispatch, mutation):
    receipt, requests = completed(dispatch, filled=True)
    path, document = journal(dispatch)
    decision = next(
        r["body"]["payload"]
        for r in document["records"][1::2]
        if any(e["kind"] == "SUBMISSION" for e in r["body"]["payload"]["events"])
    )
    events = decision["events"]
    physical = next(e["payload"] for e in events if e["kind"] == "DISPATCH")
    if mutation == "equity":
        next(e["payload"] for e in events if e["kind"] == "VALUATION")["equity"] = "1"
    elif mutation == "missing_valuation":
        events[:] = [e for e in events if e["kind"] != "VALUATION"]
    elif mutation == "rate":
        next(e["payload"] for e in events if e["kind"] == "SUBMISSION")["now"] = at(0).isoformat()
    elif mutation == "unknown_kind":
        events[-1]["kind"] = "RESET"
    elif mutation == "window":
        physical["window"]["control_digest"] = "a" * 64
    elif mutation == "expired":
        physical["completed_at"] = at(100).isoformat()
    elif mutation == "monotonic":
        physical["completed_monotonic"] = float("inf").hex()
    elif mutation == "scope":
        physical["instrument_id"] = "UNAUTHORIZED"
    elif mutation == "anchor":
        events[-1]["heads"]["broker"]["digest"] = "a" * 64
    elif mutation == "universe":
        next(e["payload"] for e in events if e["kind"] == "UNIVERSE")["version"] = "invented"
    elif mutation == "missing_dispatch":
        events[:] = [e for e in events if e["kind"] != "DISPATCH"]
    else:
        decision["extra"] = True
    rewrite(path, document)
    with pytest.raises(RiskMemoryError):
        recover(dispatch, genesis(receipt, document), requests)


def test_removed_post_fill_valuation_is_detected(dispatch):
    receipt, requests = completed(dispatch, filled=True)
    path, document = journal(dispatch)
    effect = next(
        document["records"][i + 1]["body"]["payload"]
        for i in range(0, len(document["records"]), 2)
        if document["records"][i]["body"]["payload"]["action"] == "execute_quote"
    )
    last = next(e for e in reversed(effect["events"]) if e["kind"] == "VALUATION")
    effect["events"].remove(last)
    rewrite(path, document)
    with pytest.raises(RiskMemoryError, match="both observed valuations"):
        recover(dispatch, genesis(receipt, document), requests)


@pytest.mark.parametrize(
    "filename",
    [FILENAME, "paper-execution.json", "paper-settlement.json", "paper-feed.json"],
)
def test_missing_evidence_refuses_reconstruction(dispatch, filename):
    receipt, requests = completed(dispatch, filled=True)
    path = dispatch[0].ledger / filename
    # Keep the assertion tied to actual filenames rather than silently testing a no-op removal.
    assert path.exists()
    path.unlink()
    with pytest.raises(RiskMemoryError):
        recover(dispatch, receipt, requests)


@pytest.mark.parametrize(
    "mode", ["duplicate", "directory", "symlink", "fifo", "dangling", "corrupt"]
)
def test_unsafe_or_incomplete_risk_file_is_not_repaired(dispatch, mode):
    import os

    receipt, requests = completed(dispatch)
    path, document = journal(dispatch)
    raw = path.read_bytes()
    if mode in {"directory", "symlink", "fifo"}:
        path.unlink()
        if mode == "directory":
            path.mkdir()
        elif mode == "symlink":
            target = path.with_suffix(".original")
            target.write_bytes(raw)
            path.symlink_to(target)
        else:
            os.mkfifo(path)
    elif mode == "duplicate":
        path.write_text('{"header":{},"header":{},"records":[]}')
    elif mode == "dangling":
        document["records"].pop()
        path.write_text(json.dumps(document))
    else:
        path.write_text("truncated{")
    with pytest.raises(RiskMemoryError):
        recover(dispatch, receipt, requests)
    if path.is_file() and not path.is_symlink():
        assert path.read_bytes() != b""


def test_required_external_receipt_detects_coherent_tail_rollback(dispatch):
    receipt, requests = completed(dispatch)
    path, document = journal(dispatch)
    document["records"] = document["records"][:2]
    rewrite(path, document)
    with pytest.raises(RiskMemoryError, match="required external head"):
        recover(dispatch, receipt, requests)


def test_missing_safety_action_cannot_hide_accounting_suffix(dispatch):
    receipt, requests = completed(dispatch)
    path, document = journal(dispatch)
    document["records"] = document["records"][:-2]
    rewrite(path, document)
    with pytest.raises(RiskMemoryError, match="uncovered accounting/feed suffix"):
        recover(dispatch, genesis(receipt, document), requests)


@pytest.mark.parametrize("stage", ["INTENT", "EFFECT"])
def test_write_failure_fences_new_risk_and_keeps_accounting_separately_inspectable(
    dispatch, monkeypatch, stage
):
    import simulation.paper_risk_journal as journal_module
    from tests.remediation.test_paper_startup import BoundMapper

    rig, driver, _, components = dispatch
    ready(dispatch)
    before = driver.snapshot()
    original = journal_module.sync_write

    def fail(path, document):
        if document["records"][-1]["body"]["kind"] == stage:
            raise OSError("synthetic risk disk failure")
        return original(path, document)

    monkeypatch.setattr(journal_module, "sync_write", fail)
    with pytest.raises(OSError):
        driver.dispatch("decide", snapshots(at(1)))
    assert driver.status()["fenced"]
    assert driver.status()["cancellation_confirmed"]
    assert not driver.status()["risk_evidence_complete"]
    receipt = driver.snapshot()
    assert not receipt["risk_evidence_complete"]
    requests = [r.request for r in driver._session._settlement._manager._records.values()]
    assert bool(requests) == (stage == "EFFECT")
    if stage == "INTENT":
        assert receipt["broker_head"] == before["broker_head"]
    assert driver.close()
    if stage == "EFFECT":
        with pytest.raises(RiskMemoryError):
            recover(dispatch, receipt, requests)
    bound = driver._bound
    accounting = inspect_feed_recovery(
        rig.ledger,
        driver._identity,
        rig.config,
        rig.model(),
        broker_minimum_head=receipt["broker_head"],
        settlement_minimum_head=receipt["settlement_head"],
        feed_minimum_head=receipt["feed_head"],
        requests={q.idempotency_key: q for q in requests},
        expected_risk_rule_version_id=bound.risk_rule_version_id,
        clock=lambda: at(1),
        mapper=BoundMapper(),
        mapper_fingerprint=bound.mapper_fingerprint,
        quality_policy=components["quality_policy"],
        max_silence=components["max_silence"],
    )
    assert accounting.accounting.portfolio_snapshot()["body"]["holdings"] == {}


def test_risk_capacity_refuses_next_action_without_pruning_or_blocking_cancellation(
    dispatch, monkeypatch
):
    import simulation.paper_risk_journal as journal_module

    _, driver, _, _ = dispatch
    ready(dispatch)
    row = driver.dispatch("decide", snapshots(at(1)))[0]
    before = driver.snapshot()
    monkeypatch.setattr(journal_module, "MAX_RECORDS", before["risk_head"].sequence)
    with pytest.raises(RiskMemoryError, match="capacity"):
        driver.dispatch("decide", snapshots(at(1)))
    assert driver.status()["cancellation_confirmed"]
    receipt = driver.snapshot()
    assert receipt["broker_head"].sequence > before["broker_head"].sequence
    assert receipt["lifecycle"]["body"]["records"][0]["history"][-1]["to"] == "CANCELLED"
    assert receipt["risk_head"] == before["risk_head"]
    assert not receipt["risk_evidence_complete"]
    assert driver.close()
    with pytest.raises(RiskMemoryError, match="uncovered accounting/feed suffix"):
        recover(dispatch, receipt, [row.sizing.order_request])


def test_dispatch_policy_is_signed_and_changed_policy_cannot_be_adopted(dispatch):
    receipt, requests = completed(dispatch)
    rig, driver, _, components = dispatch
    altered = deepcopy(components)
    altered["dispatch_policy"]["action_timeout_us"] += 1
    args = arguments(dispatch, receipt, requests)
    args["dispatch_policy"] = altered["dispatch_policy"]
    with pytest.raises(RiskMemoryError):
        inspect_risk_memory(rig.ledger, driver._identity, rig.config, rig.model(), **args)


def test_reconstruction_does_not_modify_any_evidence(dispatch):
    receipt, requests = completed(dispatch, filled=True)
    root = dispatch[0].ledger
    before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
    one = recover(dispatch, receipt, requests)
    two = recover(dispatch, receipt, requests)
    assert one == two
    assert before == {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}


def test_inspection_in_new_python_process_matches_observed_memory(dispatch, tmp_path):
    import pickle
    import subprocess
    import sys

    receipt, requests = completed(dispatch, filled=True)
    rig, driver, _, _ = dispatch
    payload = tmp_path / "synthetic-inspection.pkl"
    payload.write_bytes(
        pickle.dumps(
            (
                rig.ledger,
                driver._identity,
                rig.config,
                rig.model(),
                arguments(dispatch, receipt, requests),
            )
        )
    )
    script = """
import json, pickle, sys
from simulation.paper_risk_memory import inspect_risk_memory
root, identity, config, model, args = pickle.load(open(sys.argv[1], 'rb'))
view = inspect_risk_memory(root, identity, config, model, **args)
print(json.dumps({'hash':view.evidence_hash, 'peak':str(view.peak_equity),
                  'reopen':view.execution_reopen_allowed,
                  'trace_count':len(view.decision_traces),
                  'qualified':view.feature_provenance_qualified}))
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(payload)], capture_output=True, text=True, timeout=15
    )
    assert result.returncode == 0, result.stderr
    expected = recover(dispatch, receipt, requests)
    assert json.loads(result.stdout) == {
        "hash": expected.evidence_hash,
        "peak": str(expected.peak_equity),
        "reopen": False,
        "trace_count": len(expected.decision_traces),
        "qualified": expected.feature_provenance_qualified,
    }


def test_sigkill_between_action_effect_and_risk_commit_preserves_uncertainty(dispatch, tmp_path):
    import pickle
    import signal
    import subprocess
    import sys
    from copy import copy

    from risk_execution.broker.paper_journal import PaperExecutionJournal

    rig, driver, source, components = dispatch
    assert driver.close()
    root = tmp_path / "synthetic-crash-ledger"
    PaperSessionLease.initialize(root, driver._identity)
    PaperExecutionJournal.initialize(root, driver._identity)
    payload, evidence = tmp_path / "synthetic-crash.pkl", tmp_path / "synthetic-crash-receipt.pkl"
    payload.write_bytes(
        pickle.dumps((rig.config, rig.model(), rig.authority(), root, driver._identity, components))
    )
    script = """
import os, pickle, signal, sys
from datetime import timedelta
from simulation.paper_dispatcher import PaperDispatcher
from risk_execution.broker.paper_journal import JournalHead
from simulation.paper_settlement import digest
from tests.remediation.test_paper_dispatcher import TimeSource, ready
from tests.remediation.test_fresh_paper_session import snapshots
from tests.slice13c.test_internal_paper_broker import at
config, model, authority, root, identity, components = pickle.load(open(sys.argv[1], 'rb'))
source = TimeSource()
driver = PaperDispatcher(config, model, authority=authority, root=root, identity=identity,
    utc_clock=source.wall, monotonic_clock=source.monotonic,
    action_timeout=timedelta(seconds=2), heartbeat_interval=timedelta(seconds=.05), **components)
ready((None, driver, source, None))
def die():
    receipt = driver._session.snapshot()
    receipt['risk_head'] = JournalHead(0, digest(driver._risk.header))
    requests = [r.request for r in driver._session._settlement._manager._records.values()]
    with open(sys.argv[2], 'wb') as stream:
        pickle.dump((receipt, requests), stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.kill(os.getpid(), signal.SIGKILL)
driver._risk.commit = die
if components.get('feature_policy') is not None:
    driver.decide_captured()
else:
    driver.dispatch('decide', snapshots(at(1)))
"""
    child = subprocess.run(
        [sys.executable, "-c", script, str(payload), str(evidence)],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert child.returncode == -signal.SIGKILL, child.stderr
    receipt, requests = pickle.loads(evidence.read_bytes())
    assert requests
    clone = copy(rig)
    clone.ledger = root
    with pytest.raises(RiskMemoryError, match="unresolved risk intent"):
        recover((clone, driver, source, components), receipt, requests)
    with pytest.raises(SessionOwnershipError):
        PaperSessionLease.acquire(root, driver._identity)
