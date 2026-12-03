"""Injected-time dispatcher contracts; no provider or real operator session."""

from datetime import timedelta
from threading import Event, Lock, Thread, current_thread

import pytest

from governance.config.paper_session import PaperSessionLease
from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
from markets.lane import MarketLane
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.paper_journal import PaperExecutionJournal
from simulation.paper_dispatcher import DispatchBlocked, PaperDispatcher, dispatcher_policy
from simulation.paper_startup import bind_paper_configuration
from tests.remediation.test_fresh_paper_session import snapshots
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.remediation.test_paper_feed_recovery import frame, quality_policy
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13.helpers import obs
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._pipeline_helpers import risk_config, sizing_config


class TimeSource:
    def __init__(self):
        self.utc = at(0)
        self.mono = 0.0
        self.lock = Lock()

    def wall(self):
        with self.lock:
            return self.utc

    def monotonic(self):
        with self.lock:
            return self.mono

    def set(self, second):
        with self.lock:
            self.utc, self.mono = at(second), float(second)


@pytest.fixture
def dispatch(tmp_path, operator_key, request):
    rig = JournalRig(tmp_path / "controls", operator_key)
    source = TimeSource()
    options = getattr(request, "param", {})
    if "ttl" in options:
        from dataclasses import replace
        from decimal import Decimal

        rig.config = replace(
            rig.config,
            assumptions=replace(rig.config.assumptions, order_ttl_seconds=Decimal(options["ttl"])),
        )
    components = dict(
        strategy=options.get("strategy", Tier1EqualWeightBuyHold()),
        risk_config=risk_config(
            permitted_account_scope=rig.config.label,
            max_position_fraction="1",
            **options.get("risk", {}),
        ),
        sizing_config=sizing_config(**options.get("sizing", {})),
        mapper=options.get("mapper", BoundMapper()),
        quality_policy=options.get("quality_policy", quality_policy()),
        max_silence=timedelta(seconds=10),
        dispatch_policy=dispatcher_policy(
            timedelta(seconds=options.get("timeout", 2)), timedelta(seconds=0.05)
        ),
    )
    if options.get("features"):
        from simulation.paper_features import CapturedFeaturePolicy

        components["feature_policy"] = (
            CapturedFeaturePolicy("context", timedelta(seconds=5), 128)
            if options["features"] is True
            else options["features"]
        )
    bound = bind_paper_configuration(rig.config, rig.model(), **components)
    rig.hashes = bound.hashes
    rig.scope["configuration_hashes"] = {**bound.hashes, "broker": bound.broker_hash}
    if "instruments" in options:
        rig.scope["instruments"] = options["instruments"]
    if "expires" in options:
        rig.scope["expires_at"] = at(options["expires"]).isoformat()
    rig.append("AUTHORIZE", rig.scope)
    authority = rig.authority()
    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), authority)
    PaperSessionLease.initialize(rig.ledger, identity)
    PaperExecutionJournal.initialize(rig.ledger, identity)
    driver = PaperDispatcher(
        rig.config,
        rig.model(),
        authority=authority,
        root=rig.ledger,
        identity=identity,
        utc_clock=source.wall,
        monotonic_clock=source.monotonic,
        action_timeout=timedelta(seconds=options.get("timeout", 2)),
        heartbeat_interval=timedelta(seconds=0.05),
        **components,
    )
    yield rig, driver, source, components
    driver.close()
    rig.close()


def ready(dispatch):
    _, driver, source, _ = dispatch
    driver.dispatch("assess", obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0)))
    source.set(1)
    driver.dispatch("process", frame())
    assert driver.pulse(), driver.status()


def test_dispatch_samples_time_and_conserves_duplicate_liquidity(dispatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    result = driver.dispatch("decide", snapshots(at(1)))
    assert result[0].submission is not None
    source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    assert len(driver.dispatch("execute_quote", "RELIANCE").fills) == 1
    assert driver.dispatch("execute_quote", "RELIANCE").fills == ()


def test_idle_stop_pulse_cancels_pending_without_market_events(dispatch):
    rig, driver, _, _ = dispatch
    ready(dispatch)
    driver.dispatch("decide", snapshots(at(1)))
    rig.append("STOP", {"reason": "synthetic idle stop"})
    driver.pulse()
    assert driver.status()["fenced"]
    assert driver.status()["cancellation_confirmed"]
    with pytest.raises(DispatchBlocked):
        driver.dispatch("execute_quote", "RELIANCE")


@pytest.mark.parametrize("command", ["STOP", "REVOKE", "expiry"])
def test_watchdog_fences_idle_session_without_feed(dispatch, command):
    rig, driver, source, _ = dispatch
    ready(dispatch)
    driver.dispatch("decide", snapshots(at(1)))
    if command == "expiry":
        source.set(100)
    else:
        payload = {"reason": "synthetic idle denial"}
        if command == "REVOKE":
            payload["authorization_id"] = "grant-1"
        rig.append(command, payload)
    assert driver._fenced.wait(2)
    driver.pulse()
    assert driver.status()["cancellation_confirmed"]
    assert driver.snapshot()["portfolio"]["body"]["holdings"] == {}


def test_noop_pulses_do_not_grow_durable_histories(dispatch):
    _, driver, _, _ = dispatch
    ready(dispatch)
    before = driver.snapshot()
    for _ in range(4):
        assert driver.pulse(), driver.status()
    after = driver.snapshot()
    for name in ("broker_head", "settlement_head", "feed_head", "risk_head"):
        assert before[name] == after[name]


@pytest.mark.parametrize("dispatch", [{"ttl": "1"}], indirect=True)
def test_ttl_heartbeat_expires_order_without_matching_quote(dispatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    driver.dispatch("decide", snapshots(at(1)))
    source.set(2)
    driver.pulse()
    records = driver.snapshot()["lifecycle"]["body"]["records"]
    assert records[0]["history"][-1]["to"] == "ACKNOWLEDGED"
    source.set(3)
    driver.pulse()
    records = driver.snapshot()["lifecycle"]["body"]["records"]
    assert records[0]["history"][-1]["to"] == "REJECTED"
    assert not driver.status()["fenced"]


def run_async(driver, action, *args):
    done, box = Event(), {}

    def call():
        try:
            box["value"] = driver.dispatch(action, *args)
        except BaseException as exc:
            box["error"] = exc
        finally:
            done.set()

    thread = Thread(target=call)
    thread.start()
    return thread, done, box


def test_stop_while_strategy_stalled_fences_then_cancels_on_owner(dispatch, monkeypatch):
    rig, driver, _, components = dispatch
    ready(dispatch)
    driver.dispatch("decide", snapshots(at(1)))
    entered, release = Event(), Event()
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        entered.set()
        assert release.wait(4)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    thread, done, box = run_async(driver, "decide", snapshots(at(1)))
    try:
        assert entered.wait(2)
        rig.append("STOP", {"reason": "synthetic stalled strategy stop"})
        assert driver._fenced.wait(2)
        assert driver.status()["active"]
        assert not driver.status()["cancellation_confirmed"]
    finally:
        release.set()
    assert done.wait(3)
    thread.join()
    assert "error" in box
    assert driver.status()["cancellation_confirmed"]
    assert driver.snapshot()["lifecycle"]["body"]["records"][0]["history"][-1]["to"] == "CANCELLED"
    assert driver.snapshot()["portfolio"]["body"]["holdings"] == {}


@pytest.mark.parametrize("dispatch", [{"timeout": 1.5}], indirect=True)
def test_real_wait_timeout_fences_late_strategy_with_frozen_injected_clock(dispatch, monkeypatch):
    _, driver, _, components = dispatch
    ready(dispatch)
    entered, release = Event(), Event()
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        entered.set()
        assert release.wait(4)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    thread, done, box = run_async(driver, "decide", snapshots(at(1)))
    try:
        assert entered.wait(2)
        assert done.wait(2)
        assert isinstance(box["error"], DispatchBlocked)
        assert box["error"].outcome_may_exist
        assert driver.status()["fenced"]
        assert not driver.status()["cancellation_confirmed"]
        with pytest.raises(DispatchBlocked):
            driver.dispatch("execute_quote", "RELIANCE")
    finally:
        release.set()
    thread.join(2)
    driver.pulse()
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []
    assert driver.status()["cancellation_confirmed"]


def test_time_advance_during_strategy_cannot_use_frozen_sample(dispatch, monkeypatch):
    _, driver, source, components = dispatch
    ready(dispatch)
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        source.set(4)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    with pytest.raises(DispatchBlocked):
        driver.dispatch("decide", snapshots(at(1)))
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []


@pytest.mark.parametrize("axis", ["wall", "monotonic", "nonfinite", "boolean"])
def test_bad_or_regressed_clock_fences_without_new_risk(dispatch, axis):
    _, driver, source, _ = dispatch
    ready(dispatch)
    with source.lock:
        if axis == "wall":
            source.utc = at(0)
        if axis == "monotonic":
            source.mono = 0
        if axis == "nonfinite":
            source.mono = float("nan")
        if axis == "boolean":
            source.mono = True
    driver.pulse(wait=False)
    assert driver.status()["fenced"]
    with pytest.raises(DispatchBlocked):
        driver.dispatch("decide", snapshots(at(1)))


def test_control_read_failure_fences_even_without_market_event(dispatch, monkeypatch):
    _, driver, _, _ = dispatch
    ready(dispatch)

    def fail(*args):
        raise OSError("synthetic control read failure")

    monkeypatch.setattr(driver, "_probe", fail)
    assert driver._fenced.wait(2)
    driver.pulse()
    assert driver.status()["cancellation_confirmed"]
    with pytest.raises(DispatchBlocked):
        driver.dispatch("execute_quote", "RELIANCE")


def test_current_artifact_change_is_detected_by_idle_watchdog(dispatch):
    _, driver, _, components = dispatch
    ready(dispatch)
    components["mapper"].shift = 1
    assert driver._fenced.wait(2)
    assert driver.status()["reason"] == "CONFIGURATION_CHANGED"
    with pytest.raises(DispatchBlocked):
        driver.dispatch("process", frame())


def test_expiry_after_durable_intent_refuses_effect_and_retains_uncertainty(dispatch, monkeypatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    broker = driver._session._broker
    original = broker._journal.begin

    def begin(intent):
        result = original(intent)
        if intent["operation"] == "PLACE":
            source.set(100)
        return result

    monkeypatch.setattr(broker._journal, "begin", begin)
    from risk_execution.order_lifecycle.checkpoint import CheckpointError

    with pytest.raises(CheckpointError):
        driver.dispatch("decide", snapshots(at(1)))
    assert broker._orders == {}
    assert driver.status()["fenced"]
    assert not driver.status()["cancellation_confirmed"]
    assert driver.status()["cancellation_error"]


def test_slow_cost_work_cannot_book_fill_after_expiry(dispatch, monkeypatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    driver.dispatch("decide", snapshots(at(1)))
    source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    model = driver._session._broker._neutral
    original = model.legacy_estimate

    def estimate(*args, **kwargs):
        result = original(*args, **kwargs)
        source.set(100)
        return result

    monkeypatch.setattr(model, "legacy_estimate", estimate)
    with pytest.raises(DispatchBlocked):
        driver.dispatch("execute_quote", "RELIANCE")
    assert driver._session._broker._qty == {}
    assert not driver.status()["cancellation_confirmed"]


def test_unknown_action_is_not_dispatched(dispatch):
    _, driver, _, _ = dispatch
    with pytest.raises(DispatchBlocked, match="UNKNOWN_ACTION"):
        driver.dispatch("place_order", object())
    assert not driver.status()["fenced"]


@pytest.mark.parametrize("dispatch", [{"expires": 1.5}], indirect=True)
def test_expiry_during_control_probe_is_rechecked_after_return(dispatch, monkeypatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    original = driver._probe

    def probe(now):
        window = original(now)
        source.set(1.5)
        return window

    monkeypatch.setattr(driver, "_probe", probe)
    with pytest.raises(DispatchBlocked):
        driver.dispatch("decide", snapshots(at(1)))
    assert driver.status()["fenced"]
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []


def test_clock_factory_allows_advancing_wall_clock_without_stale_cycle(dispatch, monkeypatch):
    _, driver, source, _ = dispatch
    original = source.wall
    counter = 0
    guard = Lock()

    def advancing():
        nonlocal counter
        with guard:
            counter += 1
            return original() + timedelta(microseconds=counter)

    monkeypatch.setattr(driver._clock, "wall", advancing)
    ready(dispatch)
    result = driver.decide(snapshots)
    assert result[0].submission is not None
    assert result[0].candidate.timestamp > at(1)


def test_thread_bound_lease_and_clock_cannot_be_used_by_caller(dispatch):
    from governance.config.paper_session import SessionOwnershipError

    rig, driver, _, _ = dispatch
    with pytest.raises(DispatchBlocked, match="NO_RISK_DISPATCH_SAMPLE"):
        driver._session.process(frame())
    with pytest.raises(SessionOwnershipError):
        PaperSessionLease.acquire(rig.ledger, driver._identity)


def test_cancellation_failure_is_not_confirmation(dispatch, monkeypatch):
    from simulation.paper_settlement import SettlementError

    rig, driver, _, _ = dispatch
    ready(dispatch)
    driver.dispatch("decide", snapshots(at(1)))

    def fail():
        raise SettlementError("synthetic cancellation failure")

    monkeypatch.setattr(driver._session, "cancel_all", fail)
    rig.append("STOP", {"reason": "synthetic cancellation failure stop"})
    driver.pulse()
    assert driver.status()["fenced"]
    assert not driver.status()["cancellation_confirmed"]
    assert driver.status()["cancellation_error"] == "SettlementError"
    with pytest.raises(DispatchBlocked):
        driver.dispatch("execute_quote", "RELIANCE")


def test_concurrent_calls_cannot_queue_another_risk_action(dispatch, monkeypatch):
    _, driver, _, components = dispatch
    ready(dispatch)
    entered, release = Event(), Event()
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        entered.set()
        assert release.wait(4)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    thread, done, box = run_async(driver, "decide", snapshots(at(1)))
    try:
        assert entered.wait(2)
        with pytest.raises(DispatchBlocked, match="CONCURRENT_DISPATCH"):
            driver.dispatch("execute_quote", "RELIANCE")
    finally:
        release.set()
    assert done.wait(3)
    thread.join()
    assert "error" not in box


def test_overdue_watchdog_blocks_even_when_still_alive(dispatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    driver._pulse_lock.acquire()
    try:
        with source.lock:
            source.mono = 4
        with pytest.raises(DispatchBlocked, match="HEARTBEAT_OVERDUE"):
            driver.dispatch("decide", snapshots(at(1)))
    finally:
        driver._pulse_lock.release()
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []


def test_closed_dispatcher_and_used_lease_stay_blocked(dispatch):
    from governance.config.paper_session import SessionRecoveryRequired

    rig, driver, _, _ = dispatch
    identity = driver._identity
    assert driver.close()
    assert not driver.status()["writer_alive"]
    with pytest.raises(DispatchBlocked):
        driver.dispatch("process", frame())
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, identity)


@pytest.mark.parametrize("dispatch", [{"timeout": 1.5}], indirect=True)
def test_close_does_not_steal_stalled_owners_lease(dispatch, monkeypatch):
    _, driver, _, components = dispatch
    ready(dispatch)
    entered, release = Event(), Event()
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        entered.set()
        assert release.wait(6)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    thread, done, box = run_async(driver, "decide", snapshots(at(1)))
    try:
        assert entered.wait(2)
        assert not driver.close()
        assert driver.status()["writer_alive"]
        assert not driver.status()["cancellation_confirmed"]
    finally:
        release.set()
    assert done.wait(3)
    thread.join()
    assert driver.close()
    assert driver.status()["cancellation_confirmed"]
    assert not driver.status()["writer_alive"]


def test_live_time_feed_freshness_is_required_before_submission(dispatch, monkeypatch):
    from simulation.fresh_paper_session import PaperSessionBlocked

    _, driver, source, components = dispatch
    ready(dispatch)
    for second in (2, 3, 4, 4.5):
        source.set(second)
        assert driver.pulse(), driver.status()
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        source.set(5.1)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    with pytest.raises(PaperSessionBlocked, match="QUALITY_NOT_HEALTHY"):
        driver.dispatch("decide", snapshots(at(4.5)))
    assert driver._session._broker._orders == {}


def test_live_time_feed_freshness_is_rechecked_before_booking(dispatch, monkeypatch):
    from simulation.fresh_paper_session import PaperSessionBlocked

    _, driver, source, _ = dispatch
    ready(dispatch)
    driver.dispatch("decide", snapshots(at(1)))
    source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    assert driver.pulse(), driver.status()
    for second in (3, 4, 4.5):
        source.set(second)
        assert driver.pulse(), driver.status()
    model = driver._session._broker._neutral
    original = model.legacy_estimate

    def estimate(*args, **kwargs):
        result = original(*args, **kwargs)
        source.set(5.1)
        return result

    monkeypatch.setattr(model, "legacy_estimate", estimate)
    with pytest.raises(PaperSessionBlocked, match="QUALITY_NOT_HEALTHY"):
        driver.dispatch("execute_quote", "RELIANCE")
    assert driver._session._broker._qty == {}
    assert not driver.status()["cancellation_confirmed"]


@pytest.mark.parametrize("dispatch", [{"timeout": 1.5}], indirect=True)
def test_slow_control_probe_cannot_resume_after_caller_timeout(dispatch, monkeypatch):
    _, driver, _, _ = dispatch
    ready(dispatch)
    entered, release = Event(), Event()
    original = driver._probe

    def probe(now):
        if current_thread().name == "paper-owner":
            entered.set()
            assert release.wait(5)
        return original(now)

    monkeypatch.setattr(driver, "_probe", probe)
    thread, done, box = run_async(driver, "decide", snapshots(at(1)))
    try:
        assert entered.wait(2)
        assert done.wait(2)
        assert isinstance(box["error"], DispatchBlocked)
        assert box["error"].outcome_may_exist
    finally:
        release.set()
    thread.join(2)
    driver.pulse()
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []
    assert driver.status()["cancellation_confirmed"]


def test_watchdog_action_budget_is_not_renewed_by_regular_heartbeats(dispatch, monkeypatch):
    _, driver, source, components = dispatch
    ready(dispatch)
    entered, release = Event(), Event()
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        entered.set()
        assert release.wait(4)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    thread, done, box = run_async(driver, "decide", snapshots(at(1)))
    try:
        assert entered.wait(2)
        source.set(2)
        assert driver.pulse()
        source.set(3)
        assert not driver.pulse()
        assert driver.status()["reason"] == "ACTION_TIMEOUT"
        assert not driver.status()["cancellation_confirmed"]
    finally:
        release.set()
    assert done.wait(3)
    thread.join()
    driver.pulse()
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []
    assert driver.status()["cancellation_confirmed"]
