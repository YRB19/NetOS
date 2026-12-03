"""Offline deny-only monitor contracts: temporary roots and disposable processes."""

import json
import os
import signal
from dataclasses import replace
from datetime import timedelta
from threading import Event

import pytest

from governance.config.paper_account import AccountBindingError
from governance.config.paper_session import PaperSessionIdentity
from simulation.paper_supervision import (
    SupervisionError,
    inspect_denial,
    launch_supervisor,
    supervisor_policy,
)
from tests.remediation.test_paper_authority import operator_key as operator_key


def provision(tmp_path, *, timeout=0.5, maximum=100):
    root = tmp_path / "supervision"
    root.mkdir()
    policy = supervisor_policy(
        root,
        progress_timeout=timedelta(seconds=timeout),
        response_timeout=timedelta(seconds=0.2),
        max_checks=maximum,
        channel_id="synthetic-channel-1",
    )
    identity = PaperSessionIdentity("synthetic-account", "synthetic-session", "a" * 64)
    return identity, policy


def test_monitor_records_stalled_owner_and_cannot_reopen(tmp_path):
    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        monitor.channel.claim(identity)
        monitor.channel.exchange("BEGIN")
        assert monitor.process.wait(timeout=3) == 0
        receipt = inspect_denial(policy, identity)
        assert receipt.reason == "ACTION_TIMEOUT"
        assert not receipt.cancellation_confirmed
        assert not receipt.execution_reopen_allowed
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("CHECK")
        before = (tmp_path / "supervision" / "denial.json").read_bytes()
    assert (tmp_path / "supervision" / "denial.json").read_bytes() == before
    with pytest.raises(SupervisionError):
        launch_supervisor(identity, policy)


def test_watchdog_progress_cannot_extend_active_action_budget(tmp_path):
    identity, policy = provision(tmp_path, timeout=0.4)
    with launch_supervisor(identity, policy) as monitor:
        monitor.channel.claim(identity)
        monitor.channel.exchange("BEGIN")
        for _ in range(8):
            Event().wait(0.08)
            try:
                monitor.channel.exchange("IDLE")
            except SupervisionError:
                break
        assert monitor.process.wait(timeout=3) == 0
        assert inspect_denial(policy, identity).reason == "ACTION_TIMEOUT"


def test_monitor_death_is_sticky_denial_without_cleanup_claim(tmp_path):
    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        monitor.channel.claim(identity)
        monitor.process.kill()
        monitor.process.wait(timeout=3)
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("CHECK")
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("IDLE")
        with pytest.raises(SupervisionError):
            inspect_denial(policy, identity)


def test_stopped_monitor_cannot_acknowledge_late_progress(tmp_path):
    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        monitor.channel.claim(identity)
        os.kill(monitor.process.pid, signal.SIGSTOP)
        try:
            with pytest.raises(SupervisionError):
                monitor.channel.exchange("CHECK")
        finally:
            os.kill(monitor.process.pid, signal.SIGCONT)
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("CHECK")


def test_channel_cannot_be_reclaimed_or_bound_to_another_session(tmp_path):
    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        with pytest.raises(SupervisionError):
            monitor.channel.claim(replace(identity, session_id="other"))
        monitor.channel.claim(identity)
        with pytest.raises(SupervisionError):
            monitor.channel.claim(identity)


def test_progress_capacity_denies_without_pruning(tmp_path):
    identity, policy = provision(tmp_path, maximum=3)
    with launch_supervisor(identity, policy) as monitor:
        monitor.channel.claim(identity)
        monitor.channel.exchange("CHECK")
        monitor.channel.exchange("CHECK")
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("CHECK")
        assert monitor.process.wait(timeout=3) == 0
        assert inspect_denial(policy, identity).reason == "CAPACITY"


@pytest.mark.parametrize(
    "field,value",
    [
        ("progress_timeout_us", True),
        ("response_timeout_us", 0),
        ("max_checks", True),
        ("channel_id", ""),
        ("extra", "unapproved"),
    ],
)
def test_policy_tampering_refuses_monitor_start(tmp_path, field, value):
    identity, policy = provision(tmp_path)
    with pytest.raises((SupervisionError, ValueError)):
        launch_supervisor(identity, {**policy, field: value})
    assert not (tmp_path / "supervision" / "start.json").exists()


def test_receipt_corruption_or_other_identity_refuses_inspection(tmp_path):
    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        monitor.channel.claim(identity)
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("DENY")
        monitor.process.wait(timeout=3)
    with pytest.raises(SupervisionError):
        inspect_denial(policy, replace(identity, session_id="other"))
    path = tmp_path / "supervision" / "denial.json"
    document = json.loads(path.read_bytes())
    document["body"]["cancellation_confirmed"] = True
    path.write_text(json.dumps(document))
    with pytest.raises(SupervisionError):
        inspect_denial(policy, identity)


@pytest.fixture
def lane(tmp_path, operator_key):
    from governance.config.paper_account import AccountLedgerPolicy, AccountLedgerStore
    from governance.config.paper_session import PaperSessionLease
    from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
    from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
    from risk_execution.broker.paper_journal import PaperExecutionJournal
    from simulation.paper_dispatcher import PaperDispatcher, dispatcher_policy
    from simulation.paper_startup import bind_paper_configuration
    from tests.remediation.test_paper_account_binding import signed
    from tests.remediation.test_paper_dispatcher import TimeSource
    from tests.remediation.test_paper_execution_journal import JournalRig
    from tests.remediation.test_paper_feed_recovery import quality_policy
    from tests.remediation.test_paper_startup import BoundMapper
    from tests.unit._pipeline_helpers import risk_config, sizing_config

    root = tmp_path / "monitor"
    root.mkdir()
    policy = supervisor_policy(
        root,
        progress_timeout=timedelta(seconds=3),
        response_timeout=timedelta(seconds=0.4),
        max_checks=10000,
        channel_id="synthetic-paper-lane",
    )
    rig = JournalRig(tmp_path / "controls", operator_key)
    account = AccountLedgerPolicy(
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
        account_policy=account,
        dispatch_policy=dispatcher_policy(
            timedelta(seconds=3),
            timedelta(seconds=0.05),
            supervision_policy=policy,
        ),
    )
    bound = bind_paper_configuration(rig.config, rig.model(), **components)
    rig.hashes = bound.hashes
    rig.scope["configuration_hashes"] = {**bound.hashes, "broker": bound.broker_hash}
    rig.append("AUTHORIZE", rig.scope)
    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), rig.authority())
    PaperSessionLease.initialize(rig.ledger, identity)
    PaperExecutionJournal.initialize(rig.ledger, identity)
    store = AccountLedgerStore(account, identity)
    minimum = store.initialize(signed(operator_key[0], store.binding_payload()))
    source, monitors, drivers = TimeSource(), [], []

    def start(*, supervised=True, **overrides):
        monitor = launch_supervisor(identity, policy) if supervised else None
        if monitor is not None:
            monitors.append(monitor)
        args = dict(
            authority=rig.authority(),
            root=rig.ledger,
            identity=identity,
            utc_clock=source.wall,
            monotonic_clock=source.monotonic,
            action_timeout=timedelta(seconds=3),
            heartbeat_interval=timedelta(seconds=0.05),
            account_minimum_head=minimum,
            supervision=monitor.channel if monitor is not None else None,
            **components,
        )
        args.update(overrides)
        driver = PaperDispatcher(rig.config, rig.model(), **args)
        drivers.append(driver)
        return driver, monitor

    yield rig, store, source, components, identity, minimum, start, policy
    for driver in drivers:
        driver.close()
    for monitor in monitors:
        monitor.close()
    rig.close()


def test_supervised_dispatch_conserves_fills_and_reconstructs_read_only(lane):
    from simulation.paper_account_recovery import inspect_account_session
    from tests.remediation.test_fresh_paper_session import snapshots
    from tests.remediation.test_paper_dispatcher import ready
    from tests.remediation.test_paper_feed_recovery import frame
    from tests.slice13c.test_internal_paper_broker import at

    rig, store, source, components, identity, _, start, policy = lane
    driver, monitor = start()
    ready((rig, driver, source, components))
    row = driver.dispatch("decide", snapshots(at(1)))[0]
    source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    assert driver.dispatch("execute_quote", "RELIANCE").fills
    assert not driver.dispatch("execute_quote", "RELIANCE").fills
    assert driver.status()["supervision_bound"]
    assert driver.close()
    monitor.process.wait(timeout=3)
    result = inspect_account_session(
        rig.ledger,
        identity,
        rig.config,
        rig.model(),
        authority=rig.authority(),
        account_minimum_head=driver.status()["account_head"],
        requests={row.sizing.order_request.idempotency_key: row.sizing.order_request},
        **components,
    )
    assert not result.execution_reopen_allowed
    assert not inspect_denial(policy, identity).cancellation_confirmed
    with pytest.raises(AccountBindingError):
        with store.acquire(driver.status()["account_head"]):
            pytest.fail("supervision reopened used account")


def test_signed_supervision_cannot_be_omitted(lane):
    with pytest.raises(ValueError, match="dispatch policy differs"):
        lane[6](supervised=False)
    assert not (lane[0].ledger / "paper-risk-memory.json").exists()


def test_monitor_death_fences_dispatch_and_owner_cancels_pending(lane):
    from simulation.paper_dispatcher import DispatchBlocked
    from tests.remediation.test_fresh_paper_session import snapshots
    from tests.remediation.test_paper_dispatcher import ready
    from tests.slice13c.test_internal_paper_broker import at

    rig, _, source, components, _, _, start, _ = lane
    driver, monitor = start()
    ready((rig, driver, source, components))
    driver.dispatch("decide", snapshots(at(1)))
    monitor.process.kill()
    monitor.process.wait(timeout=3)
    assert not driver.pulse()
    assert driver.status()["fenced"]
    assert driver.status()["cancellation_confirmed"]
    with pytest.raises(DispatchBlocked):
        driver.dispatch("execute_quote", "RELIANCE")


def test_existing_operator_stop_overrides_healthy_monitor(lane):
    from tests.remediation.test_paper_dispatcher import ready

    rig, _, source, components, identity, _, start, policy = lane
    driver, monitor = start()
    ready((rig, driver, source, components))
    rig.append("STOP", {"reason": "synthetic operator stop"})
    assert not driver.pulse()
    assert driver.status()["fenced"]
    assert driver.status()["cancellation_confirmed"]
    assert driver.close()
    monitor.process.wait(timeout=3)
    assert not inspect_denial(policy, identity).execution_reopen_allowed


@pytest.mark.parametrize("stage", ["idle", "strategy", "risk_effect", "account_effect"])
def test_runtime_monitor_denies_while_entire_owner_is_stopped(lane, tmp_path, stage):
    from time import monotonic

    from tests.remediation.test_paper_process_supervision import SupervisedChild

    owner = SupervisedChild(lane[:7], tmp_path, stage, "empty")
    try:
        owner.assert_exclusive()
        paths = [p for p in lane[0].ledger.iterdir() if p.is_file()] + [lane[1].path]
        before = {p: p.read_bytes() for p in paths}
        deadline = monotonic() + 5
        while monotonic() < deadline:
            try:
                receipt = inspect_denial(lane[7], lane[4])
                break
            except SupervisionError:
                Event().wait(0.02)
        else:
            pytest.fail("independent monitor did not retain a denial while owner was stopped")
        assert receipt.reason == ("PROGRESS_TIMEOUT" if stage == "idle" else "ACTION_TIMEOUT")
        assert not receipt.cancellation_confirmed
        assert {p: p.read_bytes() for p in paths} == before
        owner.assert_exclusive()
        result = owner.resume()
        assert result["status"]["fenced"]
        assert not result["acknowledged"]
        assert result["ledger"] == result["before_ledger"]
        if stage in {"risk_effect", "account_effect"}:
            assert result["outcome_may_exist"]
    finally:
        owner.close()


def test_runtime_monitor_observes_killed_owner_without_claiming_cleanup(lane, tmp_path):
    from time import monotonic

    from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired
    from tests.remediation.test_paper_process_supervision import SupervisedChild

    owner = SupervisedChild(lane[:7], tmp_path, "idle", "partial")
    try:
        owner.process.kill()
        owner.process.communicate(timeout=5)
        deadline = monotonic() + 5
        while monotonic() < deadline:
            try:
                receipt = inspect_denial(lane[7], lane[4])
                break
            except SupervisionError:
                Event().wait(0.02)
        else:
            pytest.fail("monitor did not observe owner disconnection")
        assert receipt.reason == "OWNER_DISCONNECTED"
        assert not receipt.cancellation_confirmed
        with pytest.raises(SessionRecoveryRequired):
            PaperSessionLease.acquire(lane[0].ledger, lane[4])
    finally:
        owner.close()


def test_replayed_acknowledgment_poisoned_even_with_new_challenge(tmp_path):
    from threading import Thread
    from time import monotonic

    from simulation.paper_supervision import (
        SupervisedChannel,
        _binding,
        _digest,
        _pipe_pair,
        _receive,
        _send,
    )

    identity, policy = provision(tmp_path)
    owner, peer = _pipe_pair()
    channel = SupervisedChannel(owner, _binding(identity, policy))
    channel.claim(identity)

    def replay():
        try:
            request = _receive(peer, monotonic() + 2)
            ack = {"ack": _digest(request)}
            _send(peer, ack, monotonic() + 2)
            _receive(peer, monotonic() + 2)
            _send(peer, ack, monotonic() + 2)
        finally:
            peer.close()

    thread = Thread(target=replay)
    thread.start()
    try:
        channel.exchange("CHECK")
        with pytest.raises(SupervisionError, match="stale or invalid"):
            channel.exchange("CHECK")
        with pytest.raises(SupervisionError):
            channel.exchange("CHECK")
    finally:
        channel.close()
        thread.join(timeout=3)
        assert not thread.is_alive()


@pytest.mark.parametrize("change", ["replay", "other_binding", "boolean_sequence", "unknown_kind"])
def test_monitor_rejects_invalid_progress_and_retains_denial(tmp_path, change):
    from time import monotonic

    from simulation.paper_supervision import _digest, _send

    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        message = {
            "binding_hash": _digest(monitor.channel._binding),
            "sequence": 2,
            "nonce": "b" * 64,
            "kind": "CHECK",
        }
        if change == "replay":
            message["sequence"] = 1
        elif change == "other_binding":
            message["binding_hash"] = "c" * 64
        elif change == "boolean_sequence":
            message["sequence"] = True
        else:
            message["kind"] = "AUTHORIZE"
        _send(monitor.channel._transport, message, monotonic() + 0.2)
        assert monitor.process.wait(timeout=3) == 0
        receipt = inspect_denial(policy, identity)
        assert receipt.reason == "INVALID_PROGRESS"
        assert receipt.last_sequence == 1
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("CHECK")


@pytest.mark.parametrize("shape", ["oversized", "partial", "duplicate"])
def test_bad_or_trickled_frames_cannot_renew_progress(tmp_path, shape):
    import struct

    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        if shape == "oversized":
            raw = struct.pack("!I", 16385)
        elif shape == "partial":
            raw = struct.pack("!I", 100) + b"{"
        else:
            data = b'{"sequence":2,"sequence":2}'
            raw = struct.pack("!I", len(data)) + data
        monitor.channel._transport.sendall(raw)
        assert monitor.process.wait(timeout=3) == 0
        assert inspect_denial(policy, identity).reason == (
            "PROGRESS_TIMEOUT" if shape == "partial" else "INVALID_PROGRESS"
        )


@pytest.mark.parametrize("shape", ["symlink", "directory", "fifo"])
def test_unsafe_start_receipt_is_never_overwritten(tmp_path, shape):
    identity, policy = provision(tmp_path)
    path = tmp_path / "supervision" / "start.json"
    if shape == "symlink":
        target = tmp_path / "sentinel"
        target.write_text("preserve")
        path.symlink_to(target)
    elif shape == "directory":
        path.mkdir()
    else:
        os.mkfifo(path)
    with pytest.raises(SupervisionError):
        launch_supervisor(identity, policy)
    if shape == "symlink":
        assert target.read_text() == "preserve"
    assert os.path.lexists(path)


def test_failed_denial_write_never_reports_cleanup_or_success(tmp_path):
    identity, policy = provision(tmp_path)
    with launch_supervisor(identity, policy) as monitor:
        (tmp_path / "supervision" / "denial.json").mkdir()
        with pytest.raises(SupervisionError):
            monitor.channel.exchange("DENY")
        assert monitor.process.wait(timeout=3) != 0
        with pytest.raises(SupervisionError):
            inspect_denial(policy, identity)


def test_post_commit_monitor_loss_retains_possible_outcome(lane):
    from simulation.paper_dispatcher import DispatchBlocked
    from tests.remediation.test_fresh_paper_session import snapshots
    from tests.remediation.test_paper_dispatcher import ready
    from tests.slice13c.test_internal_paper_broker import at

    rig, _, source, components, _, _, start, _ = lane
    driver, monitor = start()
    ready((rig, driver, source, components))
    original = driver._account.commit

    def interrupted(heads):
        original(heads)
        monitor.process.kill()
        monitor.process.wait(timeout=3)

    driver._account.commit = interrupted
    with pytest.raises(DispatchBlocked) as error:
        driver.dispatch("decide", snapshots(at(1)))
    assert error.value.outcome_may_exist
    assert driver.status()["fenced"]
    assert driver._session._settlement._manager.records()


def test_changed_supervision_root_refuses_permission(lane, tmp_path):
    from simulation.paper_dispatcher import DispatchBlocked

    driver, _ = lane[6]()
    root = tmp_path / "monitor"
    root.rename(tmp_path / "old-monitor")
    root.mkdir()
    assert not driver.pulse()
    assert driver.status()["fenced"]
    with pytest.raises(DispatchBlocked):
        driver.dispatch("execute_quote", "RELIANCE")


def test_direct_composition_cannot_omit_signed_supervision_capability(lane):
    from risk_execution.broker.startup_authority import owned_account_binding, owned_dispatch_lease
    from simulation.fresh_paper_session import FreshPaperSession, PaperSessionBlocked

    rig, _, source, components, identity, minimum, _, _ = lane
    with (
        owned_account_binding(
            components["account_policy"],
            rig.ledger,
            identity,
            rig.authority(),
            minimum,
        ) as account,
        owned_dispatch_lease(rig.ledger, identity) as lease,
    ):
        with pytest.raises(PaperSessionBlocked, match="SUPERVISION_CAPABILITY_REQUIRED"):
            FreshPaperSession(
                rig.config,
                rig.model(),
                authority=rig.authority(),
                lease=lease,
                account_lease=account,
                clock=source.wall,
                **components,
            )


@pytest.mark.parametrize(
    "mutation", ["missing", "boolean", "binding", "nonce", "ack", "regression"]
)
def test_rechained_supervision_receipts_refuse_fabricated_history(lane, mutation):
    from simulation.paper_risk_journal import RiskMemoryError
    from simulation.paper_settlement import digest
    from tests.remediation.test_paper_risk_memory import (
        completed,
        genesis,
        journal,
        recover,
        rewrite,
    )

    rig, _, source, components, _, _, start, _ = lane
    driver, _ = start()
    value = rig, driver, source, components
    receipt, requests = completed(value)
    path, document = journal(value)
    checks = [
        event["payload"]
        for row in document["records"][1::2]
        for event in row["body"]["payload"]["events"]
        if event["kind"] == "DISPATCH"
    ]
    ack = checks[0]["supervision"]
    if mutation == "missing":
        del checks[0]["supervision"]
    elif mutation == "boolean":
        ack["sequence"] = True
    elif mutation == "binding":
        ack["binding_hash"] = "b" * 64
    elif mutation == "nonce":
        ack["nonce"] = "bad"
    elif mutation == "ack":
        ack["ack"] = "c" * 64
    else:
        checks[1]["supervision"]["sequence"] = ack["sequence"]
        target = checks[1]["supervision"]
        target["ack"] = digest({k: v for k, v in target.items() if k != "ack"})
    if mutation in {"boolean", "binding", "nonce"}:
        ack["ack"] = digest({k: v for k, v in ack.items() if k != "ack"})
    rewrite(path, document)
    with pytest.raises(RiskMemoryError):
        recover(value, genesis(receipt, document), requests)


def test_forked_channel_refuses_claim_even_if_parent_lock_was_held(tmp_path):
    from time import monotonic

    identity, policy = provision(tmp_path, timeout=2)
    with launch_supervisor(identity, policy) as monitor:
        channel = monitor.channel
        channel._lock.acquire()
        pid = os.fork()
        if pid == 0:
            try:
                channel.claim(identity)
            except SupervisionError:
                os._exit(0)
            os._exit(1)
        channel._lock.release()
        done, status = 0, 0
        try:
            deadline = monotonic() + 0.5
            while monotonic() < deadline:
                done, status = os.waitpid(pid, os.WNOHANG)
                if done:
                    break
                Event().wait(0.01)
        finally:
            if not done:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
        assert done, "forked capability waited on the vanished parent-thread lock"
        assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0
