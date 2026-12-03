"""Read-only startup reconciliation never clears used ownership or grants execution."""

from dataclasses import replace
from datetime import timedelta

import pytest

from intelligence.baseline.tier2_momentum import Tier2Momentum12_1, Tier2MomentumConfig
from markets.lane import MarketLane
from simulation.paper_feed_recovery import PaperFeedCoordinator
from simulation.paper_settlement import PaperSettlementCoordinator
from simulation.paper_startup import assess_paper_startup, bind_paper_configuration
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.remediation.test_paper_feed_recovery import SyntheticMapper, frame, quality_policy
from tests.slice13.helpers import obs
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._lifecycle_helpers import decision, request_for
from tests.unit._pipeline_helpers import risk_config, sizing_config


class BoundMapper(SyntheticMapper):
    def __init__(self, shift=0):
        self.shift = shift

    def configuration_payload(self):
        return {"schema": "synthetic-mapper-config-v1", "shift": self.shift}

    def map_frame(self, item):
        result = super().map_frame(item)
        result.quotes[0] = replace(result.quotes[0], ltp=result.quotes[0].ltp + self.shift)
        return result


@pytest.fixture
def startup(tmp_path, operator_key, request):
    mode = getattr(request, "param", None)
    rig = JournalRig(tmp_path / "controls", operator_key)
    components = dict(
        strategy=Tier2Momentum12_1(Tier2MomentumConfig(0.2)),
        risk_config=risk_config(permitted_account_scope=rig.config.label),
        sizing_config=sizing_config(),
        mapper=BoundMapper(),
        quality_policy=quality_policy(),
        max_silence=timedelta(seconds=10),
    )
    if mode == "limit":
        components["risk_config"] = replace(
            components["risk_config"], max_gross_exposure_fraction="0.0005"
        )
    bound = bind_paper_configuration(rig.config, rig.model(), **components)
    rig.hashes = bound.hashes
    rig.scope["configuration_hashes"] = {**bound.hashes, "broker": bound.broker_hash}
    rig.append("AUTHORIZE", rig.scope)
    broker, _ = rig.broker()
    settlement = PaperSettlementCoordinator(
        broker, bound.risk_rule_version_id, clock=lambda: rig.now
    )
    feed = PaperFeedCoordinator(
        settlement,
        components["mapper"],
        mapper_fingerprint=bound.mapper_fingerprint,
        quality_policy=components["quality_policy"],
        max_silence=components["max_silence"],
    )
    approval = decision(10, rrv=bound.risk_rule_version_id)
    request = request_for(approval, 10, key="startup-bound-order", inst="RELIANCE")
    settlement.submit(request, approval)
    feed.assess(obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0)), now=at(0))
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    feed.execute_quote("RELIANCE", now=rig.now)
    if mode == "disconnect":
        from data.live.feed_contract import TransportEvent, TransportEventKind

        feed.process(
            TransportEvent(TransportEventKind.DISCONNECTED, rig.now, "synthetic"), now=rig.now
        )
    if mode == "halt":
        settlement._manager.halt_external("TEST_EXTERNAL_HALT", "synthetic reconciliation halt")
        settlement._save()
    heads = dict(
        broker_minimum_head=broker.journal_head,
        settlement_minimum_head=settlement.head,
        feed_minimum_head=feed.head,
    )
    rig.leases[-1].close()
    components["mapper"] = BoundMapper()
    yield rig, components, heads, request, bound
    rig.close()


def assess(startup, **overrides):
    rig, components, heads, request, _ = startup
    arguments = dict(
        **components,
        **heads,
        authority=rig.authority(),
        requests={request.idempotency_key: request},
        clock=lambda: rig.now,
    )
    arguments.update(overrides)
    return assess_paper_startup(
        rig.ledger, rig.leases[-1].identity, rig.config, rig.model(), **arguments
    )


def test_matching_artifacts_current_authority_and_recovery_reconcile_without_reopening(startup):
    result = assess(startup)
    assert result.reconciled
    assert result.blocking_reasons == ()
    assert not result.execution_reopen_allowed
    assert result.pending_buy_notional == 600
    assert result.configuration_hashes == tuple(sorted(startup[-1].hashes.items()))


@pytest.mark.parametrize("command", ["STOP", "REVOKE"])
def test_current_stop_or_revocation_blocks_reconciliation(startup, command):
    rig = startup[0]
    payload = {"reason": "synthetic operator stop"}
    if command == "REVOKE":
        payload["authorization_id"] = "grant-1"
    rig.append(command, payload)
    result = assess(startup)
    assert not result.reconciled
    assert "AUTHORITY_DENIED" in result.blocking_reasons
    assert not result.execution_reopen_allowed


def test_changed_actual_risk_configuration_is_not_hidden_by_old_caller_hashes(startup):
    changed = replace(startup[1]["risk_config"], max_drawdown_fraction="0.2")
    result = assess(startup, risk_config=changed)
    assert not result.reconciled
    assert "CONFIGURATION_MISMATCH" in result.blocking_reasons


def test_expiry_blocks_current_authority_even_with_complete_historic_evidence(startup):
    startup[0].now = at(100)
    assert "AUTHORITY_DENIED" in assess(startup).blocking_reasons


@pytest.mark.parametrize("role", ["strategy", "sizing", "mapper", "quality", "silence"])
def test_each_actual_component_change_invalidates_signed_configuration(startup, role):
    changed = {
        "strategy": {"strategy": Tier2Momentum12_1(Tier2MomentumConfig(0.3))},
        "sizing": {"sizing_config": replace(startup[1]["sizing_config"], cash_buffer="0.02")},
        "mapper": {"mapper": BoundMapper(1)},
        "quality": {
            "quality_policy": replace(quality_policy(), max_staleness=timedelta(seconds=6))
        },
        "silence": {"max_silence": timedelta(seconds=11)},
    }[role]
    result = assess(startup, **changed)
    assert result.blocking_reasons == ("CONFIGURATION_MISMATCH",)
    assert not result.execution_reopen_allowed


@pytest.mark.parametrize(
    "startup,reason",
    [("disconnect", "FEED_NOT_READY"), ("halt", "ACTIVE_HALT"), ("limit", "PENDING_RISK_LIMIT")],
    indirect=["startup"],
)
def test_recovery_agreement_does_not_override_feed_halts_or_pending_risk(startup, reason):
    assert assess(startup).blocking_reasons == (reason,)


def test_stale_bar_quality_is_not_healthy_startup_evidence(startup):
    startup[0].now = at(6)
    assert assess(startup).blocking_reasons == ("QUALITY_NOT_HEALTHY",)


@pytest.mark.parametrize("end,reason", [(100, "AUTHORITY_DENIED"), (0, "CLOCK_REGRESSION")])
def test_authority_and_clock_are_rechecked_after_reconstruction(startup, end, reason):
    times = iter([at(1), at(end)])
    assert assess(startup, clock=lambda: next(times)).blocking_reasons == (reason,)


def test_changed_configuration_during_reconstruction_is_rejected(startup, monkeypatch):
    from simulation import paper_startup as module

    original = module.recover_feed_from_locked_broker

    def changed(*args, **kwargs):
        result = original(*args, **kwargs)
        startup[1]["mapper"].shift = 1
        return result

    monkeypatch.setattr(module, "recover_feed_from_locked_broker", changed)
    assert assess(startup).blocking_reasons == ("CONFIGURATION_CHANGED_DURING_CHECK",)


@pytest.mark.parametrize(
    "journal", ["paper-feed.json", "paper-settlement.json", "paper-execution.json"]
)
def test_missing_recovery_evidence_blocks_startup(startup, journal):
    (startup[0].ledger / journal).unlink()
    assert assess(startup).blocking_reasons == ("RECOVERY_INCOMPLETE",)


def test_original_requests_and_externally_retained_heads_are_required(startup):
    from risk_execution.broker.paper_journal import JournalHead

    assert assess(startup, requests={}).blocking_reasons == ("RECOVERY_INCOMPLETE",)
    bad = JournalHead(startup[2]["feed_minimum_head"].sequence, "f" * 64)
    assert assess(startup, feed_minimum_head=bad).blocking_reasons == ("RECOVERY_INCOMPLETE",)


def test_absent_configuration_descriptor_cannot_fall_back_to_a_claimed_hash(startup):
    assert assess(startup, mapper=SyntheticMapper()).blocking_reasons == (
        "INVALID_CONFIGURATION_ARTIFACT",
    )


@pytest.mark.parametrize("scope", ["quantity", "instruments"])
def test_new_current_grant_must_cover_all_recovered_pending_risk(startup, scope):
    from governance.config.paper_authority import PaperSessionAuthority

    rig = startup[0]
    payload = {**rig.scope, "authorization_id": "grant-2"}
    if scope == "quantity":
        payload["max_order_quantity"] = 5
    else:
        payload["instruments"] = ["OTHER"]
    rig.append("AUTHORIZE", payload)
    authority = PaperSessionAuthority(rig.store, "grant-2", "session-1", rig.hashes, rig.head)
    assert assess(startup, authority=authority).blocking_reasons == ("CURRENT_SCOPE_MISMATCH",)


def test_current_controls_and_ledger_remain_locked_during_joint_recovery(startup, monkeypatch):
    import fcntl

    from simulation import paper_startup as module

    original = module.recover_feed_from_locked_broker
    observed = []

    def probe(*args, **kwargs):
        for path in (startup[0].store.lock_path, startup[0].leases[-1].lock_path):
            with path.open("rb") as stream:
                with pytest.raises(BlockingIOError):
                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                observed.append(path.name)
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "recover_feed_from_locked_broker", probe)
    assert assess(startup).reconciled
    assert len(observed) == 2


def test_control_rollback_behind_external_receipt_is_denied(startup):
    rig = startup[0]
    before = rig.store.path.read_bytes()
    rig.append("STOP", {"reason": "synthetic stop"})
    rig.store.path.write_bytes(before)
    assert assess(startup).blocking_reasons == ("AUTHORITY_DENIED",)


def test_success_is_immutable_read_only_and_never_reopens_used_ownership(startup):
    from dataclasses import FrozenInstanceError

    from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired

    rig = startup[0]
    before = {p.name: p.read_bytes() for p in rig.ledger.iterdir() if p.is_file()}
    result = assess(startup)
    assert result.reconciled and result.remaining_gates
    with pytest.raises(FrozenInstanceError):
        result.execution_reopen_allowed = True
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, rig.leases[-1].identity)
    assert before == {p.name: p.read_bytes() for p in rig.ledger.iterdir() if p.is_file()}
    hashes = startup[-1].hashes
    hashes["risk"] = "f" * 64
    assert hashes != startup[-1].hashes
    rig.append("STOP", {"reason": "synthetic stop after passing inspection"})
    assert not assess(startup).reconciled
    assert not result.execution_reopen_allowed


@pytest.mark.parametrize(
    "option",
    [
        "instruments",
        "provenance",
        "lane",
        "currency",
        "timestamp_unit",
        "feed_entitlement",
        "earliest_plausible",
        "max_future_skew",
    ],
)
def test_real_mapper_constructor_configuration_is_fingerprinted(startup, option):
    from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper
    from markets.lane import DataProvenance

    rig, components = startup[:2]
    options = dict(
        instruments={"SYNTH": InstrumentRef("RELIANCE")}, provenance=DataProvenance.SYNTHETIC
    )
    base = UpstoxV3Mapper(**options)
    changed = {
        "instruments": {"OTHER": InstrumentRef("RELIANCE", "XTST")},
        "provenance": DataProvenance.REPLAY,
        "lane": MarketLane.US_EQUITIES,
        "currency": "USD",
        "timestamp_unit": "s",
        "feed_entitlement": "TEST-OTHER",
        "earliest_plausible": at(0),
        "max_future_skew": timedelta(seconds=1),
    }[option]
    other = UpstoxV3Mapper(**{**options, option: changed})
    arguments = {k: v for k, v in components.items() if k != "mapper"}
    a = bind_paper_configuration(rig.config, rig.model(), mapper=base, **arguments)
    b = bind_paper_configuration(rig.config, rig.model(), mapper=other, **arguments)
    assert a.mapper_fingerprint != b.mapper_fingerprint
    assert a.hashes["data"] != b.hashes["data"]


@pytest.mark.parametrize("damage", ["missing", "symlink", "fifo", "oversized"])
def test_missing_or_unsafe_source_artifacts_are_not_accepted(tmp_path, monkeypatch, damage):
    import os
    import sys
    import types

    from shared.versioning.runtime_artifact import (
        MAX_SOURCE_BYTES,
        ArtifactError,
        source_fingerprint,
    )

    path = tmp_path / "synthetic_artifact.py"
    if damage == "symlink":
        target = tmp_path / "target.py"
        target.write_text("pass\n")
        path.symlink_to(target)
    elif damage == "fifo":
        os.mkfifo(path)
    elif damage == "oversized":
        with path.open("wb") as stream:
            stream.truncate(MAX_SOURCE_BYTES + 1)
    module = types.ModuleType("synthetic_artifact_source")
    module.__file__ = str(path)
    monkeypatch.setitem(sys.modules, module.__name__, module)
    component = type("Artifact", (), {"__module__": module.__name__})
    with pytest.raises(ArtifactError):
        source_fingerprint(component)


CHILD = r"""
import json, sys
from pathlib import Path
from decimal import Decimal
from datetime import timedelta
from governance.config.paper_authority import (
    OperatorControlStore,
    PaperSessionAuthority,
    ControlHead,
)
from governance.config.paper_session import PaperSessionIdentity
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig
from risk_execution.broker.paper_journal import JournalHead, unpack_input
from shared.costs.neutral import IndiaNeutralCostModel
from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2
from intelligence.baseline.tier2_momentum import Tier2Momentum12_1, Tier2MomentumConfig
from simulation.paper_startup import assess_paper_startup
from tests.remediation.test_paper_startup import BoundMapper
from tests.remediation.test_paper_feed_recovery import quality_policy
from tests.unit._pipeline_helpers import risk_config, sizing_config
from tests.slice13c.test_internal_paper_broker import A0, TEST_QUOTE_POLICY, at

spec = json.loads(Path(sys.argv[1]).read_text())
config = InternalPaperConfig(
    "synthetic-governed", Decimal(1000000), A0, quote_policy=TEST_QUOTE_POLICY
)
store = OperatorControlStore(
    Path(spec["controls"]), Path(spec["public_key"]).read_bytes(), "test-operator"
)
authority = PaperSessionAuthority(
    store, "grant-1", "session-1", spec["hashes"], ControlHead(**spec["control_head"])
)
request = unpack_input(spec["request"])
heads = {name: JournalHead(**value) for name, value in spec["heads"].items()}
view = assess_paper_startup(
    Path(spec["root"]),
    PaperSessionIdentity(**spec["identity"]),
    config,
    IndiaNeutralCostModel(V2.version_id),
    authority=authority,
    strategy=Tier2Momentum12_1(Tier2MomentumConfig(0.2)),
    risk_config=risk_config(permitted_account_scope=config.label),
    sizing_config=sizing_config(),
    mapper=BoundMapper(),
    quality_policy=quality_policy(),
    max_silence=timedelta(seconds=10),
    requests={request.idempotency_key: request},
    clock=lambda: at(1),
    **heads,
)
print(
    json.dumps(
        {
            "reconciled": view.reconciled,
            "reasons": view.blocking_reasons,
            "reopen": view.execution_reopen_allowed,
            "pending": str(view.pending_buy_notional),
            "evidence_hash": view.evidence_hash,
        }
    ),
    flush=True,
)
"""


def test_two_fresh_processes_reconcile_identically_and_current_stop_remains_effective(startup):
    import json
    import subprocess
    import sys
    from dataclasses import asdict

    from risk_execution.broker.paper_journal import pack

    rig, _, heads, request, _ = startup
    public = rig.ledger.parent / "child-test.pub"
    public.write_bytes(rig.public)
    spec = {
        "root": str(rig.ledger),
        "identity": asdict(rig.leases[-1].identity),
        "controls": str(rig.store.root),
        "public_key": str(public),
        "hashes": rig.hashes,
        "control_head": asdict(rig.head),
        "request": pack(request),
        "heads": {k: asdict(v) for k, v in heads.items()},
    }
    path = rig.ledger.parent / "synthetic-startup.json"
    path.write_text(json.dumps(spec))
    results = []
    for _ in range(2):
        child = subprocess.run(
            [sys.executable, "-c", CHILD, str(path)],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
        result = json.loads(child.stdout)
        assert result["reconciled"] and not result["reopen"]
        assert result["pending"] == "600"
        results.append(result)
    assert results[0] == results[1]
    rig.append("STOP", {"reason": "synthetic stop"})
    spec["control_head"] = asdict(rig.head)
    path.write_text(json.dumps(spec))
    child = subprocess.run(
        [sys.executable, "-c", CHILD, str(path)],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    result = json.loads(child.stdout)
    assert not result["reconciled"] and not result["reopen"]
    assert result["reasons"] == ["AUTHORITY_DENIED"]
