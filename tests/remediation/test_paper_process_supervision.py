"""Process-stall qualification with synthetic accounts and TEST-ONLY controls."""

from threading import Event, Thread
from types import SimpleNamespace

import pytest

from risk_execution.broker.startup_authority import CurrentStartupAuthority
from simulation.paper_dispatcher import DispatchBlocked, _SampledClock
from tests.remediation.test_paper_account_binding import bound as bound
from tests.remediation.test_paper_account_binding import bundle
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_dispatcher import dispatch as dispatch
from tests.slice13c.test_internal_paper_broker import at


def sampled_clock(*, probe=None):
    fences = []

    def fence(reason):
        if not fences:
            fences.append(reason)

    clock = _SampledClock(
        lambda: at(0),
        lambda: 0.0,
        0.03,
        probe
        or (
            lambda *_: CurrentStartupAuthority(
                "test-auth",
                "test-session",
                1,
                "a" * 64,
                "b" * 64,
                frozenset({"RELIANCE"}),
                100,
                at(0),
                at(100),
            )
        ),
        fence,
        lambda: bool(fences),
    )
    return clock, fences


def test_owner_checks_real_elapsed_time_without_caller_or_watchdog():
    clock, fences = sampled_clock()
    with clock.sample():
        Event().wait(0.06)
        with pytest.raises(DispatchBlocked, match="ACTION_TIMEOUT"):
            clock.check_dispatch()
    assert fences == ["ACTION_TIMEOUT"]


def test_slow_permission_io_cannot_hide_behind_frozen_injected_clocks():
    def probe(*_):
        Event().wait(0.06)
        return SimpleNamespace(valid_from=at(0), expires_at=at(100))

    clock, fences = sampled_clock(probe=probe)
    with clock.sample():
        with pytest.raises(DispatchBlocked, match="ACTION_TIMEOUT"):
            clock.check_dispatch()
    assert fences == ["ACTION_TIMEOUT"]


def test_final_market_validation_is_inside_owner_deadline():
    clock, fences = sampled_clock()
    clock.market_check = lambda *_: Event().wait(0.06)
    with clock.sample():
        with pytest.raises(DispatchBlocked, match="ACTION_TIMEOUT"):
            clock.check_dispatch(instrument_id="RELIANCE")
    assert fences == ["ACTION_TIMEOUT"]


def test_watchdog_sees_real_action_age_when_injected_clocks_freeze():
    clock, _ = sampled_clock()
    with clock.sample():
        Event().wait(0.06)
        assert clock.action_expired(at(0), 0.0)


def test_initial_clock_io_is_inside_owner_deadline():
    clock, fences = sampled_clock()

    def slow_wall():
        Event().wait(0.06)
        return at(0)

    clock.wall = slow_wall
    with clock.sample():
        with pytest.raises(DispatchBlocked, match="ACTION_TIMEOUT"):
            clock.check_dispatch()
    assert fences == ["ACTION_TIMEOUT"]


def test_receipt_buffer_delay_cannot_return_late_permission():
    clock, fences = sampled_clock()
    clock.receipt_sink = lambda *_: Event().wait(0.06)
    with clock.sample():
        with pytest.raises(DispatchBlocked, match="ACTION_TIMEOUT"):
            clock.check_dispatch()
    assert fences == ["ACTION_TIMEOUT"]


def test_late_local_commit_cannot_acknowledge_success_without_other_threads():
    from simulation.paper_dispatcher import PaperDispatcher

    clock, _ = sampled_clock()
    driver = object.__new__(PaperDispatcher)
    driver._supervision = None
    driver._budget = None
    driver._clock, driver._account = clock, None
    driver._risk = SimpleNamespace(
        failed=False,
        begin=lambda *_: None,
        commit=lambda: Event().wait(0.06),
    )
    with clock.sample():
        with pytest.raises(DispatchBlocked, match="ACTION_TIMEOUT"):
            driver._record("assess", at(0), lambda: "synthetic outcome")
    assert driver._risk.failed


class SupervisedChild:
    def __init__(self, bound, tmp_path, stage, preparation):
        import subprocess
        import sys

        self.bound = bound
        self.path = bundle(bound, tmp_path / "public-process-context.pkl")
        self.process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "tests.remediation._paper_process_owner",
                str(self.path),
                stage,
                preparation,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self.receive("READY")
        self.process.stdin.write("go\n")
        self.process.stdin.flush()
        self.receive("SUSPENDING")
        self.wait_stopped()

    def receive(self, event):
        import json
        import selectors

        with selectors.DefaultSelector() as selector:
            selector.register(self.process.stdout, selectors.EVENT_READ)
            assert selector.select(10), f"owner did not reach {event}"
        line = self.process.stdout.readline()
        assert line, (
            self.process.stderr.read() if self.process.poll() is not None else "owner pipe closed"
        )
        result = json.loads(line)
        assert result["event"] == event, result
        return result

    def wait_stopped(self):
        import os
        import time

        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            pid, status = os.waitpid(self.process.pid, os.WUNTRACED | os.WNOHANG)
            if pid:
                assert os.WIFSTOPPED(status), "owner exited before suspension"
                return
            Event().wait(0.01)
        raise AssertionError("owner was not confirmed stopped")

    def assert_exclusive(self):
        from governance.config.paper_account import AccountBindingError
        from governance.config.paper_session import PaperSessionLease, SessionOwnershipError

        with pytest.raises(AccountBindingError):
            with self.bound[1].acquire(self.bound[5]):
                pytest.fail("supervision admitted another account writer")
        with pytest.raises(SessionOwnershipError):
            PaperSessionLease.acquire(self.bound[0].ledger, self.bound[4])

    def resume(self):
        import signal

        self.process.send_signal(signal.SIGCONT)
        output, errors = self.process.communicate(timeout=15)
        assert self.process.returncode == 0, errors
        assert '"event": "FINISHED"' in output, (output, errors)
        return self.evidence()

    def evidence(self):
        import pickle

        return pickle.loads(self.path.with_suffix(".state.pkl").read_bytes())

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.communicate(timeout=10)


@pytest.fixture
def supervised(bound, tmp_path):
    children = []

    def start(stage, preparation="empty"):
        # Register before startup so failed handshakes also release the disposable PID.
        owner = object.__new__(SupervisedChild)
        children.append(owner)
        owner.__init__(bound, tmp_path, stage, preparation)
        return owner

    yield start
    for owner in children:
        if hasattr(owner, "process"):
            owner.close()


@pytest.mark.parametrize(
    "stage",
    [
        "idle",
        "strategy",
        "control",
        "account_intent",
        "broker_intent",
        "fill_cost",
        "risk_effect",
        "account_effect",
    ],
)
def test_sigstop_beyond_budget_refuses_late_success_and_preserves_ownership(supervised, stage):
    import time

    owner = supervised(stage)
    owner.assert_exclusive()
    paths = [p for p in owner.bound[0].ledger.iterdir() if p.is_file()] + [owner.bound[1].path]
    before = {p: p.read_bytes() for p in paths}
    # Real elapsed time in the independent parent; both worker clocks remain frozen.
    deadline = time.monotonic() + 3.15
    while time.monotonic() < deadline:
        Event().wait(min(0.05, deadline - time.monotonic()))
    assert {p: p.read_bytes() for p in paths} == before
    owner.assert_exclusive()
    result = owner.resume()
    assert not result["acknowledged"]
    assert result["status"]["fenced"]
    assert result["status"]["reason"] == (
        "HEARTBEAT_OVERDUE" if stage == "idle" else "ACTION_TIMEOUT"
    )
    assert not result["status"]["writer_alive"]
    assert result["ledger"] == result["before_ledger"]
    if stage in {"broker_intent", "fill_cost"}:
        assert not result["status"]["cancellation_confirmed"]
    elif stage not in {"risk_effect", "account_effect"}:
        assert result["status"]["cancellation_confirmed"]
    if stage in {"risk_effect", "account_effect"}:
        assert result["outcome_may_exist"]


@pytest.mark.parametrize(
    "stage,preparation",
    [("idle", "pending"), ("idle", "partial"), ("strategy", "empty"), ("control", "empty")],
)
def test_parent_requests_stop_while_owner_process_is_suspended(supervised, stage, preparation):
    from governance.config.paper_account import AccountBindingError

    owner = supervised(stage, preparation)
    owner.assert_exclusive()
    rig = owner.bound[0]
    written, errors = Event(), []

    def stop():
        try:
            rig.append("STOP", {"reason": "synthetic external process supervision"})
        except BaseException as exc:
            errors.append(exc)
        finally:
            written.set()

    writer = Thread(target=stop, daemon=True)
    writer.start()
    # SIGSTOP may also freeze the watchdog while it holds a control read lock.
    # A requested STOP is not committed until append returns. In that case let
    # the owner's original action/heartbeat budget expire before resuming it.
    if not written.wait(0.2):
        Event().wait(3.15)
    result = owner.resume()
    writer.join(timeout=5)
    assert written.is_set() and not errors
    assert not result["acknowledged"]
    assert result["status"]["fenced"]
    assert result["status"]["cancellation_confirmed"]
    assert result["ledger"] == result["before_ledger"]
    assert not result["status"]["writer_alive"]
    if stage == "idle":
        from simulation.paper_account_recovery import inspect_account_session

        rig, store, _, components, identity, _, _ = owner.bound
        paths = [p for p in rig.ledger.iterdir() if p.is_file()] + [store.path]
        original = {p: p.read_bytes() for p in paths}
        view = inspect_account_session(
            rig.ledger,
            identity,
            rig.config,
            rig.model(),
            authority=rig.authority(),
            account_minimum_head=result["status"]["account_head"],
            requests={r.idempotency_key: r for r in result["requests"]},
            **components,
        )
        assert not view.execution_reopen_allowed
        assert {p: p.read_bytes() for p in paths} == original
    with pytest.raises(AccountBindingError):
        with owner.bound[1].acquire(owner.bound[5]):
            pytest.fail("STOP enabled account restart")


@pytest.mark.parametrize(
    "stage,preparation",
    [
        ("idle", "partial"),
        ("strategy", "empty"),
        ("broker_intent", "empty"),
        ("fill_cost", "empty"),
        ("risk_effect", "empty"),
        ("account_effect", "empty"),
    ],
)
def test_sigkill_keeps_effects_and_never_fabricates_cancellation_or_reopening(
    supervised, stage, preparation
):
    import signal

    from governance.config.paper_account import AccountBindingError
    from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired
    from risk_execution.broker.adapters.durable_paper import inspect_paper_recovery
    from risk_execution.broker.paper_journal import PaperRecoveryError

    owner = supervised(stage, preparation)
    owner.assert_exclusive()
    before = owner.evidence()
    owner.process.kill()
    owner.process.communicate(timeout=5)
    assert owner.process.returncode == -signal.SIGKILL
    rig, store, _, _, identity, minimum, _ = owner.bound
    with pytest.raises(AccountBindingError):
        with store.acquire(minimum):
            pytest.fail("killed owner was restarted with empty risk")
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, identity)
    document, head, phase, _ = store._read(minimum)
    assert phase != "CLOSED"
    with pytest.raises(AccountBindingError, match="incomplete"):
        with store.inspect(head):
            pytest.fail("dead owner manufactured complete supervision evidence")
    if stage in {"broker_intent", "fill_cost"}:
        with pytest.raises(PaperRecoveryError):
            inspect_paper_recovery(
                rig.ledger,
                identity,
                rig.config,
                rig.model(),
                minimum_head=before["before"]["broker_head"],
            )
    else:
        recovered = inspect_paper_recovery(
            rig.ledger,
            identity,
            rig.config,
            rig.model(),
            minimum_head=before["before"]["broker_head"],
        )
        assert recovered.ledger_snapshot() == before["before_ledger"]
        assert recovered.verify_ledger() == []
        if stage in {"risk_effect", "account_effect"}:
            assert len(recovered.request_bindings()) == 1
    assert not any(r["body"]["kind"] == "CLOSE" for r in document["records"])


@pytest.mark.parametrize("stage", ["broker_intent", "fill_cost"])
def test_blocked_stop_writer_is_not_a_committed_stop_or_confirmed_cancel(supervised, stage):
    from threading import Thread

    from governance.config.paper_account import AccountBindingError

    owner = supervised(stage)
    rig = owner.bound[0]
    before = rig.store.path.read_bytes()
    done, errors = Event(), []

    def stop():
        try:
            rig.append("STOP", {"reason": "synthetic supervisor escalation"})
        except BaseException as exc:
            errors.append(exc)
        finally:
            done.set()

    writer = Thread(target=stop)
    writer.start()
    try:
        assert not done.wait(0.1)
        assert rig.store.path.read_bytes() == before
        owner.assert_exclusive()
        # Terminate only the Popen child we created. Releasing its kernel lock
        # permits the independent STOP writer; it does not confirm order cleanup.
        owner.process.kill()
        owner.process.communicate(timeout=5)
        assert done.wait(5)
        assert not errors
        with rig.store.read(rig.head) as state:
            assert state.grant is None
        with pytest.raises(AccountBindingError):
            with owner.bound[1].inspect(owner.bound[5]):
                pytest.fail("killing a stalled writer fabricated complete account evidence")
    finally:
        if owner.process.poll() is None:
            owner.process.kill()
            owner.process.communicate(timeout=5)
        writer.join(timeout=5)
        assert not writer.is_alive()


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "boolean",
        "nonfinite",
        "noncanonical",
        "expired",
        "sample_changed",
        "within_regression",
        "across_regression",
    ],
)
def test_rechained_system_clock_receipts_cannot_qualify_bad_timing(dispatch, mutation):
    from simulation.paper_risk_journal import RiskMemoryError
    from tests.remediation.test_paper_risk_memory import (
        completed,
        genesis,
        journal,
        recover,
        rewrite,
    )

    receipt, requests = completed(dispatch)
    path, document = journal(dispatch)
    groups = [
        [
            event["payload"]
            for event in row["body"]["payload"]["events"]
            if event["kind"] == "DISPATCH"
        ]
        for row in document["records"][1::2]
    ]
    checks = next(group for group in groups if len(group) >= 2)
    first, second = checks[:2]
    completed_key = "completed_system_monotonic"
    start_key, checked_key = "sample_system_monotonic", "checked_system_monotonic"
    if mutation == "missing":
        del first[completed_key]
    elif mutation == "boolean":
        first[completed_key] = False
    elif mutation == "nonfinite":
        first[completed_key] = "nan"
    elif mutation == "noncanonical":
        first[completed_key] = first[completed_key].upper()
    elif mutation == "expired":
        first[completed_key] = (float.fromhex(first[start_key]) + 10.0).hex()
    elif mutation == "sample_changed":
        second[start_key] = (
            (float.fromhex(second[start_key]) + float.fromhex(second[checked_key])) / 2
        ).hex()
    elif mutation == "within_regression":
        second[checked_key] = second[start_key]
    elif mutation == "across_regression":
        target = next(group[0] for group in groups[1:] if group)
        for key in (start_key, checked_key, completed_key):
            target[key] = (float.fromhex(target[key]) - 1000.0).hex()
    rewrite(path, document)
    with pytest.raises(RiskMemoryError):
        recover(dispatch, genesis(receipt, document), requests)


def test_late_account_commit_cannot_acknowledge_success_without_other_threads():
    from simulation.paper_dispatcher import PaperDispatcher

    clock, _ = sampled_clock()
    driver = object.__new__(PaperDispatcher)
    driver._supervision = None
    driver._budget = None
    driver._clock = clock
    driver._account_heads = lambda: {}
    driver._risk = SimpleNamespace(failed=False, begin=lambda *_: None, commit=lambda: None)
    driver._account = SimpleNamespace(
        failed=False,
        begin=lambda *_: None,
        commit=lambda *_: Event().wait(0.06),
    )
    with clock.sample():
        with pytest.raises(DispatchBlocked, match="ACTION_TIMEOUT"):
            driver._record("assess", at(0), lambda: "synthetic outcome")
    assert driver._risk.failed
    assert driver._account.failed


def test_slow_idle_heartbeat_cannot_renew_frozen_injected_time():
    from threading import Lock
    from time import monotonic

    from simulation.paper_dispatcher import PaperDispatcher

    driver = object.__new__(PaperDispatcher)
    driver._supervision = None
    driver._budget = None
    driver._intraday = None
    driver._clock, _ = sampled_clock()
    driver._state, driver._pulse_lock = Lock(), Lock()
    driver._stop, driver._fenced = Event(), Event()
    driver._worker, driver._account, driver._reason = None, None, None
    driver._timeout, driver._last_pulse, driver._last_system_pulse = 0.03, 0.0, monotonic()

    def slow_probe(*_):
        Event().wait(0.06)
        return SimpleNamespace(valid_from=at(0), expires_at=at(100))

    driver._probe = slow_probe
    assert not driver.pulse(wait=False)
    assert driver._reason == "HEARTBEAT_OVERDUE"


@pytest.mark.parametrize("denial", ["fenced", "expired", "clock_regression"])
def test_post_commit_denial_never_reports_a_definite_zero_outcome(denial):
    from simulation.paper_dispatcher import PaperDispatcher

    clock, _ = sampled_clock()
    driver = object.__new__(PaperDispatcher)
    driver._supervision = None
    driver._budget = None
    driver._clock, driver._account = clock, None

    def commit():
        if denial == "fenced":
            clock.fence("synthetic external denial")
        elif denial == "expired":
            clock.check = lambda *_: SimpleNamespace(valid_from=at(0), expires_at=at(0))
        elif denial == "clock_regression":
            clock.last = at(1), 0.0

    driver._risk = SimpleNamespace(failed=False, begin=lambda *_: None, commit=commit)
    with clock.sample():
        with pytest.raises(DispatchBlocked) as failure:
            driver._record("assess", at(0), lambda: "already committed synthetic effect")
    assert failure.value.outcome_may_exist
    assert driver._risk.failed
