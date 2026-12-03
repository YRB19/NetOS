"""Synthetic fresh-session composition; no operator or provider qualification."""

from datetime import timedelta
from types import MappingProxyType

import pytest

from data.features.universe import make_permitted_universe
from domain.models.feature_snapshot import FeatureSnapshot
from governance.config.paper_session import PaperSessionLease
from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
from markets.lane import MarketLane
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.paper_journal import PaperExecutionJournal
from simulation.fresh_paper_session import FreshPaperSession, PaperSessionBlocked
from simulation.paper_startup import bind_paper_configuration
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.remediation.test_paper_feed_recovery import frame, quality_policy
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13.helpers import obs
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._pipeline_helpers import risk_config, sizing_config


@pytest.fixture
def fresh(tmp_path, operator_key, request):
    rig = JournalRig(tmp_path / "controls", operator_key)
    overrides = {"max_position_fraction": "1", **getattr(request, "param", {})}
    components = dict(
        strategy=overrides.pop("strategy", Tier1EqualWeightBuyHold()),
        risk_config=risk_config(permitted_account_scope=rig.config.label, **overrides),
        sizing_config=sizing_config(),
        mapper=BoundMapper(),
        quality_policy=quality_policy(),
        max_silence=timedelta(seconds=10),
    )
    bound = bind_paper_configuration(rig.config, rig.model(), **components)
    rig.hashes = bound.hashes
    rig.scope["configuration_hashes"] = {**bound.hashes, "broker": bound.broker_hash}
    rig.append("AUTHORIZE", rig.scope)
    authority = rig.authority()
    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), authority)
    PaperSessionLease.initialize(rig.ledger, identity)
    PaperExecutionJournal.initialize(rig.ledger, identity)
    lease = PaperSessionLease.acquire(rig.ledger, identity)
    rig.leases.append(lease)
    session = FreshPaperSession(
        rig.config,
        rig.model(),
        authority=authority,
        lease=lease,
        clock=lambda: rig.now,
        **components,
    )
    yield rig, session, components
    rig.close()


def ready(fresh):
    rig, session, _ = fresh
    session.assess(obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0)))
    rig.now = at(1)
    session.process(frame())


def snapshots(now):
    return [
        FeatureSnapshot(
            "RELIANCE",
            now,
            MappingProxyType({}),
            "synthetic",
            universe_version=make_permitted_universe(["RELIANCE"], now).version,
            is_permitted=True,
            reference_price=100,
        )
    ]


def test_actual_strategy_risk_sizing_and_feed_settle_once(fresh):
    rig, session, _ = fresh
    ready(fresh)
    result = session.decide(snapshots(rig.now))
    assert len(result) == 1
    assert result[0].risk.final_verdict.value == "APPROVE", result[0].risk.reasons
    assert result[0].sizing.order_request.quantity <= 100
    rig.now = at(2)
    session.process(frame(2, seq=2, event=2, book=2))
    fills = session.execute_quote("RELIANCE").fills
    assert len(fills) == 1
    assert fills[0].fill.quantity == 4
    assert session.execute_quote("RELIANCE").fills == ()
    assert session.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 4


def test_current_stop_between_cycle_and_quote_blocks_new_effects(fresh):
    rig, session, _ = fresh
    ready(fresh)
    session.decide(snapshots(rig.now))
    rig.append("STOP", {"reason": "synthetic stop"})
    with pytest.raises(PaperSessionBlocked, match="AUTHORITY_DENIED"):
        session.execute_quote("RELIANCE")
    session.reconcile()
    assert session.snapshot()["portfolio"]["body"]["holdings"] == {}


class RepeatStrategy(Tier1EqualWeightBuyHold):
    """TEST-ONLY repeatable BUY producer for pending/rate contracts."""

    def generate_candidate_trades(self, snapshots, universe, previous_universe):
        return super().generate_candidate_trades(snapshots, universe, None)


@pytest.mark.parametrize("role", ["strategy", "risk", "sizing", "mapper", "quality", "silence"])
def test_changed_actual_artifact_blocks_submission(fresh, role):
    from dataclasses import replace

    from intelligence.baseline.tier2_momentum import Tier2Momentum12_1, Tier2MomentumConfig

    rig, session, components = fresh
    ready(fresh)
    changes = {
        "strategy": ("strategy", Tier2Momentum12_1(Tier2MomentumConfig(0.3))),
        "risk": ("risk_config", replace(components["risk_config"], max_drawdown_fraction="0.2")),
        "sizing": ("sizing_config", replace(components["sizing_config"], cash_buffer="0.02")),
        "mapper": ("mapper", BoundMapper(1)),
        "quality": (
            "quality_policy",
            replace(components["quality_policy"], max_staleness=timedelta(seconds=6)),
        ),
        "silence": ("max_silence", timedelta(seconds=11)),
    }
    name, value = changes[role]
    session._components[name] = value
    with pytest.raises(PaperSessionBlocked, match="CONFIGURATION_CHANGED"):
        session.decide(snapshots(rig.now))
    assert not session.snapshot()["lifecycle"]["body"]["records"]


@pytest.mark.parametrize("command", ["STOP", "REVOKE", "expiry"])
@pytest.mark.parametrize("action", ["decide", "execute_quote", "process", "assess"])
def test_every_entry_checks_current_controls(fresh, command, action):
    rig, session, _ = fresh
    ready(fresh)
    if command == "expiry":
        rig.now = at(100)
    else:
        payload = {"reason": "synthetic operator denial"}
        if command == "REVOKE":
            payload["authorization_id"] = "grant-1"
        rig.append(command, payload)
    call = {
        "decide": lambda: session.decide(snapshots(rig.now)),
        "execute_quote": lambda: session.execute_quote("RELIANCE"),
        "process": lambda: session.process(frame()),
        "assess": lambda: session.assess(obs(MarketLane.IN_EQUITIES, "RELIANCE", t=rig.now)),
    }[action]
    with pytest.raises(PaperSessionBlocked, match="AUTHORITY_DENIED"):
        call()
    assert not session.snapshot()["lifecycle"]["body"]["records"]


def test_strategy_cannot_hide_stop_during_generation(fresh, monkeypatch):
    rig, session, components = fresh
    ready(fresh)
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        rig.append("STOP", {"reason": "synthetic mid-strategy stop"})
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    with pytest.raises(PaperSessionBlocked, match="AUTHORITY_DENIED"):
        session.decide(snapshots(rig.now))
    assert not session.snapshot()["lifecycle"]["body"]["records"]


def test_mutation_during_strategy_is_detected_before_submit(fresh, monkeypatch):
    rig, session, components = fresh
    ready(fresh)
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        components["mapper"].shift = 1
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    with pytest.raises(PaperSessionBlocked, match="CONFIGURATION_CHANGED"):
        session.decide(snapshots(rig.now))
    assert not session.snapshot()["lifecycle"]["body"]["records"]


def test_clock_change_during_strategy_refuses_stale_cycle(fresh, monkeypatch):
    rig, session, components = fresh
    ready(fresh)
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        rig.now = at(2)
        return original(*args)

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    with pytest.raises(PaperSessionBlocked, match="STALE_CYCLE"):
        session.decide(snapshots(at(1)))


@pytest.mark.parametrize("invalid", ["stale", "future", "duplicate", "universe", "empty"])
def test_snapshot_contract_refuses_unsafe_cycle(fresh, invalid):
    from dataclasses import replace

    rig, session, _ = fresh
    ready(fresh)
    values = snapshots(rig.now)
    if invalid == "stale":
        values = snapshots(at(0))
    if invalid == "future":
        values = snapshots(at(2))
    if invalid == "duplicate":
        values = values * 2
    if invalid == "universe":
        values = [replace(values[0], universe_version="wrong")]
    if invalid == "empty":
        values = []
    with pytest.raises(PaperSessionBlocked, match="INVALID_CYCLE_SNAPSHOTS"):
        session.decide(values)


def test_risk_veto_never_reaches_sizing_or_submission(fresh, monkeypatch):
    import simulation.fresh_paper_session as module

    rig, session, _ = fresh
    ready(fresh)
    session._drawdown_latched = True
    monkeypatch.setattr(module, "size_order", lambda *args: pytest.fail("sizing called after veto"))
    result = session.decide(snapshots(rig.now))
    assert result[0].risk.final_verdict.value == "REJECT"
    assert any("RR-3" in reason for reason in result[0].risk.reasons)
    assert result[0].submission is None
    assert not session.snapshot()["lifecycle"]["body"]["records"]


def test_feature_reference_price_cannot_replace_current_execution_mark(fresh):
    from dataclasses import replace

    rig, session, _ = fresh
    ready(fresh)
    result = session.decide([replace(snapshots(rig.now)[0], reference_price=1)])
    assert result[0].sizing.reference_price == 100
    assert result[0].sizing.quantity == 100


def test_used_session_cannot_be_reopened_with_new_wrapper(fresh):
    from governance.config.paper_session import SessionRecoveryRequired

    rig, session, _ = fresh
    identity = rig.leases[-1].identity
    session.close()
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, identity)


def test_pending_order_can_be_cancelled_after_configuration_denial(fresh):
    rig, session, components = fresh
    ready(fresh)
    order = session.decide(snapshots(rig.now))[0].sizing.order_request
    components["mapper"].shift = 1
    with pytest.raises(PaperSessionBlocked):
        session.execute_quote("RELIANCE")
    session.cancel(order.idempotency_key)
    assert session.snapshot()["portfolio"]["body"]["holdings"] == {}
    assert (
        session._settlement.pending_reservations(
            {}, evaluated_at=rig.now, max_price_age=timedelta(seconds=5)
        ).pending_buy_notional
        == 0
    )


def test_concurrent_entry_is_refused_before_any_effect(fresh):
    _, session, _ = fresh
    session._lock.acquire()
    try:
        with pytest.raises(PaperSessionBlocked, match="CONCURRENT_ACTION"):
            session.process(frame())
    finally:
        session._lock.release()


def test_clock_regression_blocks_action(fresh):
    rig, session, _ = fresh
    ready(fresh)
    rig.now = at(0)
    with pytest.raises(PaperSessionBlocked, match="CLOCK_REGRESSION"):
        session.process(frame())


@pytest.mark.parametrize("fresh", [{"strategy": RepeatStrategy()}], indirect=True)
def test_each_order_recomputes_current_pending_reservations(fresh):
    rig, session, _ = fresh
    ready(fresh)
    first = session.decide(snapshots(rig.now))[0]
    second = session.decide(snapshots(rig.now))[0]
    assert first.sizing.quantity == second.sizing.quantity == 100
    reserved = session._settlement.pending_reservations(
        session._feed.reference_marks({"RELIANCE"}, now=rig.now),
        evaluated_at=rig.now,
        max_price_age=timedelta(seconds=5),
    )
    assert reserved.pending_buy_notional == 20000
    assert reserved.sizing_reservations("RELIANCE")["pending_buy_qty"] == 200


@pytest.mark.parametrize(
    "fresh", [{"strategy": RepeatStrategy(), "max_orders_per_window": 1}], indirect=True
)
def test_order_rate_history_is_derived_from_actual_submissions(fresh):
    rig, session, _ = fresh
    ready(fresh)
    assert session.decide(snapshots(rig.now))[0].submission is not None
    second = session.decide(snapshots(rig.now))[0]
    assert second.submission is None
    assert any("RR-5" in reason for reason in second.risk.reasons)
    assert session.snapshot()["recent_order_timestamps"] == (at(1),)


@pytest.mark.parametrize("fresh", [{"max_drawdown_fraction": "0.00001"}], indirect=True)
def test_observed_drawdown_latches_and_blocks_pending_buy_fills(fresh):
    rig, session, _ = fresh
    ready(fresh)
    session.decide(snapshots(rig.now))
    rig.now = at(2)
    session.process(frame(2, seq=2, event=2, book=2))
    assert session.execute_quote("RELIANCE").fills[0].fill.quantity == 4
    rig.now = at(3)
    session.process(frame(3, seq=3, event=3, book=3, price=1))
    assert session.snapshot()["drawdown_halt_latched"]
    rig.now = at(4)
    session.process(frame(4, seq=4, event=4, book=4, price=100))
    assert session.snapshot()["drawdown_halt_latched"]
    with pytest.raises(PaperSessionBlocked, match="DRAWDOWN_HALT"):
        session.execute_quote("RELIANCE")
    assert session.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 4


def test_replacement_grant_requires_explicit_new_session_boundary(fresh):
    rig, session, _ = fresh
    ready(fresh)
    session.decide(snapshots(rig.now))
    rig.scope = {**rig.scope, "authorization_id": "grant-2", "max_order_quantity": 50}
    rig.append("AUTHORIZE", rig.scope)
    with pytest.raises(PaperSessionBlocked, match="AUTHORITY_DENIED"):
        session.execute_quote("RELIANCE")
    session.reconcile()
    assert session.snapshot()["portfolio"]["body"]["holdings"] == {}


def test_control_and_ledger_locks_span_final_submission(fresh, monkeypatch):
    import fcntl

    rig, session, _ = fresh
    ready(fresh)
    original = session._settlement.submit

    def submit(*args):
        for path in (rig.store.lock_path, rig.leases[-1].lock_path):
            with path.open("rb") as stream:
                with pytest.raises(BlockingIOError):
                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return original(*args)

    monkeypatch.setattr(session._settlement, "submit", submit)
    assert session.decide(snapshots(rig.now))[0].submission is not None


def test_actual_composed_histories_are_read_only_reconstructable(fresh):
    from simulation.paper_startup import assess_paper_startup

    rig, session, components = fresh
    ready(fresh)
    order = session.decide(snapshots(rig.now))[0].sizing.order_request
    rig.now = at(2)
    session.process(frame(2, seq=2, event=2, book=2))
    session.execute_quote("RELIANCE")
    receipt = session.snapshot()
    identity = rig.leases[-1].identity
    session.close()
    arguments = {**components, "mapper": BoundMapper()}
    result = assess_paper_startup(
        rig.ledger,
        identity,
        rig.config,
        rig.model(),
        authority=rig.authority(),
        **arguments,
        broker_minimum_head=receipt["broker_head"],
        settlement_minimum_head=receipt["settlement_head"],
        feed_minimum_head=receipt["feed_head"],
        requests={order.idempotency_key: order},
        clock=lambda: rig.now,
    )
    assert result.reconciled
    assert result.pending_buy_notional == 9600
    assert not result.execution_reopen_allowed


def test_configuration_mutation_in_sizer_cannot_reach_broker(fresh, monkeypatch):
    import simulation.fresh_paper_session as module

    rig, session, components = fresh
    ready(fresh)
    original = module.size_order

    def sizing(*args):
        result = original(*args)
        components["mapper"].shift = 1
        return result

    monkeypatch.setattr(module, "size_order", sizing)
    with pytest.raises(PaperSessionBlocked, match="CONFIGURATION_CHANGED"):
        session.decide(snapshots(rig.now))
    assert not session.snapshot()["lifecycle"]["body"]["records"]


@pytest.mark.parametrize("wrong", ["duplicate", "strategy_id", "empty_stop"])
def test_strategy_output_cannot_bypass_final_boundary(fresh, monkeypatch, wrong):
    from dataclasses import replace

    rig, session, components = fresh
    ready(fresh)
    original = components["strategy"].generate_candidate_trades

    def generate(*args):
        result = original(*args)
        if wrong == "duplicate":
            return result * 2
        if wrong == "strategy_id":
            return [replace(result[0], strategy_version_id="unbound")]
        rig.append("STOP", {"reason": "synthetic empty-cycle stop"})
        return []

    monkeypatch.setattr(components["strategy"], "generate_candidate_trades", generate)
    with pytest.raises(
        PaperSessionBlocked,
        match={
            "duplicate": "INVALID_STRATEGY_RESULT",
            "strategy_id": "STRATEGY_ATTRIBUTION_MISMATCH",
            "empty_stop": "AUTHORITY_DENIED",
        }[wrong],
    ):
        session.decide(snapshots(rig.now))
    assert not session.snapshot()["lifecycle"]["body"]["records"]


def test_missing_feed_evidence_does_not_yield_order(fresh):
    rig, session, _ = fresh
    with pytest.raises(PaperSessionBlocked, match="QUALITY_NOT_HEALTHY"):
        session.decide(snapshots(rig.now))
    assert not session.snapshot()["lifecycle"]["body"]["records"]


def test_closed_session_has_no_execution_entry(fresh):
    _, session, _ = fresh
    session.close()
    with pytest.raises(PaperSessionBlocked, match="SESSION_BLOCKED"):
        session.process(frame())
