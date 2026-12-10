"""Operator preflight and signed limits; synthetic roots and TEST-ONLY keys only."""

from dataclasses import replace
from datetime import timedelta
from itertools import count
from pathlib import Path
from time import monotonic
from types import SimpleNamespace

import pytest

from governance.config.paper_account import AccountLedgerPolicy, AccountLedgerStore
from governance.config.paper_session import PaperSessionLease
from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
from markets.lane import MarketLane
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.paper_journal import PaperExecutionJournal
from simulation.paper_account_recovery import inspect_account_session
from simulation.paper_dispatcher import DispatchBlocked, PaperDispatcher, dispatcher_policy
from simulation.paper_features import CapturedFeaturePolicy
from simulation.paper_operating_limits import OperatingLimitError, operating_policy
from simulation.paper_preflight import assess_operator_preflight, write_preflight_report
from simulation.paper_startup import bind_paper_configuration
from simulation.paper_supervision import launch_supervisor, supervisor_policy
from tests.remediation.test_paper_account_binding import signed
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_dispatcher import TimeSource
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.remediation.test_paper_feed_recovery import quality_policy
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13.helpers import obs
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._pipeline_helpers import risk_config, sizing_config


@pytest.fixture
def setup(tmp_path, operator_key):
    cleanups = []
    ids = count()

    def build(**overrides):
        root = tmp_path / str(next(ids))
        rig = JournalRig(root / "controls", operator_key)
        rig.config = replace(
            rig.config, initial_cash_inr=overrides.pop("initial_cash", rig.config.initial_cash_inr)
        )
        rig.scope["expires_at"] = overrides.pop("expires_at", rig.scope["expires_at"])
        intraday = overrides.pop("intraday_policy", None)
        if intraday is not None:
            from shared.costs import TradeType

            rig.config = replace(rig.config, trade_type=TradeType.INTRADAY)
        rig.ledger.mkdir(mode=0o700)
        registry, monitor = root / "accounts", root / "monitor"
        registry.mkdir(mode=0o700)
        monitor.mkdir(mode=0o700)
        limits = operating_policy(
            {
                "ledger": rig.ledger,
                "controls": rig.store.root,
                "account": registry,
                "monitor": monitor,
            },
            max_duration=overrides.pop("max_duration", timedelta(seconds=30)),
            max_actions=overrides.pop("max_actions", 10),
            max_stop_latency=overrides.pop("max_stop_latency", timedelta(seconds=2)),
            reserve_records=overrides.pop("reserve_records", 4),
            reserve_bytes=overrides.pop("reserve_bytes", 1024),
            min_free_bytes=overrides.pop("min_free_bytes", 1024 * 1024),
        )
        action_timeout = overrides.pop("action_timeout", timedelta(seconds=3))
        features = overrides.pop(
            "feature_policy", CapturedFeaturePolicy("context", timedelta(seconds=5), 128)
        )
        strategy = overrides.pop("strategy", Tier1EqualWeightBuyHold())
        mapper = overrides.pop("mapper", BoundMapper())
        quality = overrides.pop("quality_policy", quality_policy())
        max_silence = overrides.pop("max_silence", timedelta(seconds=10))
        assert not overrides
        account = AccountLedgerPolicy(
            registry, rig.ledger, rig.config.label, "test-operator", operator_key[1]
        )
        supervised = supervisor_policy(
            monitor,
            progress_timeout=timedelta(seconds=3),
            response_timeout=timedelta(seconds=0.4),
            max_checks=10000,
            channel_id="test-preflight",
        )
        components = dict(
            strategy=strategy,
            risk_config=risk_config(
                permitted_account_scope=rig.config.label, max_position_fraction="1"
            ),
            sizing_config=sizing_config(),
            mapper=mapper,
            quality_policy=quality,
            max_silence=max_silence,
            account_policy=account,
            feature_policy=features,
            dispatch_policy=dispatcher_policy(
                action_timeout,
                timedelta(seconds=0.05),
                supervision_policy=supervised,
                operating_policy=limits,
                intraday_policy=intraday,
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
        value = SimpleNamespace(
            rig=rig,
            store=store,
            minimum=minimum,
            identity=identity,
            components=components,
            limits=limits,
            supervised=supervised,
            source=TimeSource(),
            drivers=[],
            monitors=[],
        )
        cleanups.append(value)
        return value

    yield build
    for value in reversed(cleanups):
        for driver in value.drivers:
            driver.close()
        for monitor in value.monitors:
            monitor.close()
            monitor.process.wait(timeout=3)
        value.rig.close()


def assess(value, **changes):
    args = dict(
        authority=value.rig.authority(),
        account_minimum_head=value.minimum,
        clock=value.source.wall,
        **value.components,
    )
    args.update(changes)
    return assess_operator_preflight(
        value.rig.ledger, value.identity, value.rig.config, value.rig.model(), **args
    )


def start(value, **changes):
    monitor = launch_supervisor(value.identity, value.supervised)
    value.monitors.append(monitor)
    args = dict(
        authority=value.rig.authority(),
        root=value.rig.ledger,
        identity=value.identity,
        utc_clock=value.source.wall,
        monotonic_clock=value.source.monotonic,
        action_timeout=timedelta(
            microseconds=value.components["dispatch_policy"]["action_timeout_us"]
        ),
        heartbeat_interval=timedelta(seconds=0.05),
        supervision=monitor.channel,
        operating_policy=value.limits,
        intraday_policy=value.components["dispatch_policy"].get("intraday"),
        account_minimum_head=value.minimum,
        **value.components,
    )
    args.update(changes)
    driver = PaperDispatcher(value.rig.config, value.rig.model(), **args)
    value.drivers.append(driver)
    return driver


def all_bytes(value):
    return {str(p): p.read_bytes() for p in value.rig.store.root.parent.rglob("*") if p.is_file()}


def test_preflight_is_read_only_and_never_grants_execution(setup, tmp_path):
    value = setup()
    before = all_bytes(value)
    result = assess(value)
    assert result.local_checks_passed, result
    assert result.blocking_reasons == ()
    assert not result.execution_allowed
    assert not result.operating_lane_qualified
    assert all_bytes(value) == before
    output = tmp_path / "preflight.json"
    write_preflight_report(result, output)
    with pytest.raises(FileExistsError):
        write_preflight_report(result, output)
    assert all_bytes(value) == before


@pytest.mark.parametrize("action", ["STOP", "REVOKE"])
def test_current_denial_blocks_preflight_without_claiming_account(setup, action):
    value = setup()
    payload = {"reason": "TEST-ONLY preflight refusal"}
    if action == "REVOKE":
        payload["authorization_id"] = "grant-1"
    value.rig.append(action, payload)
    before = all_bytes(value)
    assert not assess(value).local_checks_passed
    assert all_bytes(value) == before


def test_actual_configuration_change_blocks_preflight(setup):
    value = setup()
    result = assess(
        value, sizing_config=replace(value.components["sizing_config"], cash_buffer="0.02")
    )
    assert not result.local_checks_passed


def test_used_account_is_never_turned_into_a_first_start(setup):
    value = setup()
    driver = start(value)
    assert driver.close()
    before = all_bytes(value)
    assert not assess(value).local_checks_passed
    assert all_bytes(value) == before


@pytest.mark.parametrize("role", ["ledger", "controls", "account", "monitor"])
def test_writable_by_other_users_root_is_refused(setup, role):
    value = setup()
    path = Path(value.limits["roots"][role]["path"])
    path.chmod(0o777)
    assert not assess(value).local_checks_passed
    with pytest.raises((OperatingLimitError, DispatchBlocked)):
        start(value)


def test_changed_root_inode_is_refused(setup):
    value = setup()
    original = Path(value.limits["roots"]["monitor"]["path"])
    original.rename(original.with_name("old-monitor"))
    original.mkdir(mode=0o700)
    assert not assess(value).local_checks_passed


def test_journal_symlink_is_refused_without_following_it(setup):
    value = setup()
    path = value.rig.ledger / "paper-execution.json"
    other = path.with_name("original.json")
    path.rename(other)
    path.symlink_to(other)
    assert not assess(value).local_checks_passed


def test_invalid_operating_bounds_refuse_before_use(setup):
    for changes in (
        {"max_actions": True},
        {"max_duration": timedelta(0)},
        {"reserve_records": 0},
        {"reserve_bytes": -1},
        {"min_free_bytes": 0},
    ):
        with pytest.raises((ValueError, OperatingLimitError)):
            setup(**changes)


def test_action_budget_refuses_next_action_and_keeps_complete_accounting(setup):
    value = setup(max_actions=2)
    driver = start(value)
    observation = obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0))
    driver.dispatch("assess", observation)
    driver.dispatch("assess", observation)
    with pytest.raises((OperatingLimitError, DispatchBlocked)):
        driver.dispatch("assess", observation)
    assert driver.close()
    result = inspect_account_session(
        value.rig.ledger,
        value.identity,
        value.rig.config,
        value.rig.model(),
        authority=value.rig.authority(),
        account_minimum_head=driver.status()["account_head"],
        requests={},
        **value.components,
    )
    assert not result.execution_reopen_allowed
    assert driver.status()["operating_actions_started"] == 2
    assert driver.status()["cancellation_confirmed"]


def test_os_duration_expires_without_source_clock_or_new_dispatch(setup):
    value = setup(max_duration=timedelta(seconds=0.8))
    driver = start(value)
    deadline = monotonic() + 3
    while not driver.status()["fenced"] and monotonic() < deadline:
        driver._fenced.wait(0.02)
    assert driver.status()["fenced"]
    assert driver.status()["reason"] == "SESSION_DURATION_EXCEEDED"
    assert driver.close()
    assert driver.status()["cancellation_confirmed"]


def test_low_free_space_refuses_before_account_claim(setup, monkeypatch):
    value = setup()
    from simulation import paper_operating_limits as module

    monkeypatch.setattr(module.os, "statvfs", lambda _: SimpleNamespace(f_bavail=0, f_frsize=4096))
    before = all_bytes(value)
    assert not assess(value).local_checks_passed
    with pytest.raises((OperatingLimitError, DispatchBlocked)):
        start(value)
    assert value.store._read(value.minimum)[2] == "UNUSED"
    # Monitor launch may create its own public START/terminal receipt, never financial evidence.
    for p, raw in before.items():
        assert Path(p).read_bytes() == raw


def test_strict_first_start_partial_fill_stop_and_fresh_process_inspection(setup, tmp_path):
    import json

    from tests.remediation.test_paper_account_binding import bundle, child
    from tests.remediation.test_paper_dispatcher import ready
    from tests.remediation.test_paper_feed_recovery import frame

    value = setup(max_actions=20)
    report = assess(value)
    assert report.local_checks_passed
    write_preflight_report(report, tmp_path / "first-start-preflight.json")
    driver = start(value)
    ready((value.rig, driver, value.source, value.components))
    row = driver.decide_captured()[0]
    request = row.sizing.order_request
    value.source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    fills = driver.dispatch("execute_quote", "RELIANCE").fills
    assert fills
    assert driver.dispatch("execute_quote", "RELIANCE").fills == ()
    from risk_execution.broker.adapters.paper_internal import InternalPaperBroker

    before_financial = InternalPaperBroker.ledger_snapshot(driver._session._broker)
    before_fills = tuple(driver._session._broker.paper_fills)
    requested = monotonic()
    value.rig.append("STOP", {"reason": "TEST-ONLY first-session preflight acceptance"})
    deadline = requested + 2
    while not driver.status()["cancellation_confirmed"] and monotonic() < deadline:
        from threading import Event

        Event().wait(0.01)
    assert driver.status()["cancellation_confirmed"]
    assert driver.status()["cancellation_within_budget"]
    stop_elapsed = monotonic() - requested
    assert stop_elapsed < 2
    with pytest.raises(DispatchBlocked):
        driver.decide_captured()
    assert driver.close()
    assert InternalPaperBroker.ledger_snapshot(driver._session._broker) == before_financial
    assert tuple(driver._session._broker.paper_fills) == before_fills
    bound = (
        value.rig,
        value.store,
        value.source,
        value.components,
        value.identity,
        value.minimum,
        None,
    )
    path = bundle(
        bound, tmp_path / "public-TEST-ONLY-context.pkl", driver=driver, requests=[request]
    )
    before = all_bytes(value)
    result = child(
        path,
        "from simulation.paper_account_recovery import inspect_account_session\n"
        "v=inspect_account_session(a['root'],a['identity'],a['config'],a['model'],\n"
        " authority=a['authority'],account_minimum_head=a['minimum'],\n"
        " requests=a['requests'],**a['components'])\n"
        "print(v.execution_reopen_allowed)\n",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "False"
    assert all_bytes(value) == before
    risk = json.loads((value.rig.ledger / "paper-risk-memory.json").read_bytes())
    receipts = [
        e["payload"]["operating"]
        for r in risk["records"]
        if r["body"]["kind"] == "EFFECT"
        for e in r["body"]["payload"]["events"]
        if e["kind"] == "DISPATCH"
    ]
    assert len({r["started_system_monotonic"] for r in receipts}) == 1
    assert max(r["action_index"] for r in receipts) == driver.status()["operating_actions_started"]
    (tmp_path / "first-session-evidence.json").write_text(
        json.dumps(
            {
                "evidence_class": "SYNTHETIC_ENGINEERING",
                "operating_lane_qualified": False,
                "local_preflight_passed": True,
                "partial_fill_exercised": True,
                "duplicate_financial_effects": 0,
                "stop_financial_state_unchanged": True,
                "stop_request_to_observed_cancellation_seconds": stop_elapsed,
                "status_after_close": driver.status(),
                "fresh_process_inspection": "READ_ONLY_COMPLETE",
                "raw_bytes_unchanged_by_inspection": True,
                "used_session_reopen_allowed": False,
            },
            default=lambda value: {"sequence": value.sequence, "digest": value.digest},
            indent=2,
        )
        + "\n"
    )


def test_omitted_runtime_limits_cannot_reuse_the_signed_configuration(setup):
    value = setup()
    with pytest.raises(ValueError, match="dispatch policy differs"):
        start(value, operating_policy=None)
    assert value.store._read(value.minimum)[2] == "UNUSED"


def test_direct_composition_requires_the_actual_budget_clock(setup):
    from simulation.paper_operating_limits import require_operating_clock

    value = setup()
    with pytest.raises(OperatingLimitError, match="OPERATING_CLOCK_CAPABILITY_REQUIRED"):
        require_operating_clock(value.components["dispatch_policy"], value.source.wall)


def test_runtime_headroom_refusal_precedes_a_new_risk_intent(setup, monkeypatch):
    value = setup()
    driver = start(value)
    before = driver.status()["operating_actions_started"]

    def exhausted():
        raise OperatingLimitError("JOURNAL_HEADROOM_EXHAUSTED")

    monkeypatch.setattr(driver._budget, "resources", exhausted)
    with pytest.raises(OperatingLimitError, match="JOURNAL_HEADROOM_EXHAUSTED"):
        driver.dispatch("assess", obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0)))
    assert driver.status()["operating_actions_started"] == before
    assert driver.close()
    result = inspect_account_session(
        value.rig.ledger,
        value.identity,
        value.rig.config,
        value.rig.model(),
        authority=value.rig.authority(),
        account_minimum_head=driver.status()["account_head"],
        requests={},
        **value.components,
    )
    assert not result.execution_reopen_allowed


def test_headroom_loss_after_commit_retains_possible_outcome_and_incomplete_evidence(
    setup, monkeypatch
):
    value = setup()
    driver = start(value)
    original = driver._budget.resources
    calls = []

    def exhausted_after_commit():
        calls.append(1)
        if len(calls) == 2:
            raise OperatingLimitError("JOURNAL_HEADROOM_EXHAUSTED")
        return original()

    monkeypatch.setattr(driver._budget, "resources", exhausted_after_commit)
    with pytest.raises(DispatchBlocked) as error:
        driver.dispatch("assess", obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0)))
    assert error.value.outcome_may_exist
    assert driver.close()
    assert driver.status()["fenced"]
    assert not driver.status()["risk_evidence_complete"]


def test_late_cancellation_is_confirmed_but_never_reported_within_budget(setup):
    value = setup(max_stop_latency=timedelta(microseconds=1))
    driver = start(value)
    assert driver.close()
    status = driver.status()
    assert status["cancellation_confirmed"]
    assert not status["cancellation_within_budget"]
    assert status["cancellation_error"] == "STOP_LATENCY_EXCEEDED"


def test_authority_expiry_during_preflight_is_refused(setup):
    value = setup()
    times = iter([at(0), at(100)])
    result = assess(value, clock=lambda: next(times))
    assert not result.local_checks_passed


def test_retained_account_minimum_is_required_and_not_repaired(setup):
    from governance.config.paper_account import AccountHead

    value = setup()
    before = all_bytes(value)
    result = assess(value, account_minimum_head=AccountHead(0, "f" * 64))
    assert not result.local_checks_passed
    assert all_bytes(value) == before


def test_signed_but_unsupported_dispatch_policy_cannot_pass_preflight(setup, monkeypatch):
    import tests.remediation.test_paper_operator_preflight as module

    original = module.dispatcher_policy

    def unsupported(*args, **kwargs):
        return {**original(*args, **kwargs), "policy": "unsupported-policy"}

    monkeypatch.setattr(module, "dispatcher_policy", unsupported)
    value = setup()
    assert assess(value).blocking_reasons == ("DISPATCH_POLICY_MISMATCH",)


def test_operating_limit_change_invalidates_the_existing_grant(setup):
    value = setup()
    policy = {**value.limits, "max_actions": value.limits["max_actions"] + 1}
    dispatch = dispatcher_policy(
        timedelta(seconds=3),
        timedelta(seconds=0.05),
        supervision_policy=value.supervised,
        operating_policy=policy,
    )
    assert not assess(value, dispatch_policy=dispatch).local_checks_passed


def test_preflight_does_not_wait_on_another_account_owner(setup):
    value = setup()
    with value.store.acquire(value.minimum):
        before = all_bytes(value)
        assert not assess(value).local_checks_passed
        assert all_bytes(value) == before


def test_initial_journal_reserve_cannot_exceed_actual_capacity(setup):
    value = setup(reserve_records=511)
    assert not assess(value).local_checks_passed


def test_owner_rechecks_session_duration_after_slow_permission_io_without_watchdog(setup):
    from threading import Event

    from simulation.paper_dispatch_clock import _SampledClock
    from simulation.paper_operating_limits import OperatingBudget

    value = setup(max_duration=timedelta(seconds=0.05))
    failures = []

    def slow_check(*_):
        Event().wait(0.08)

    clock = _SampledClock(
        value.source.wall, value.source.monotonic, 1, slow_check, failures.append, lambda: False
    )
    budget = OperatingBudget(value.limits, {}, None)
    budget.claim(clock)
    clock.operating_budget = budget
    with clock.sample():
        with pytest.raises(OperatingLimitError, match="SESSION_DURATION_EXCEEDED"):
            clock.check_dispatch()
    assert failures == ["SESSION_DURATION_EXCEEDED"]


def test_busy_control_writer_is_a_prompt_read_only_refusal(setup):
    import fcntl

    value = setup()
    before = all_bytes(value)
    with value.rig.store.lock_path.open("rb") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        started = monotonic()
        result = assess(value)
        assert monotonic() - started < 1
    assert result.blocking_reasons == ("CONTROL_BUSY_OR_UNAVAILABLE",)
    assert all_bytes(value) == before


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "boolean_index",
        "skipped_index",
        "nonfinite_start",
        "future_start",
        "expired_duration",
        "changed_start",
        "extra_field",
    ],
)
def test_rechained_operating_receipts_refuse_invalid_budget_evidence(setup, mutation):
    from simulation.paper_risk_journal import RiskMemoryError
    from tests.remediation.test_paper_risk_memory import (
        completed,
        genesis,
        journal,
        recover,
        rewrite,
    )

    value = setup()
    driver = start(value)
    dispatch = value.rig, driver, value.source, value.components
    receipt, requests = completed(dispatch)
    assert not recover(dispatch, receipt, requests).execution_reopen_allowed
    path, document = journal(dispatch)
    checks = [
        e["payload"]
        for row in document["records"][1::2]
        for e in row["body"]["payload"]["events"]
        if e["kind"] == "DISPATCH"
    ]
    first = checks[0]["operating"]
    if mutation == "missing":
        del checks[0]["operating"]
    elif mutation == "boolean_index":
        first["action_index"] = True
    elif mutation == "skipped_index":
        first["action_index"] += 1
    elif mutation == "nonfinite_start":
        first["started_system_monotonic"] = "nan"
    elif mutation == "future_start":
        first["started_system_monotonic"] = (
            float.fromhex(checks[0]["sample_system_monotonic"]) + 1
        ).hex()
    elif mutation == "expired_duration":
        first["started_system_monotonic"] = (
            float.fromhex(checks[0]["sample_system_monotonic"]) - 100
        ).hex()
    elif mutation == "changed_start":
        checks[1]["operating"]["started_system_monotonic"] = (
            float.fromhex(first["started_system_monotonic"]) - 0.01
        ).hex()
    else:
        first["extra"] = True
    rewrite(path, document)
    with pytest.raises(RiskMemoryError):
        recover(dispatch, genesis(receipt, document), requests)


def test_bootstrap_timeout_never_later_claims_the_fresh_account(setup, monkeypatch):
    from contextlib import contextmanager
    from threading import Event

    from simulation import paper_dispatcher as module

    value = setup()
    release, entered = Event(), Event()
    instances = []
    original_guard, original_work = module.fresh_paper_evidence, module.PaperDispatcher._work

    @contextmanager
    def delayed_guard(*args):
        with original_guard(*args) as fresh:
            entered.set()
            release.wait(timeout=4)
            yield fresh

    def capture(instance):
        instances.append(instance)
        return original_work(instance)

    monkeypatch.setattr(module, "fresh_paper_evidence", delayed_guard)
    monkeypatch.setattr(module.PaperDispatcher, "_work", capture)
    try:
        with pytest.raises(DispatchBlocked, match="BOOTSTRAP_TIMEOUT"):
            start(value)
        assert entered.is_set()
    finally:
        release.set()
        if instances:
            instances[0]._worker.join(timeout=3)
    assert not instances[0]._worker.is_alive()
    assert value.store._read(value.minimum)[2] == "UNUSED"
    with PaperSessionLease.recovery_guard(value.rig.ledger, value.identity) as marker:
        assert marker["phase"] == "FRESH"
