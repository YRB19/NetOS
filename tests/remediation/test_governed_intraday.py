"""Synthetic signed intraday closeout through the existing governed public path."""

import json
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import pytest

from data.live.quote import DepthLevel
from domain.models.enums import Action
from governance.config.paper_session import PaperSessionLease
from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.paper_journal import PaperExecutionJournal
from shared.costs import TradeType
from simulation.paper_dispatcher import DispatchBlocked, PaperDispatcher, dispatcher_policy
from simulation.paper_features import CapturedFeaturePolicy
from simulation.paper_intraday import intraday_policy, validate_intraday_policy
from simulation.paper_startup import bind_paper_configuration
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_dispatcher import TimeSource, ready
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.remediation.test_paper_feed_recovery import frame, quality_policy
from tests.remediation.test_paper_operator_preflight import setup as _operator_setup
from tests.remediation.test_paper_risk_memory import recover
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._pipeline_helpers import risk_config, sizing_config

operator_setup = _operator_setup


def schedule(**overrides):
    args = dict(opens_at=at(0), entry_cutoff=at(3), liquidate_at=at(4), flat_by=at(7))
    args.update(overrides)
    return intraday_policy(**args)


class CloseoutMapper(BoundMapper):
    def map_frame(self, item):
        result = super().map_frame(item)
        values = json.loads(item.payload)
        result.quotes[0] = replace(
            result.quotes[0],
            depth=(DepthLevel(values.get("bid_qty", 4), values.get("bid", 100), 4, 100),),
        )
        return result


@pytest.fixture
def setup(tmp_path, operator_key):
    created = []

    def build(**overrides):
        rig = JournalRig(tmp_path / str(len(created)) / "controls", operator_key)
        rig.config = replace(rig.config, trade_type=overrides.pop("trade_type", TradeType.INTRADAY))
        source = TimeSource()
        policy = overrides.pop("policy", schedule())
        components = dict(
            strategy=Tier1EqualWeightBuyHold(),
            risk_config=risk_config(
                permitted_account_scope=rig.config.label,
                max_position_fraction="1",
                **overrides.pop("risk", {}),
            ),
            sizing_config=sizing_config(),
            mapper=CloseoutMapper(),
            quality_policy=quality_policy(),
            max_silence=timedelta(seconds=10),
            feature_policy=CapturedFeaturePolicy("context", timedelta(seconds=5), 128),
            dispatch_policy=dispatcher_policy(
                timedelta(seconds=10), timedelta(seconds=0.05), intraday_policy=policy
            ),
        )
        bound = bind_paper_configuration(rig.config, rig.model(), **components)
        rig.hashes = bound.hashes
        rig.scope["configuration_hashes"] = {**bound.hashes, "broker": bound.broker_hash}
        rig.append("AUTHORIZE", rig.scope)
        identity = DurablePaperBroker.session_identity(rig.config, rig.model(), rig.authority())
        PaperSessionLease.initialize(rig.ledger, identity)
        PaperExecutionJournal.initialize(rig.ledger, identity)
        value = SimpleNamespace(
            rig=rig, source=source, components=components, policy=policy, driver=None
        )
        created.append(value)
        if not overrides.pop("start", True):
            assert not overrides
            return value
        assert not overrides
        value.driver = PaperDispatcher(
            rig.config,
            rig.model(),
            authority=rig.authority(),
            root=rig.ledger,
            identity=identity,
            utc_clock=source.wall,
            monotonic_clock=source.monotonic,
            action_timeout=timedelta(seconds=10),
            heartbeat_interval=timedelta(seconds=0.05),
            intraday_policy=policy,
            **components,
        )
        return value

    yield build
    for value in created:
        if value.driver is not None:
            value.driver.close()
        value.rig.close()


def value_tuple(value):
    return value.rig, value.driver, value.source, value.components


def entered(value):
    ready(value_tuple(value))
    entry = value.driver.decide_captured()[0]
    value.source.set(2)
    value.driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    assert value.driver.dispatch("execute_quote", "RELIANCE").fills[0].fill.quantity == 4
    return entry.sizing.order_request


def start_liquidation(value):
    value.source.set(4)
    assert value.driver.pulse(), value.driver.status()
    records = value.driver.snapshot()["lifecycle"]["body"]["records"]
    return [row for row in records if row["request"]["side"] == "SELL"]


@pytest.mark.parametrize(
    "changes",
    [
        {"opens_at": at(3)},
        {"entry_cutoff": at(4)},
        {"liquidate_at": at(7)},
        {"flat_by": at(4)},
        {"flat_by": at(7) + timedelta(days=1)},
        {"opens_at": at(0).replace(tzinfo=None)},
    ],
)
def test_schedule_refuses_invalid_or_overnight_times(changes):
    with pytest.raises(ValueError):
        schedule(**changes)


def test_schedule_binds_source_and_round_trips():
    policy = schedule()
    assert validate_intraday_policy(policy) == policy
    changed = {**policy, "entry_cutoff": at(2).isoformat()}
    assert validate_intraday_policy(changed) != policy
    with pytest.raises(ValueError):
        validate_intraday_policy({**policy, "unknown": True})


def test_idle_cutoff_cancels_only_entry_remainder_and_preserves_fill(setup):
    value = setup()
    entered(value)
    before = value.driver.snapshot()["portfolio"]
    value.source.set(3)
    assert value.driver.pulse()
    snapshot = value.driver.snapshot()
    assert snapshot["portfolio"] == before
    assert snapshot["lifecycle"]["body"]["records"][0]["history"][-1]["to"] == "CANCELLED"
    head = snapshot["risk_head"]
    assert value.driver.pulse()
    assert value.driver.snapshot()["risk_head"] == head


def test_buy_after_cutoff_becomes_attributable_hold(setup):
    value = setup()
    ready(value_tuple(value))
    value.source.set(3)
    assert value.driver.pulse()
    rows = value.driver.decide_captured()
    assert rows[0].candidate.action is Action.HOLD
    assert "cutoff" in rows[0].candidate.rationale
    assert rows[0].sizing is None or rows[0].sizing.order_request is None
    assert not value.driver.snapshot()["lifecycle"]["body"]["records"]


def test_liquidation_uses_risk_sizing_later_book_and_reconstructs(setup):
    value = setup()
    entry = entered(value)
    sells = start_liquidation(value)
    assert len(sells) == 1
    assert sells[0]["request"]["quantity"] == 4
    assert value.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 4
    value.source.set(5)
    value.driver.dispatch("process", frame(5, seq=5, event=5, book=5, bid=90))
    reports = value.driver.dispatch("execute_quote", "RELIANCE").fills
    assert len(reports) == 1
    assert reports[0].fill.price == 90
    assert value.driver.snapshot()["portfolio"]["body"]["holdings"] == {}
    value.source.set(7)
    value.driver.pulse()
    assert value.driver.status()["intraday_outcome"]["flat_confirmed"] is True
    receipt = value.driver.snapshot()
    requests = list(value.driver._session._broker.request_bindings().values())
    assert entry in requests
    assert value.driver.close()
    result = recover(value_tuple(value), receipt, requests)
    assert json.loads(result.intraday_outcome)["flat_confirmed"] is True
    assert not result.execution_reopen_allowed
    assert result.decision_traces


def test_missing_exit_book_records_nonflat_deadline_without_inventing_fill(setup):
    value = setup()
    entered(value)
    start_liquidation(value)
    before = value.driver.snapshot()["portfolio"]
    value.source.set(7)
    value.driver.pulse()
    status = value.driver.status()
    assert status["fenced"]
    assert status["intraday_outcome"]["flat_confirmed"] is False
    assert status["intraday_outcome"]["positions"] == {"RELIANCE": 4}
    assert value.driver.snapshot()["portfolio"] == before
    with pytest.raises(DispatchBlocked):
        value.driver.dispatch("execute_quote", "RELIANCE")


def test_partial_exit_leaves_exact_position_at_deadline(setup):
    value = setup()
    entered(value)
    start_liquidation(value)
    value.source.set(5)
    value.driver.dispatch("process", frame(5, seq=5, event=5, book=5, bid_qty=2))
    assert value.driver.dispatch("execute_quote", "RELIANCE").fills[0].fill.quantity == 2
    value.source.set(7)
    value.driver.pulse()
    assert value.driver.status()["intraday_outcome"]["positions"] == {"RELIANCE": 2}


def test_stop_keeps_authority_denial_during_liquidation(setup):
    value = setup()
    entered(value)
    value.rig.append("STOP", {"reason": "synthetic stop before liquidation"})
    value.source.set(4)
    value.driver.pulse()
    snapshot = value.driver.snapshot()
    assert all(r["request"]["side"] == "BUY" for r in snapshot["lifecycle"]["body"]["records"])
    assert snapshot["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 4


def test_liquidation_risk_veto_remains_visible_and_unfilled(setup):
    value = setup(risk={"max_orders_per_window": 1})
    entered(value)
    assert start_liquidation(value) == []
    records = value.driver._risk.document["records"]
    evaluations = [
        e["payload"]
        for r in records[1::2]
        for e in r["body"]["payload"]["events"]
        if e["kind"] == "EVALUATION"
    ]
    assert evaluations[-1]["risk"]["fields"]["final_verdict"]["value"] != "APPROVE"
    value.source.set(7)
    value.driver.pulse()
    assert not value.driver.status()["intraday_outcome"]["flat_confirmed"]


def test_runtime_schedule_omission_cannot_reuse_signed_policy(setup):
    value = setup(start=False)
    identity = DurablePaperBroker.session_identity(
        value.rig.config, value.rig.model(), value.rig.authority()
    )
    with pytest.raises(ValueError, match="dispatch policy differs"):
        PaperDispatcher(
            value.rig.config,
            value.rig.model(),
            authority=value.rig.authority(),
            root=value.rig.ledger,
            identity=identity,
            utc_clock=value.source.wall,
            monotonic_clock=value.source.monotonic,
            action_timeout=timedelta(seconds=10),
            heartbeat_interval=timedelta(seconds=0.05),
            **value.components,
        )


def test_schedule_requires_intraday_trade_type_and_captured_features(setup):
    with pytest.raises(ValueError, match="INTRADAY"):
        setup(trade_type=TradeType.DELIVERY)


def test_quote_at_cutoff_cancels_entry_without_poisoning_session(setup):
    value = setup()
    ready(value_tuple(value))
    value.driver.decide_captured()
    value.source.set(2)
    value.driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    value.source.set(3)
    value.driver.dispatch("execute_quote", "RELIANCE")
    assert value.driver.status()["risk_evidence_complete"]
    assert not value.driver.snapshot()["portfolio"]["body"]["holdings"]
    assert not value.driver._session.pending_entries()


def test_idle_deadline_fences_without_any_market_event_or_manual_pulse(setup):
    value = setup()
    entered(value)
    value.source.set(7)
    assert value.driver._fenced.wait(1)
    value.driver.pulse()
    assert value.driver.status()["intraday_outcome"]["positions"] == {"RELIANCE": 4}


def test_cost_calculation_crossing_entry_cutoff_cannot_book_buy(setup, monkeypatch):
    value = setup()
    ready(value_tuple(value))
    value.driver.decide_captured()
    value.source.set(2)
    value.driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    broker = value.driver._session._broker
    original = broker._neutral.legacy_estimate
    cash = broker._cash

    def slow(*args, **kwargs):
        result = original(*args, **kwargs)
        value.source.set(3)
        return result

    monkeypatch.setattr(broker._neutral, "legacy_estimate", slow)
    with pytest.raises(DispatchBlocked, match="INTRADAY_ENTRY_CUTOFF"):
        value.driver.dispatch("execute_quote", "RELIANCE")
    assert broker._cash == cash
    assert not broker.paper_fills
    assert not value.driver.status()["risk_evidence_complete"]
    assert value.driver.status()["intraday_outcome"] is None


def test_direct_fresh_session_cannot_adopt_schedule_without_dispatch_clock(setup):
    from simulation.fresh_paper_session import FreshPaperSession

    value = setup(start=False)
    identity = DurablePaperBroker.session_identity(
        value.rig.config, value.rig.model(), value.rig.authority()
    )
    lease = PaperSessionLease.acquire(value.rig.ledger, identity)
    value.rig.leases.append(lease)
    with pytest.raises(DispatchBlocked, match="INTRADAY_DISPATCH_CLOCK_REQUIRED"):
        FreshPaperSession(
            value.rig.config,
            value.rig.model(),
            authority=value.rig.authority(),
            lease=lease,
            clock=lambda: value.rig.now,
            **value.components,
        )


def test_liquidation_veto_does_not_append_repeated_idle_attempts(setup):
    value = setup(risk={"max_orders_per_window": 1})
    entered(value)
    start_liquidation(value)
    head = value.driver.snapshot()["risk_head"]
    assert value.driver.pulse()
    assert value.driver.pulse()
    assert value.driver.snapshot()["risk_head"] == head


def test_runtime_schedule_change_is_fenced(setup):
    value = setup()
    ready(value_tuple(value))
    value.driver._intraday["entry_cutoff"] = at(2).isoformat()
    value.driver.pulse()
    assert value.driver.status()["fenced"]
    assert not value.driver.snapshot()["lifecycle"]["body"]["records"]


def test_rechained_false_flat_claim_is_refused_by_fresh_reconstruction(setup):
    from simulation.paper_risk_journal import RiskMemoryError
    from tests.remediation.test_paper_risk_memory import genesis, journal, rewrite

    value = setup()
    entered(value)
    start_liquidation(value)
    value.source.set(7)
    value.driver.pulse()
    receipt = value.driver.snapshot()
    requests = list(value.driver._session._broker.request_bindings().values())
    assert value.driver.close()
    path, document = journal(value_tuple(value))
    for record in document["records"][1::2]:
        for event in record["body"]["payload"]["events"]:
            if event["kind"] == "INTRADAY_CLOSE":
                event["payload"]["positions"] = {}
                event["payload"]["flat_confirmed"] = True
    rewrite(path, document)
    with pytest.raises(RiskMemoryError, match="intraday close differs"):
        recover(value_tuple(value), genesis(receipt, document), requests)


def test_exit_cost_crossing_flat_deadline_cannot_book_sell(setup, monkeypatch):
    value = setup()
    entered(value)
    start_liquidation(value)
    value.source.set(5)
    value.driver.dispatch("process", frame(5, seq=5, event=5, book=5))
    broker = value.driver._session._broker
    original = broker._neutral.legacy_estimate
    fills_before = tuple(broker.paper_fills)
    cash = broker._cash

    def slow(*args, **kwargs):
        result = original(*args, **kwargs)
        value.source.set(7)
        return result

    monkeypatch.setattr(broker._neutral, "legacy_estimate", slow)
    with pytest.raises(DispatchBlocked):
        value.driver.dispatch("execute_quote", "RELIANCE")
    assert tuple(broker.paper_fills) == fills_before
    assert broker._cash == cash
    assert not value.driver.status()["risk_evidence_complete"]


def test_rechained_missing_close_observation_is_refused(setup):
    from simulation.paper_risk_journal import RiskMemoryError
    from tests.remediation.test_paper_risk_memory import genesis, journal, rewrite

    value = setup()
    entered(value)
    start_liquidation(value)
    value.source.set(7)
    value.driver.pulse()
    receipt = value.driver.snapshot()
    requests = list(value.driver._session._broker.request_bindings().values())
    assert value.driver.close()
    path, document = journal(value_tuple(value))
    for record in document["records"][1::2]:
        events = record["body"]["payload"]["events"]
        record["body"]["payload"]["events"] = [e for e in events if e["kind"] != "INTRADAY_CLOSE"]
    rewrite(path, document)
    with pytest.raises(RiskMemoryError, match="exactly one accounting observation"):
        recover(value_tuple(value), genesis(receipt, document), requests)


def test_strict_signed_supervision_and_operating_preflight_support_schedule(operator_setup):
    from tests.remediation.test_paper_operator_preflight import assess, start

    value = operator_setup(intraday_policy=schedule())
    verdict = assess(value)
    assert verdict.local_checks_passed, verdict.blocking_reasons
    assert not verdict.execution_allowed
    value.driver = start(value)
    entered(value)
    start_liquidation(value)
    value.source.set(5)
    value.driver.dispatch("process", frame(5, seq=5, event=5, book=5))
    assert value.driver.dispatch("execute_quote", "RELIANCE").fills
    value.source.set(7)
    value.driver.pulse()
    status = value.driver.status()
    assert status["intraday_outcome"]["flat_confirmed"]
    assert status["operating_limits_bound"] and status["supervision_bound"]
    assert status["operating_actions_started"] == 8
    assert status["cancellation_confirmed"] and status["cancellation_within_budget"]
    requests = value.driver._session._broker.request_bindings()
    assert value.driver.close()
    from simulation.paper_account_recovery import inspect_account_session

    recovered = inspect_account_session(
        value.rig.ledger,
        value.identity,
        value.rig.config,
        value.rig.model(),
        authority=value.rig.authority(),
        account_minimum_head=value.driver.status()["account_head"],
        requests=requests,
        **value.components,
    )
    assert json.loads(recovered.risk.intraday_outcome)["flat_confirmed"]
    assert not recovered.execution_reopen_allowed


def test_intraday_outcome_reconstructs_in_fresh_python_process(setup, tmp_path):
    import pickle
    import subprocess
    import sys

    from tests.remediation.test_paper_risk_memory import arguments

    value = setup()
    entered(value)
    start_liquidation(value)
    value.source.set(7)
    value.driver.pulse()
    receipt = value.driver.snapshot()
    requests = list(value.driver._session._broker.request_bindings().values())
    assert value.driver.close()
    payload = tmp_path / "TEST-ONLY-recovery.pkl"
    payload.write_bytes(
        pickle.dumps(
            (
                value.rig.ledger,
                value.driver._identity,
                value.rig.config,
                value.rig.model(),
                arguments(value_tuple(value), receipt, requests),
            )
        )
    )
    script = """
import json, pickle, sys
from simulation.paper_risk_memory import inspect_risk_memory
root, identity, config, model, args = pickle.load(open(sys.argv[1], 'rb'))
result = inspect_risk_memory(root, identity, config, model, **args)
assert not result.execution_reopen_allowed
print(result.intraday_outcome.decode())
"""
    before = {p.name: p.read_bytes() for p in value.rig.ledger.iterdir() if p.is_file()}
    result = subprocess.run(
        [sys.executable, "-c", script, str(payload)], capture_output=True, text=True, timeout=15
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["positions"] == {"RELIANCE": 4}
    assert not json.loads(result.stdout)["flat_confirmed"]
    assert before == {p.name: p.read_bytes() for p in value.rig.ledger.iterdir() if p.is_file()}
