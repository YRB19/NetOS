"""Manufactured finalized bars; no actual provider or operator qualification."""

from dataclasses import asdict, replace
from datetime import timedelta
from decimal import Decimal as D

import pytest

from data.features.universe import make_permitted_universe
from data.live.finalized_bar import FinalizedMinuteBar
from domain.models.enums import Action
from markets.lane import MarketLane, SessionPhase
from research.intraday_screen import ScreenPlan
from research.orb15 import Orb15Spec
from simulation.paper_feed_journal import decode_input, encode
from simulation.paper_orb15 import CapturedOrb15Policy, CapturedOrb15Strategy
from simulation.paper_risk_journal import RiskMemoryError
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_decision_trace import observation
from tests.slice13c.test_internal_paper_broker import at


def feature_policy(**overrides):
    plan = ScreenPlan(
        D("1000000"),
        D(".5"),
        D("100"),
        D("10000"),
        D("2"),
        D("0"),
        (D("0"),),
        D(".05"),
        1,
        "india-equity-v2-2026-03-verified",
    )
    args = dict(
        spec=Orb15Spec("RELIANCE", "SYNTH_A", at(1020), plan),
        session_open=at(0),
        venue="NSE",
        max_observations=64,
        max_signal_delay=timedelta(seconds=2),
    )
    args.update(overrides)
    return CapturedOrb15Policy(**args)


def bar(minute, *, price=100, revision=0, arrival=None, **overrides):
    t = minute * 60
    arrive = t + 61 if arrival is None else arrival
    args = dict(
        asdict(observation(arrive, event=t, price=price, revision=revision)),
        provider_id="SYNTH_A",
        venue="NSE",
        session=SessionPhase.REGULAR,
        open=100,
        high=max(101, price),
        low=99,
        publication_time=at(t + 60),
        interval_seconds=60,
        timestamp_semantics="BAR_START",
        finalized=True,
        adjusted=False,
        source_ref=f"TEST-ONLY-bar-{minute}-{revision}",
    )
    args.update(overrides)
    return FinalizedMinuteBar(**args)


def document(items):
    records = []
    for item in items:
        o, processed = item if isinstance(item, tuple) else (item, item.ingestion_time)
        records.extend(
            [
                {
                    "body": {
                        "payload": {
                            "operation": "ASSESS",
                            "input": encode(o),
                            "now": encode(processed),
                        }
                    }
                },
                {"body": {"payload": {"result": {"fields": {"verdict": {"value": "ACCEPTED"}}}}}},
            ]
        )
    return {"records": records}


def build(policy=None, items=None, now=961):
    p = policy or feature_policy()
    doc = document(
        [bar(i, price=102 if i == 15 else 100) for i in range(16)] if items is None else items
    )
    return p.build(doc, make_permitted_universe({"RELIANCE"}, at(now)), at(now))


def test_typed_bar_roundtrip_and_legacy_observation_encoding_unchanged():
    o = bar(0)
    assert decode_input(encode(o)) == o
    assert FinalizedMinuteBar.from_dict(o.to_dict()) == o
    assert o.content_hash() != observation(61, event=0).content_hash()
    assert decode_input(encode(observation(1))) == observation(1)


@pytest.mark.parametrize(
    "changes",
    [
        {"interval_seconds": 300},
        {"timestamp_semantics": "BAR_END"},
        {"finalized": False},
        {"adjusted": True},
        {"publication_time": at(59)},
        {"event_time": at(1)},
        {"available_time": at(59)},
        {"source_ref": ""},
        {"finalized": 1},
    ],
)
def test_explicit_bar_contract_refuses_ambiguous_or_unfinalized_input(changes):
    with pytest.raises(ValueError):
        bar(0, **changes)


def test_first_breakout_features_reuse_existing_screen_and_freeze_prefix():
    p = feature_policy()
    snapshots, evidence = build(p)
    s = snapshots[0]
    assert s.is_complete and s.value("orb15_signal") == 1
    assert s.value("range_low") == 99
    assert evidence["screen"]["status"] == "CANDIDATE"
    strategy = CapturedOrb15Strategy(p)
    rows = strategy.generate_candidate_trades(snapshots, None, None)
    assert len(rows) == 1 and rows[0].action is Action.BUY
    assert rows[0].input_snapshot_id == s.snapshot_id
    assert rows[0].size_hint == 0.5
    assert rows == strategy.generate_candidate_trades(snapshots, None, None)
    changed = [bar(i, price=102 if i == 15 else 100) for i in range(16)]
    changed.append(bar(0, price=200, revision=1, arrival=962))
    later, proof = build(p, changed, now=962)
    assert proof["screen"]["consumed_prefix_sha256"] == evidence["screen"]["consumed_prefix_sha256"]
    assert later[0].value("range_low") == 99


def test_quote_ohlc_cannot_supply_required_minutes():
    with pytest.raises(RiskMemoryError, match="required minute"):
        build(items=[observation(61, event=0)], now=61)


def test_late_local_processing_cannot_backfill_earlier_minute():
    with pytest.raises(RiskMemoryError, match="required minute"):
        build(items=[(bar(0), at(62))], now=62)


def test_early_cycle_is_attributable_awaiting_not_a_buy():
    snapshots, evidence = build(items=[], now=30)
    assert evidence["screen"]["status"] == "AWAITING_DATA"
    assert snapshots[0].incomplete
    assert (
        CapturedOrb15Strategy(feature_policy()).generate_candidate_trades(snapshots, None, None)
        == []
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"provider_id": "OTHER"},
        {"venue": "OTHER"},
        {"session": SessionPhase.PRE_MARKET},
        {"lane": MarketLane.US_EQUITIES},
    ],
)
def test_foreign_or_nonregular_bar_is_not_laundered(changes):
    with pytest.raises(RiskMemoryError):
        build(items=[bar(0, **changes)], now=61)


def test_future_prefix_unfinished_intent_and_capacity_refuse():
    p = feature_policy(max_observations=16)
    with pytest.raises(RiskMemoryError, match="capacity"):
        build(
            p,
            [bar(i, price=102 if i == 15 else 100) for i in range(16)]
            + [bar(0, revision=1, arrival=962)],
            now=962,
        )
    with pytest.raises(RiskMemoryError, match="future"):
        build(items=[bar(0, arrival=62)], now=61)
    with pytest.raises(RiskMemoryError, match="unresolved"):
        p.build({"records": [{"body": {}}]}, make_permitted_universe({"RELIANCE"}, at(61)), at(61))


def test_invalid_price_or_zero_volume_blocks_screen():
    for item in (bar(0, volume=0), bar(0, price=100.01)):
        with pytest.raises(RiskMemoryError):
            build(items=[item], now=61)


@pytest.fixture
def governed(tmp_path, operator_key):
    from types import SimpleNamespace

    from governance.config.paper_session import PaperSessionLease
    from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
    from risk_execution.broker.paper_journal import PaperExecutionJournal
    from shared.costs import TradeType
    from simulation.paper_dispatcher import PaperDispatcher, dispatcher_policy
    from simulation.paper_intraday import intraday_policy
    from simulation.paper_startup import bind_paper_configuration
    from tests.remediation.test_paper_dispatcher import TimeSource
    from tests.remediation.test_paper_execution_journal import JournalRig
    from tests.remediation.test_paper_feed_recovery import quality_policy
    from tests.remediation.test_paper_startup import BoundMapper
    from tests.unit._pipeline_helpers import risk_config, sizing_config

    created = []

    def start(**options):
        rig = JournalRig(tmp_path / str(len(created)) / "controls", operator_key)
        rig.config = replace(
            rig.config,
            trade_type=TradeType.INTRADAY,
            initial_cash_inr=D(options.get("capital", rig.config.initial_cash_inr)),
        )
        rig.scope["expires_at"] = at(2000).isoformat()
        source, fp = TimeSource(), options.get("features", feature_policy())
        intraday = intraday_policy(
            opens_at=at(0), entry_cutoff=at(1080), liquidate_at=at(1140), flat_by=at(1260)
        )
        components = dict(
            strategy=CapturedOrb15Strategy(fp),
            feature_policy=fp,
            risk_config=risk_config(
                permitted_account_scope=rig.config.label,
                max_position_fraction=options.get("limit", "1"),
                **options.get("risk", {}),
            ),
            sizing_config=sizing_config(),
            mapper=options.get("mapper", BoundMapper()),
            quality_policy=replace(
                quality_policy(),
                max_staleness=timedelta(seconds=90),
                max_event_to_available_lag=timedelta(seconds=90),
            ),
            max_silence=timedelta(seconds=90),
            dispatch_policy=dispatcher_policy(
                timedelta(seconds=120), timedelta(seconds=0.05), intraday_policy=intraday
            ),
        )
        bound = bind_paper_configuration(rig.config, rig.model(), **components)
        rig.hashes = bound.hashes
        rig.scope["configuration_hashes"] = {**bound.hashes, "broker": bound.broker_hash}
        rig.append("AUTHORIZE", rig.scope)
        identity = DurablePaperBroker.session_identity(rig.config, rig.model(), rig.authority())
        PaperSessionLease.initialize(rig.ledger, identity)
        PaperExecutionJournal.initialize(rig.ledger, identity)
        driver = PaperDispatcher(
            rig.config,
            rig.model(),
            authority=rig.authority(),
            root=rig.ledger,
            identity=identity,
            utc_clock=source.wall,
            monotonic_clock=source.monotonic,
            action_timeout=timedelta(seconds=120),
            heartbeat_interval=timedelta(seconds=0.05),
            intraday_policy=intraday,
            **components,
        )
        value = SimpleNamespace(rig=rig, driver=driver, source=source, components=components)
        created.append(value)
        return value

    yield start
    for v in created:
        v.driver.close()
        v.rig.close()


def feed_prefix(v):
    from tests.remediation.test_paper_feed_recovery import frame

    for minute in range(16):
        t = minute * 60 + 61
        v.source.set(t)
        assert v.driver.pulse(), v.driver.status()
        result = v.driver.dispatch("assess", bar(minute, price=102 if minute == 15 else 100))
        assert result.verdict.value == "ACCEPTED"
        v.driver.dispatch("process", frame(t, seq=minute + 1, event=t, book=t))


def as_value(v):
    return v.rig, v.driver, v.source, v.components


def test_public_captured_signal_uses_risk_sizing_partial_fill_and_fresh_replay(governed):
    from tests.remediation.test_paper_feed_recovery import frame
    from tests.remediation.test_paper_risk_memory import recover

    v = governed()
    feed_prefix(v)
    buy = v.driver.decide_captured()[0]
    assert buy.submission is not None
    assert buy.sizing.order_request.quantity <= 100
    repeated = v.driver.decide_captured()[0]
    assert repeated.candidate.action is Action.HOLD and repeated.submission is None
    v.source.set(962)
    v.driver.dispatch("process", frame(962, seq=17, event=962, book=962))
    assert v.driver.dispatch("execute_quote", "RELIANCE").fills[0].fill.quantity == 4
    receipt = v.driver.snapshot()
    assert v.driver.close()
    view = recover(as_value(v), receipt, [buy.sizing.order_request])
    assert view.feature_provenance_qualified and len(view.decision_traces) == 2
    assert not view.execution_reopen_allowed


def test_lower_operator_allocation_veto_remains_authoritative(governed):
    v = governed(limit=".4")
    feed_prefix(v)
    rows = v.driver.decide_captured()
    assert rows[0].candidate.action is Action.BUY
    assert rows[0].submission is None
    assert v.driver.snapshot()["lifecycle"]["body"]["records"] == []


def test_caller_features_cannot_bypass_binding(governed):
    from simulation.fresh_paper_session import PaperSessionBlocked

    v = governed()
    feed_prefix(v)
    with pytest.raises(PaperSessionBlocked, match="CALLER_FEATURES_FORBIDDEN"):
        v.driver.dispatch("decide", build()[0])
    assert not v.driver.snapshot()["lifecycle"]["body"]["records"]


def test_changed_or_missing_signed_policy_refuses_before_start(governed):
    from simulation.paper_startup import bind_paper_configuration

    v = governed()
    for change in (
        {"dispatch_policy": None},
        {"strategy": CapturedOrb15Strategy(feature_policy(venue="OTHER"))},
        {"feature_policy": feature_policy(session_open=at(60))},
    ):
        with pytest.raises(ValueError):
            bind_paper_configuration(v.rig.config, v.rig.model(), **(v.components | change))


def test_same_named_custom_fee_schedule_cannot_change_signal_feasibility(governed):
    from shared.costs import CostModel
    from shared.costs.neutral import IndiaNeutralCostModel
    from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2
    from shared.costs.schedule import ScheduleRegistry
    from simulation.paper_startup import bind_paper_configuration

    v = governed()
    costs = CostModel(
        ScheduleRegistry({V2.version_id: replace(V2, brokerage_intraday_flat=D("500"))})
    )
    with pytest.raises(ValueError):
        bind_paper_configuration(
            v.rig.config, IndiaNeutralCostModel(V2.version_id, costs), **v.components
        )


def test_revision_known_before_own_deadline_changes_frozen_range():
    items = [bar(i, price=102 if i == 15 else 100) for i in range(16)]
    items.append(bar(0, price=200, revision=1, arrival=61))
    snapshots, proof = build(items=items)
    assert proof["screen"]["status"] == "AWAITING_DATA"
    assert snapshots[0].value("orb15_signal") == 0
    assert proof["screen"]["consumed_observations"][0]["revision"] == 1


def test_no_breakout_and_unaffordable_signal_remain_no_trade():
    p = feature_policy()
    snapshots, proof = build(p, [bar(i) for i in range(17)], now=1021)
    assert proof["screen"]["status"] == "NO_SIGNAL"
    assert CapturedOrb15Strategy(p).generate_candidate_trades(snapshots, None, None) == []
    p = replace(p, spec=replace(p.spec, plan=replace(p.spec.plan, modelled_loss_budget=D(".01"))))
    snapshots, proof = build(p)
    assert proof["screen"]["status"] == "UNAFFORDABLE"
    assert CapturedOrb15Strategy(p).generate_candidate_trades(snapshots, None, None) == []


def test_operator_stop_denies_signal_and_preserves_evidence(governed):
    from simulation.paper_dispatcher import DispatchBlocked

    v = governed()
    feed_prefix(v)
    v.rig.append("STOP", {"reason": "TEST-ONLY ORB stop"})
    v.driver.pulse()
    with pytest.raises(DispatchBlocked):
        v.driver.decide_captured()
    assert v.driver.status()["cancellation_confirmed"]
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"] == {}


def test_changed_candidate_contract_refuses_instead_of_accepting_substitution():
    p = feature_policy()
    snapshots, _ = build(p)
    expected = CapturedOrb15Strategy(p).generate_candidate_trades(snapshots, None, None)
    bad = [replace(expected[0], size_hint=1)]
    with pytest.raises(RiskMemoryError, match="differ"):
        p.qualify_candidates(bad, snapshots, {"body": {"records": []}})


def test_fresh_python_reconstructs_captured_prefix_without_writing(governed, tmp_path):
    import hashlib
    import json
    import pickle
    import subprocess
    import sys

    from tests.remediation.test_paper_risk_memory import arguments, recover

    v = governed()
    feed_prefix(v)
    row = v.driver.decide_captured()[0]
    receipt = v.driver.snapshot()
    assert v.driver.close()
    requests = [row.sizing.order_request]
    args = arguments(as_value(v), receipt, requests)
    checkpoint = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in v.rig.ledger.rglob("*")
        if p.is_file()
    }
    payload = tmp_path / "TEST-ONLY-orb-recovery.pkl"
    payload.write_bytes(
        pickle.dumps((v.rig.ledger, v.driver._identity, v.rig.config, v.rig.model(), args))
    )
    script = """
import json, pickle, sys
from simulation.paper_risk_memory import inspect_risk_memory
root, identity, config, model, args = pickle.load(open(sys.argv[1], 'rb'))
view = inspect_risk_memory(root, identity, config, model, **args)
print(json.dumps({'hash': view.evidence_hash, 'traces': len(view.decision_traces),
                  'reopen': view.execution_reopen_allowed}))
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(payload)], capture_output=True, text=True, timeout=20
    )
    assert result.returncode == 0, result.stderr
    view = recover(as_value(v), receipt, requests)
    assert json.loads(result.stdout) == {"hash": view.evidence_hash, "traces": 1, "reopen": False}
    assert checkpoint == {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in v.rig.ledger.rglob("*")
        if p.is_file()
    }


def test_rechained_false_feature_claim_is_rejected(governed):
    from tests.remediation.test_paper_risk_memory import genesis, journal, recover, rewrite

    v = governed()
    feed_prefix(v)
    row = v.driver.decide_captured()[0]
    receipt = v.driver.snapshot()
    assert v.driver.close()
    path, data = journal(as_value(v))
    changed = 0
    for record in data["records"]:
        payload = record["body"]["payload"]
        for event in payload.get("events", []):
            if event["kind"] == "FEATURES":
                event["payload"]["screen"]["consumed_prefix_sha256"] = "0" * 64
                changed += 1
    assert changed == 1
    rewrite(path, data)
    with pytest.raises(RiskMemoryError, match="captured feature provenance differs"):
        recover(as_value(v), genesis(receipt, data), [row.sizing.order_request])


def test_bound_orb_signal_retains_existing_daily_liquidation_and_flat_observation(governed):
    from tests.remediation.test_paper_feed_recovery import frame
    from tests.remediation.test_paper_risk_memory import recover

    v = governed()
    feed_prefix(v)
    row = v.driver.decide_captured()[0]
    v.source.set(962)
    v.driver.dispatch("process", frame(962, seq=17, event=962, book=962))
    v.driver.dispatch("execute_quote", "RELIANCE")
    for i, t in enumerate((1021, 1081)):
        v.source.set(t)
        assert v.driver.pulse()
        v.driver.dispatch("assess", bar(16 + i))
        v.driver.dispatch("process", frame(t, seq=18 + i, event=t, book=t))
    for seq, t in enumerate((1100, 1120, 1139), 20):
        v.source.set(t)
        v.driver.dispatch("process", frame(t, seq=seq, event=t, book=t))
    v.source.set(1140)
    assert v.driver.pulse(), v.driver.status()
    exit_row = v.driver.snapshot()["lifecycle"]["body"]["records"][-1]
    assert exit_row["request"]["side"] == "SELL"
    v.source.set(1142)
    v.driver.dispatch("process", frame(1142, seq=23, event=1142, book=1142))
    assert v.driver.dispatch("execute_quote", "RELIANCE").fills[0].fill.quantity == 4
    v.source.set(1200)
    assert v.driver.pulse()
    v.source.set(1260)
    assert not v.driver.pulse()
    assert v.driver.status()["intraday_outcome"]["flat_confirmed"]
    receipt = v.driver.snapshot()
    requests = [r.request for r in v.driver._session._settlement._manager.records()]
    assert row.sizing.order_request in requests
    assert v.driver.close()
    view = recover(as_value(v), receipt, requests)
    import json

    assert json.loads(view.intraday_outcome)["flat_confirmed"]


def test_delayed_first_decision_does_not_trade_expired_signal():
    p = feature_policy()
    snapshots, proof = build(p, now=964)
    assert proof["screen"]["status"] == "CANDIDATE"
    assert proof["signal_expired"]
    assert CapturedOrb15Strategy(p).generate_candidate_trades(snapshots, None, None) == []


@pytest.mark.parametrize("delay", [timedelta(0), timedelta(seconds=60), None, 1])
def test_signal_delay_must_be_explicit_positive_and_subminute(delay):
    with pytest.raises(ValueError):
        feature_policy(max_signal_delay=delay)
