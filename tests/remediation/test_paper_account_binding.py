"""Synthetic operator account binding; no real account, key or provider is used."""

import base64
import json
import subprocess
from dataclasses import replace
from datetime import timedelta

import pytest

from governance.config.paper_account import (
    AccountBindingError,
    AccountLedgerPolicy,
    AccountLedgerStore,
)
from governance.config.paper_authority import canonical_bytes, digest
from governance.config.paper_session import PaperSessionLease, SessionOwnershipError
from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.paper_journal import PaperExecutionJournal
from simulation.paper_account_recovery import inspect_account_session
from simulation.paper_dispatcher import PaperDispatcher, dispatcher_policy
from simulation.paper_startup import bind_paper_configuration
from tests.remediation.test_fresh_paper_session import snapshots
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_dispatcher import TimeSource, ready
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.remediation.test_paper_feed_recovery import quality_policy
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._pipeline_helpers import risk_config, sizing_config


def signed(private, body):
    result = subprocess.run(
        ["openssl", "dgst", "-sha256", "-sign", str(private)],
        input=canonical_bytes(body),
        capture_output=True,
        check=True,
        timeout=20,
    )
    return {"body": body, "signature": base64.b64encode(result.stdout).decode()}


@pytest.fixture
def bound(tmp_path, operator_key, request):
    rig = JournalRig(tmp_path / "controls", operator_key)
    policy = AccountLedgerPolicy(
        tmp_path / "operator-accounts",
        rig.ledger,
        rig.config.label,
        "test-operator",
        operator_key[1],
    )
    components = dict(
        strategy=Tier1EqualWeightBuyHold(),
        risk_config=risk_config(
            permitted_account_scope=rig.config.label, max_position_fraction="1"
        ),
        sizing_config=sizing_config(),
        mapper=BoundMapper(),
        quality_policy=quality_policy(),
        max_silence=timedelta(seconds=10),
        dispatch_policy=dispatcher_policy(timedelta(seconds=3), timedelta(seconds=0.05)),
        account_policy=policy,
    )
    if getattr(request, "param", {}).get("features"):
        from simulation.paper_features import CapturedFeaturePolicy

        components["feature_policy"] = CapturedFeaturePolicy("context", timedelta(seconds=5), 128)
    configuration = bind_paper_configuration(rig.config, rig.model(), **components)
    rig.hashes = configuration.hashes
    rig.scope["configuration_hashes"] = {
        **configuration.hashes,
        "broker": configuration.broker_hash,
    }
    rig.append("AUTHORIZE", rig.scope)
    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), rig.authority())
    PaperSessionLease.initialize(rig.ledger, identity)
    PaperExecutionJournal.initialize(rig.ledger, identity)
    store = AccountLedgerStore(policy, identity)
    minimum = store.initialize(signed(operator_key[0], store.binding_payload()))
    source = TimeSource()
    drivers = []

    def start(**overrides):
        args = dict(
            authority=rig.authority(),
            root=rig.ledger,
            identity=identity,
            utc_clock=source.wall,
            monotonic_clock=source.monotonic,
            action_timeout=timedelta(seconds=3),
            heartbeat_interval=timedelta(seconds=0.05),
            account_minimum_head=minimum,
            **components,
        )
        args.update(overrides)
        driver = PaperDispatcher(rig.config, rig.model(), **args)
        drivers.append(driver)
        return driver

    yield rig, store, source, components, identity, minimum, start
    for driver in drivers:
        driver.close()
    rig.close()


def complete(bound):
    rig, _, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    row = driver.dispatch("decide", snapshots(at(1)))[0]
    assert driver.close()
    return driver, [row.sizing.order_request]


def inspect(bound, driver, requests):
    rig, store, _, components, identity, _, _ = bound
    return inspect_account_session(
        rig.ledger,
        identity,
        rig.config,
        rig.model(),
        authority=rig.authority(),
        account_minimum_head=driver.status()["account_head"],
        requests={r.idempotency_key: r for r in requests},
        **components,
    )


def test_account_receipt_reconstructs_exact_four_histories_without_reopening(bound):
    driver, requests = complete(bound)
    result = inspect(bound, driver, requests)
    assert not result.execution_reopen_allowed
    assert result.account_head == driver.status()["account_head"]
    assert result.risk.recent_order_timestamps == (at(1),)
    assert result.risk.broker_head.sequence > 0
    with pytest.raises(SessionOwnershipError):
        PaperSessionLease.acquire(bound[0].ledger, bound[4])
    with pytest.raises(AccountBindingError):
        bound[6]()


def test_another_root_or_session_cannot_claim_account(bound, tmp_path, operator_key):
    rig, store, _, components, identity, minimum, _ = bound
    other = tmp_path / "second-ledger"
    PaperSessionLease.initialize(other, identity)
    policy = replace(components["account_policy"], ledger_root=other)
    second = AccountLedgerStore(policy, identity)
    with pytest.raises(AccountBindingError):
        second.initialize(signed(operator_key[0], second.binding_payload()))
    with pytest.raises(AccountBindingError):
        with second.acquire(minimum):
            pytest.fail("second root acquired the same account")
    with pytest.raises(AccountBindingError):
        with AccountLedgerStore(
            components["account_policy"], replace(identity, session_id="new")
        ).acquire(minimum):
            pytest.fail("new session reset the binding")


def test_account_requires_external_minimum_and_exact_root_before_bootstrap(bound, tmp_path):
    with pytest.raises(AccountBindingError):
        bound[6](account_minimum_head=None)
    with pytest.raises(AccountBindingError):
        bound[6](root=tmp_path / "unbound")
    assert not (bound[0].ledger / "paper-risk-memory.json").exists()


def test_omitting_binding_cannot_reuse_signed_grant(bound):
    with pytest.raises(Exception, match="AUTHORITY_DENIED|CONFIGURATION"):
        bound[6](account_policy=None, account_minimum_head=None)


def test_two_writers_cannot_claim_the_same_external_binding(bound):
    first = bound[6]()
    with pytest.raises(AccountBindingError):
        bound[6]()
    assert not first.status()["fenced"]


def test_coherent_ledger_rollback_does_not_reset_external_used_claim(bound):
    rig = bound[0]
    initial = {p.name: p.read_bytes() for p in rig.ledger.iterdir() if p.is_file()}
    driver, _ = complete(bound)
    for p in rig.ledger.iterdir():
        if p.name in initial:
            p.write_bytes(initial[p.name])
        elif p.is_file():
            p.unlink()
    with pytest.raises(AccountBindingError):
        bound[6]()
    assert driver.status()["account_head"].sequence > 0


def test_external_store_rollback_is_rejected_by_retained_receipt(bound):
    store = bound[1]
    before = store.path.read_bytes()
    driver, requests = complete(bound)
    store.path.write_bytes(before)
    with pytest.raises(AccountBindingError):
        inspect(bound, driver, requests)


def test_read_only_inspection_keeps_all_bytes_and_survives_stop(bound):
    driver, requests = complete(bound)
    bound[0].append("STOP", {"reason": "synthetic stop"})
    paths = [p for p in bound[0].ledger.iterdir() if p.is_file()] + [bound[1].path]
    before = {p: p.read_bytes() for p in paths}
    assert not inspect(bound, driver, requests).execution_reopen_allowed
    assert {p: p.read_bytes() for p in paths} == before


def rechain(document):
    previous = digest(document["binding"])
    pending = None
    for sequence, row in enumerate(document["records"], 1):
        body = row["body"]
        body["sequence"], body["previous"] = sequence, previous
        if body["kind"] == "EFFECT":
            body["payload"]["intent_digest"] = pending
        row["digest"] = previous = digest(body)
        if body["kind"] == "INTENT":
            pending = previous


@pytest.mark.parametrize(
    "unsafe", ["missing", "symlink", "directory", "fifo", "duplicate", "corrupt", "oversized"]
)
def test_unsafe_account_storage_cannot_bootstrap(bound, tmp_path, unsafe):
    import os

    store = bound[1]
    raw = store.path.read_bytes()
    store.path.unlink()
    if unsafe == "symlink":
        target = tmp_path / "saved.json"
        target.write_bytes(raw)
        store.path.symlink_to(target)
    elif unsafe == "directory":
        store.path.mkdir()
    elif unsafe == "fifo":
        os.mkfifo(store.path)
    elif unsafe == "duplicate":
        store.path.write_text('{"binding":{},"binding":{},"records":[]}')
    elif unsafe == "corrupt":
        store.path.write_bytes(b"{")
    elif unsafe == "oversized":
        from governance.config.paper_account import MAX_BYTES

        store.path.write_bytes(b" " * (MAX_BYTES + 1))
    with pytest.raises(AccountBindingError):
        bound[6]()
    assert not (bound[0].ledger / "paper-risk-memory.json").exists()


@pytest.mark.parametrize(
    "tamper",
    ["signature", "root", "account", "boolean_sequence", "missing_effect", "action", "prefix"],
)
def test_changed_or_rechained_account_evidence_is_refused(bound, tamper):
    from simulation.paper_risk_journal import RiskMemoryError

    driver, requests = complete(bound)
    store = bound[1]
    document = json.loads(store.path.read_text())
    if tamper == "signature":
        document["binding"]["signature"] = "AA=="
    elif tamper == "root":
        document["binding"]["body"]["configuration"]["ledger_root"] += "-other"
    elif tamper == "account":
        document["binding"]["body"]["identity"]["account_id"] = "different"
    elif tamper == "boolean_sequence":
        document["records"][0]["body"]["sequence"] = True
        document["records"][0]["digest"] = digest(document["records"][0]["body"])
    elif tamper == "missing_effect":
        document["records"].pop(3)
        rechain(document)
    elif tamper == "action":
        document["records"][2]["body"]["payload"]["action"] = "process"
        rechain(document)
    elif tamper == "prefix":
        document["records"][1]["body"]["payload"]["heads"]["broker"]["digest"] = "a" * 64
        document["records"][2]["body"]["payload"]["heads"]["broker"]["digest"] = "a" * 64
        rechain(document)
    store.path.write_text(json.dumps(document))
    # Semantic guards must hold even when only the original genesis receipt survived.
    with pytest.raises((AccountBindingError, RiskMemoryError)):
        inspect_account_session(
            bound[0].ledger,
            bound[4],
            bound[0].config,
            bound[0].model(),
            authority=bound[0].authority(),
            account_minimum_head=bound[5],
            requests={r.idempotency_key: r for r in requests},
            **bound[3],
        )


def test_noop_heartbeats_conserve_account_receipts(bound):
    rig, _, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    before = driver.snapshot()["account_head"]
    for _ in range(3):
        assert driver.pulse()
    assert driver.snapshot()["account_head"] == before


@pytest.mark.parametrize("kind", ["INTENT", "EFFECT"])
def test_external_receipt_write_failure_fences_and_keeps_safety_cancel(bound, monkeypatch, kind):
    from governance.config.paper_account import AccountLedgerStore
    from simulation.paper_dispatcher import DispatchBlocked

    rig, _, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    driver.dispatch("decide", snapshots(at(1)))
    original = AccountLedgerStore._write

    def fail(store, document):
        if document["records"][-1]["body"]["kind"] == kind:
            raise OSError("synthetic account storage failure")
        return original(store, document)

    monkeypatch.setattr(AccountLedgerStore, "_write", fail)
    with pytest.raises((OSError, AccountBindingError, DispatchBlocked)):
        driver.dispatch("decide", snapshots(at(1)))
    assert driver.status()["fenced"]
    assert driver.status()["cancellation_confirmed"]
    assert not driver.status()["account_binding_qualified"]
    assert driver.close()
    with pytest.raises(AccountBindingError):
        inspect(bound, driver, [])


def test_capacity_never_prunes_and_still_cancels_pending_orders(bound, monkeypatch):
    import governance.config.paper_account as account

    rig, store, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    driver.dispatch("decide", snapshots(at(1)))
    before = store.path.read_bytes()
    monkeypatch.setattr(account, "MAX_RECORDS", driver.status()["account_head"].sequence + 2)
    with pytest.raises(AccountBindingError, match="capacity"):
        driver.dispatch("decide", snapshots(at(1)))
    assert driver.status()["cancellation_confirmed"]
    assert store.path.read_bytes() == before
    driver.close()


def test_in_process_rollback_stays_poisoned_after_restoring_file(bound):
    rig, store, source, components, _, _, start = bound
    initial = store.path.read_bytes()
    driver = start()
    ready((rig, driver, source, components))
    current = store.path.read_bytes()
    store.path.write_bytes(initial)
    with pytest.raises(AccountBindingError):
        driver.dispatch("decide", snapshots(at(1)))
    store.path.write_bytes(current)
    assert not driver.status()["account_binding_qualified"]
    assert driver.status()["fenced"]


def test_direct_fresh_composition_cannot_omit_account_ownership(bound):
    from simulation.fresh_paper_session import FreshPaperSession

    rig, _, source, components, identity, _, _ = bound
    with PaperSessionLease.acquire(rig.ledger, identity) as lease:
        with pytest.raises(AccountBindingError, match="capability"):
            FreshPaperSession(
                rig.config,
                rig.model(),
                authority=rig.authority(),
                lease=lease,
                clock=source.wall,
                **components,
            )


def test_partial_fills_duplicate_liquidity_and_full_receipt_recovery(bound):
    from tests.remediation.test_paper_feed_recovery import frame

    rig, _, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    row = driver.dispatch("decide", snapshots(at(1)))[0]
    source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    first = driver.dispatch("execute_quote", "RELIANCE")
    assert first.fills
    assert driver.dispatch("execute_quote", "RELIANCE").fills == ()
    assert driver.close()
    result = inspect(bound, driver, [row.sizing.order_request])
    assert not result.execution_reopen_allowed
    assert result.risk.recent_order_timestamps == (at(1),)


def bundle(bound, path, *, driver=None, requests=()):
    import pickle

    rig, _, _, components, identity, minimum, _ = bound
    arguments = dict(
        root=rig.ledger,
        identity=identity,
        config=rig.config,
        model=rig.model(),
        authority=rig.authority(),
        components=components,
        minimum=minimum if driver is None else driver.status()["account_head"],
        requests={r.idempotency_key: r for r in requests},
    )
    path.write_bytes(pickle.dumps(arguments))
    return path


def child(path, code):
    import sys

    return subprocess.run(
        [
            sys.executable,
            "-c",
            "import pickle,sys\na=pickle.load(open(sys.argv[1],'rb'))\n" + code,
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )


def test_second_process_is_excluded_by_account_lock(bound, tmp_path):
    driver = bound[6]()
    result = child(
        bundle(bound, tmp_path / "public-binding.pkl"),
        """
from governance.config.paper_account import AccountLedgerStore,AccountBindingError
try:
    with AccountLedgerStore(a['components']['account_policy'],a['identity']).acquire(a['minimum']):
        raise AssertionError('second process acquired account')
except AccountBindingError:
    print('excluded')
""",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "excluded"
    assert not driver.status()["fenced"]


def test_fresh_python_inspector_reproduces_evidence(bound, tmp_path):
    driver, requests = complete(bound)
    expected = inspect(bound, driver, requests)
    result = child(
        bundle(bound, tmp_path / "public-inspection.pkl", driver=driver, requests=requests),
        """
from simulation.paper_account_recovery import inspect_account_session
r=inspect_account_session(a['root'],a['identity'],a['config'],a['model'],
    authority=a['authority'],account_minimum_head=a['minimum'],requests=a['requests'],**a['components'])
assert not r.execution_reopen_allowed
print(r.evidence_hash)
""",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected.evidence_hash


def test_sigkill_after_local_effect_before_external_commit_preserves_uncertainty(bound, tmp_path):
    from simulation.paper_risk_journal import read_risk_journal

    result = child(
        bundle(bound, tmp_path / "public-crash.pkl"),
        """
import os,signal
from datetime import timedelta
from simulation.paper_dispatcher import PaperDispatcher
from tests.remediation.test_paper_dispatcher import TimeSource, ready
from tests.remediation.test_fresh_paper_session import snapshots
from tests.slice13c.test_internal_paper_broker import at
source=TimeSource()
d=PaperDispatcher(a['config'],a['model'],authority=a['authority'],root=a['root'],identity=a['identity'],
    utc_clock=source.wall,monotonic_clock=source.monotonic,action_timeout=timedelta(seconds=3),
    heartbeat_interval=timedelta(seconds=0.05),account_minimum_head=a['minimum'],**a['components'])
class Rig:
    pass
ready((Rig(),d,source,a['components']))
original=d._account.commit
def crash(heads):
    if d._account.document['records'][-1]['body']['payload']['action']=='decide':
        os.kill(os.getpid(),signal.SIGKILL)
    return original(heads)
d._account.commit=crash
d.dispatch('decide',snapshots(at(1)))
raise AssertionError('crash was not reached')
""",
    )
    assert result.returncode == -9, result.stderr
    store = bound[1]
    document, head, phase, _ = store._read(bound[5])
    assert phase == "PENDING"
    assert document["records"][-1]["body"]["payload"]["action"] == "decide"
    risk_path = bound[0].ledger / "paper-risk-memory.json"
    risk_doc = json.loads(risk_path.read_text())
    _, local_head = read_risk_journal(bound[0].ledger, risk_doc["header"])
    assert local_head.sequence == 6  # assess, process, decide all committed locally
    with pytest.raises(AccountBindingError):
        bound[6]()
    with pytest.raises(AccountBindingError, match="incomplete"):
        with store.inspect(head):
            pytest.fail("incomplete account evidence was accepted")


def test_wrong_operator_key_cannot_provision_mapping(bound, tmp_path):
    policy = replace(bound[3]["account_policy"], registry_root=tmp_path / "other-operator")
    store = AccountLedgerStore(policy, bound[4])
    with pytest.raises(AccountBindingError):
        store.initialize({"body": store.binding_payload(), "signature": "AA=="})
    assert not store.path.exists()


def test_ledger_and_account_roots_must_be_separate(bound):
    policy = bound[3]["account_policy"]
    for root in (policy.ledger_root, policy.ledger_root / "receipts", policy.ledger_root.parent):
        with pytest.raises(AccountBindingError, match="outside"):
            replace(policy, registry_root=root)


@pytest.mark.parametrize("target", ["lock", "registry", "ledger"])
def test_replaced_ownership_storage_fences_owner(bound, tmp_path, target):
    import shutil

    from risk_execution.broker.paper_journal import ExecutionDurabilityError

    rig, store, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    if target == "lock":
        store.lock_path.rename(tmp_path / "original-account.lock")
        store.lock_path.touch()
    else:
        root = store.policy.registry_root if target == "registry" else rig.ledger
        saved = tmp_path / f"original-{target}"
        root.rename(saved)
        shutil.copytree(saved, root)
    with pytest.raises((AccountBindingError, SessionOwnershipError, ExecutionDurabilityError)):
        driver.dispatch("decide", snapshots(at(1)))
    assert driver.status()["fenced"]
    assert not driver.status()["account_binding_qualified"]


def test_bootstrap_failure_consumes_account_claim_before_ledger_acquisition(bound):
    rig, store, _, _, _, minimum, start = bound
    (rig.ledger / "session-owner.json").unlink()
    with pytest.raises(SessionOwnershipError):
        start()
    _, _, phase, _ = store._read(minimum)
    assert phase == "STARTED"
    with pytest.raises(AccountBindingError, match="already claimed"):
        start()


def test_failed_final_receipt_does_not_claim_complete_account_evidence(bound, monkeypatch):
    driver = bound[6]()
    original = AccountLedgerStore._write

    def fail(store, document):
        if document["records"][-1]["body"]["kind"] == "CLOSE":
            raise OSError("synthetic final receipt failure")
        return original(store, document)

    monkeypatch.setattr(AccountLedgerStore, "_write", fail)
    assert driver.close()
    assert not driver.status()["account_binding_qualified"]
    with pytest.raises(AccountBindingError, match="incomplete"):
        inspect(bound, driver, [])


def test_byte_capacity_reservation_uses_actual_serialized_size(bound, monkeypatch):
    import governance.config.paper_account as account

    driver = bound[6]()
    store = bound[1]
    before = store.path.read_bytes()
    monkeypatch.setattr(account, "MAX_BYTES", len(before) + 3 * account.MAX_RECORD_BYTES - 1)
    with pytest.raises(AccountBindingError, match="capacity"):
        driver.dispatch("decide", snapshots(at(0)))
    assert store.path.read_bytes() == before
    assert driver.status()["cancellation_confirmed"]


def test_stop_during_partial_fill_preserves_receipts_and_cancels_remainder(bound):
    from tests.remediation.test_paper_feed_recovery import frame

    rig, _, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    row = driver.dispatch("decide", snapshots(at(1)))[0]
    source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    assert driver.dispatch("execute_quote", "RELIANCE").fills
    rig.append("STOP", {"reason": "synthetic partial-fill stop"})
    assert not driver.pulse()
    assert driver.status()["cancellation_confirmed"]
    assert driver.close()
    assert not inspect(bound, driver, [row.sizing.order_request]).execution_reopen_allowed


def test_account_capability_cannot_be_borrowed_by_another_thread(bound):
    from threading import Thread

    driver = bound[6]()
    errors = []

    def borrow():
        try:
            driver._account.check()
        except AccountBindingError as exc:
            errors.append(str(exc))

    worker = Thread(target=borrow)
    worker.start()
    worker.join(timeout=2)
    assert errors and "process/thread" in errors[0]
    assert driver._account.failed


def test_account_policy_changes_require_new_signed_configuration(bound, tmp_path):
    rig, _, _, components, _, _, _ = bound
    original = bind_paper_configuration(rig.config, rig.model(), **components)
    changed = {
        **components,
        "account_policy": replace(
            components["account_policy"], registry_root=tmp_path / "new-registry"
        ),
    }
    assert (
        bind_paper_configuration(rig.config, rig.model(), **changed).hashes["data"]
        != original.hashes["data"]
    )
    assert (
        bind_paper_configuration(
            rig.config, rig.model(), **{**components, "account_policy": None}
        ).hashes["data"]
        != original.hashes["data"]
    )


@pytest.mark.parametrize("bound", [{"features": True}], indirect=True)
def test_account_binding_and_captured_feature_trace_reconstruct_together(bound):
    rig, _, source, components, _, _, start = bound
    driver = start()
    ready((rig, driver, source, components))
    row = driver.decide_captured()[0]
    assert driver.close()
    result = inspect(bound, driver, [row.sizing.order_request])
    assert result.risk.feature_provenance_qualified
    assert result.risk.decision_traces
