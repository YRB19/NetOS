"""Rebuild broker, lifecycle and portfolio; never grant session reopening."""

import pytest

from simulation.paper_settlement import PaperSettlementCoordinator, inspect_settlement_recovery
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_execution_journal import JournalRig
from tests.slice13c.test_internal_paper_broker import at, lv, tick
from tests.unit._lifecycle_helpers import RRV, decision, request_for


@pytest.fixture
def rig(tmp_path, operator_key):
    value = JournalRig(tmp_path / "controls", operator_key)
    value.append("AUTHORIZE", value.scope)
    yield value
    value.close()


def test_fill_before_lifecycle_ingestion_recovers_and_settles_once(rig):
    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    approval = decision(10)
    request = request_for(approval, 10, key="paper-recovery", inst="RELIANCE")
    coordinator.submit(request, approval)
    receipt = coordinator.head
    rig.now = at(1)
    reports = broker.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    broker_head = broker.journal_head
    rig.leases[-1].close()
    recovered = inspect_settlement_recovery(
        rig.ledger,
        rig.leases[-1].identity,
        rig.config,
        rig.model(),
        broker_minimum_head=broker_head,
        settlement_minimum_head=receipt,
        requests={request.idempotency_key: request},
        expected_risk_rule_version_id=RRV,
        clock=lambda: rig.now,
    )
    assert recovered.portfolio_snapshot()["body"]["holdings"]["RELIANCE"]["quantity"] == 4
    assert recovered.approval_bindings() == {approval.risk_decision_id: request.idempotency_key}
    assert recovered.get_fills() == reports
    assert recovered.accounting_reconciled


def setup_order(rig, *, quantity=10):
    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    approval = decision(quantity)
    request = request_for(approval, quantity, key="settlement-order", inst="RELIANCE")
    coordinator.submit(request, approval)
    return broker, coordinator, request, approval


def inspect(rig, request, broker_head, settlement_head, **overrides):
    arguments = dict(
        broker_minimum_head=broker_head,
        settlement_minimum_head=settlement_head,
        requests={request.idempotency_key: request},
        expected_risk_rule_version_id=RRV,
        clock=lambda: rig.now,
    )
    arguments.update(overrides)
    return inspect_settlement_recovery(
        rig.ledger, rig.leases[-1].identity, rig.config, rig.model(), **arguments
    )


class Crash(BaseException):
    pass


@pytest.mark.parametrize("boundary", ["before-portfolio", "before-applied-receipt"])
def test_crash_during_settlement_preserves_exactly_once_booking(rig, monkeypatch, boundary):
    from decimal import Decimal

    from simulation.paper_settlement import SettlementError

    broker, coordinator, request, approval = setup_order(rig)
    anchor = coordinator.head
    if boundary == "before-portfolio":
        monkeypatch.setattr(
            coordinator._portfolio, "apply_fill", lambda *a, **k: (_ for _ in ()).throw(Crash())
        )
    else:
        monkeypatch.setattr(
            coordinator._manager,
            "mark_portfolio_applied",
            lambda *a, **k: (_ for _ in ()).throw(Crash()),
        )
    rig.now = at(1)
    with pytest.raises(Crash):
        coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head = broker.journal_head
    with pytest.raises(SettlementError, match="poisoned"):
        coordinator.heartbeat(rig.now)
    rig.leases[-1].close()
    recovered = inspect(rig, request, head, anchor)
    body = recovered.portfolio_snapshot()["body"]
    assert body["transaction_count"] == 1
    assert body["holdings"]["RELIANCE"]["quantity"] == 4
    assert Decimal(body["cash"]) == broker.ledger_snapshot()["cash"]
    assert recovered.approval_bindings() == {approval.risk_decision_id: request.idempotency_key}
    assert len(recovered.lifecycle_snapshot()["body"]["portfolio_applied"]) == 1
    assert not recovered.execution_reopen_allowed
    again = inspect(rig, request, head, anchor)
    assert again.portfolio_snapshot() == recovered.portfolio_snapshot()


def test_ordinary_checkpoint_replay_cannot_consume_the_approval_again(rig):
    from risk_execution.order_lifecycle import ApprovalError, OrderLifecycleManager

    broker, coordinator, request, approval = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    broker_head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    recovered = inspect(rig, request, broker_head, anchor)
    manager = OrderLifecycleManager.restore(
        recovered.lifecycle_snapshot(), lambda: rig.now, {request.idempotency_key: request}
    )

    class NeverSubmit:
        def place_order(self, *a):
            pytest.fail("approval reuse reached broker")

    changed = request_for(approval, 10, key="same-approval-new-order", inst="RELIANCE")
    with pytest.raises(ApprovalError, match="already consumed"):
        manager.submit(changed, approval, NeverSubmit(), None)


def test_actual_cross_order_execution_sequence_controls_settlement(rig):
    from decimal import Decimal

    from domain.models.enums import Action

    broker, coordinator, buy, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    approval = decision(2)
    sell = request_for(approval, 2, side=Action.SELL, key="sell-before-next-buy", inst="RELIANCE")
    coordinator.submit(sell, approval)
    rig.now = at(2)
    coordinator.on_tick(tick(2, [lv(2, 120, 3, 150)]), now=rig.now)
    head, anchor = broker.journal_head, coordinator.head
    reports = broker.execution_fills()
    assert [r.idempotency_key for r in reports] == [
        buy.idempotency_key,
        sell.idempotency_key,
        buy.idempotency_key,
    ]
    assert [r.idempotency_key for r in broker.get_fills(broker.authenticate())] != [
        r.idempotency_key for r in reports
    ]
    rig.leases[-1].close()
    recovered = inspect(
        rig, buy, head, anchor, requests={buy.idempotency_key: buy, sell.idempotency_key: sell}
    )
    body = recovered.portfolio_snapshot()["body"]
    assert Decimal(body["realized_pnl_gross"]) == 40
    assert Decimal(body["holdings"]["RELIANCE"]["cost_basis"]) == 650
    assert body["holdings"]["RELIANCE"]["quantity"] == 5
    assert body["transaction_count"] == 3


def test_stop_after_partial_fill_settles_original_effect_and_cancels_remainder(rig):
    from domain.models.enums import OrderState

    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    rig.append("STOP", {"reason": "test shutdown"})
    rig.now = at(2)
    assert coordinator.on_tick(tick(2, [lv(100, 100, 100, 100)]), now=rig.now) == ()
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    recovered = inspect(rig, request, head, anchor)
    assert recovered.portfolio_snapshot()["body"]["transaction_count"] == 1
    history = recovered.lifecycle_snapshot()["body"]["records"][0]["history"]
    assert history[-1]["to"] == OrderState.CANCELLED.value


def test_outside_broker_changes_are_not_silently_adopted_by_live_coordinator(rig):
    from simulation.paper_settlement import SettlementError

    broker, coordinator, _, _ = setup_order(rig)
    rig.now = at(1)
    broker.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    with pytest.raises(SettlementError, match="outside settlement"):
        coordinator.heartbeat(rig.now)


def test_missing_original_request_or_wrong_risk_version_refuses_recovery(rig):
    from simulation.paper_settlement import SettlementRecoveryError

    broker, coordinator, request, _ = setup_order(rig)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    with pytest.raises(SettlementRecoveryError):
        inspect(rig, request, head, anchor, requests={})
    with pytest.raises(SettlementRecoveryError):
        inspect(rig, request, head, anchor, expected_risk_rule_version_id="different-risk-version")


def test_coordinator_rejects_an_existing_or_used_ledger(rig):
    from simulation.paper_settlement import SettlementError

    broker, coordinator, _, _ = setup_order(rig)
    with pytest.raises(SettlementError, match="new unused"):
        PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    assert coordinator.head.sequence > 0


def test_fill_and_approval_evidence_are_read_only_copies(rig):
    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    recovered = inspect(rig, request, head, anchor)
    recovered.portfolio_snapshot()["body"]["holdings"].clear()
    recovered.lifecycle_snapshot()["body"]["approvals"].clear()
    recovered.approval_bindings().clear()
    assert recovered.portfolio_snapshot()["body"]["holdings"]
    assert recovered.approval_bindings()
    assert not hasattr(recovered, "submit")
    assert not hasattr(recovered, "on_tick")


def test_inspection_does_not_rewrite_evidence_or_allow_new_ownership(rig):
    from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired
    from simulation.paper_settlement import FILENAME

    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    before = {
        name: (rig.ledger / name).read_bytes()
        for name in (FILENAME, "paper-execution.json", "session-owner.json")
    }
    result = inspect(rig, request, head, anchor)
    assert result.accounting_reconciled
    assert before == {name: (rig.ledger / name).read_bytes() for name in before}
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, rig.leases[-1].identity)


@pytest.mark.parametrize(
    "damage", ["missing", "truncated", "duplicate-field", "symlink", "fifo", "oversized", "tail"]
)
def test_invalid_settlement_storage_never_yields_reconciliation(rig, damage):
    import json
    import os

    from simulation import paper_settlement as module

    broker, coordinator, request, _ = setup_order(rig)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    path = rig.ledger / module.FILENAME
    data = path.read_bytes()
    if damage == "missing":
        path.unlink()
    elif damage == "truncated":
        path.write_bytes(data[:-10])
    elif damage == "duplicate-field":
        path.write_text('{"policy": "first", "policy": "second"}')
    elif damage == "symlink":
        other = path.with_name("copy.json")
        other.write_bytes(data)
        path.unlink()
        path.symlink_to(other)
    elif damage == "fifo":
        path.unlink()
        os.mkfifo(path)
    elif damage == "oversized":
        path.write_bytes(b" " * (module.MAX_BYTES + 1))
    elif damage == "tail":
        document = json.loads(data)
        document["records"].pop()
        path.write_text(json.dumps(document))
    with pytest.raises(module.SettlementRecoveryError):
        inspect(rig, request, head, anchor)


@pytest.mark.parametrize(
    "damage", ["approval", "duplicate-record", "money", "applied-receipt", "foreign-broker"]
)
def test_rehashed_semantic_mismatch_is_not_accepted_as_joint_recovery(rig, damage):
    import json

    from shared.versioning.content_hash import hash_json_stable
    from simulation import paper_settlement as module

    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head, anchor = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    path = rig.ledger / module.FILENAME
    document = json.loads(path.read_text())
    last = document["records"][-1]
    body = last["body"]
    if damage == "approval":
        body["lifecycle"]["body"]["approvals"] = {}
    elif damage == "duplicate-record":
        body["lifecycle"]["body"]["records"] *= 2
    elif damage == "money":
        body["portfolio"]["body"]["cash"] = "999999"
    elif damage == "applied-receipt":
        body["portfolio"]["body"]["applied_fills"] = []
    elif damage == "foreign-broker":
        body["broker_head"]["digest"] = "f" * 64
    for name in ("lifecycle", "portfolio"):
        body[name]["checksum"] = hash_json_stable(body[name]["body"])
    last["digest"] = module.digest(body)
    path.write_text(json.dumps(document))
    # A stale anchor deliberately permits examining the changed last event.
    from risk_execution.broker.paper_journal import JournalHead

    prior = document["records"][-2]
    anchor = JournalHead(prior["body"]["sequence"], prior["digest"])
    with pytest.raises(module.SettlementRecoveryError):
        inspect(rig, request, head, anchor)


def test_unknown_broker_order_cannot_be_adopted_from_its_key(rig):
    from simulation.paper_settlement import SettlementRecoveryError
    from tests.slice13c.test_internal_paper_broker import req

    broker, coordinator, request, _ = setup_order(rig)
    anchor = coordinator.head
    broker.place_order(broker.authenticate(), req("foreign-to-lifecycle"))
    head = broker.journal_head
    rig.leases[-1].close()
    with pytest.raises(SettlementRecoveryError, match="original lifecycle intent"):
        inspect(rig, request, head, anchor)


@pytest.mark.parametrize(
    "failure_stage",
    ["pre-order", "post-order", "lifecycle-fill", "portfolio-fill", "applied-receipt"],
)
@pytest.mark.parametrize("after_replace", [False, True])
def test_checkpoint_write_failures_halt_and_recover_without_duplicate_effect(
    rig, monkeypatch, failure_stage, after_replace
):
    from simulation import paper_settlement as module

    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    approval = decision(10)
    request = request_for(approval, 10, key="fault-boundary", inst="RELIANCE")
    anchor = coordinator.head
    original = module._sync_write
    fired = False

    def write(path, document):
        nonlocal fired
        body = document["records"][-1]["body"]
        records = body["lifecycle"]["body"]["records"]
        portfolio = body["portfolio"]["body"]["applied_fills"]
        applied = body["lifecycle"]["body"]["portfolio_applied"]
        match = (
            bool(records)
            and {
                "pre-order": records[0]["submission"] == "APPROVED_NOT_SENT",
                "post-order": records[0]["submission"] == "ACCEPTED"
                and not records[0]["applied_fills"],
                "lifecycle-fill": bool(records[0]["applied_fills"]) and not portfolio,
                "portfolio-fill": bool(portfolio) and not applied,
                "applied-receipt": bool(applied),
            }[failure_stage]
        )
        if match and not fired:
            fired = True
            if after_replace:
                original(path, document)
            raise OSError("synthetic combined-checkpoint failure")
        original(path, document)

    monkeypatch.setattr(module, "_sync_write", write)
    try:
        coordinator.submit(request, approval)
        rig.now = at(1)
        coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    except Exception:
        assert fired
    else:
        pytest.fail("write failure was silently acknowledged")
    with pytest.raises(module.SettlementError, match="poisoned"):
        coordinator.heartbeat(rig.now)
    head = broker.journal_head
    rig.leases[-1].close()
    recovered = inspect(rig, request, head, anchor)
    body = recovered.portfolio_snapshot()["body"]
    expected = 0 if failure_stage in ("pre-order", "post-order") else 1
    assert body["transaction_count"] == expected
    assert len(recovered.get_fills()) == expected
    # Before the pre-order write reached storage no approval was admitted; otherwise
    # its intent is permanent even if the broker never received the order.
    consumed = failure_stage != "pre-order" or after_replace
    assert bool(recovered.approval_bindings()) is consumed


def test_combined_checkpoint_capacity_stops_before_order_placement(rig, monkeypatch):
    from simulation import paper_settlement as module

    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    monkeypatch.setattr(module, "MAX_RECORDS", 1)
    approval = decision(10)
    request = request_for(approval, 10, key="no-capacity", inst="RELIANCE")
    from risk_execution.order_lifecycle.checkpoint import CheckpointError

    with pytest.raises(CheckpointError):
        coordinator.submit(request, approval)
    assert broker.request_bindings() == {}
    with pytest.raises(module.SettlementError, match="poisoned"):
        coordinator.heartbeat(rig.now)


CHILD = r"""
import json, sys
from pathlib import Path
from decimal import Decimal
from dataclasses import asdict
from domain.models.enums import RiskVerdict
from domain.models.risk_decision import RiskDecision, RiskCheckResult
from governance.config.paper_authority import (
    ControlHead, OperatorControlStore, PaperSessionAuthority,
)
from governance.config.paper_session import (
    PaperSessionIdentity, PaperSessionLease, SessionRecoveryRequired,
)
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig
from risk_execution.broker.paper_journal import (
    JournalHead, read_execution_journal, unpack_input,
)
from shared.costs.neutral import IndiaNeutralCostModel
from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2
from simulation import paper_settlement as module
from tests.slice13c.test_internal_paper_broker import A0, TEST_QUOTE_POLICY, at, tick, lv
spec = json.loads(Path(sys.argv[1]).read_text())
mode = sys.argv[2]
root = Path(spec['root'])
identity = PaperSessionIdentity(**spec['identity'])
request = unpack_input(spec['request'])
config = InternalPaperConfig(
    'synthetic-governed', Decimal(1000000), A0, quote_policy=TEST_QUOTE_POLICY)
model = IndiaNeutralCostModel(V2.version_id)
risk_version = spec['risk_version']
if mode == 'inspect':
    view = module.inspect_settlement_recovery(
        root, identity, config, model,
        broker_minimum_head=JournalHead(**spec['broker_head']),
        settlement_minimum_head=JournalHead(**spec['settlement_head']),
        requests={request.idempotency_key: request},
        expected_risk_rule_version_id=risk_version, clock=lambda: at(10))
    result = {'fills': len(view.get_fills()), 'portfolio': view.portfolio_snapshot(),
              'approvals': view.approval_bindings(), 'reopen': view.execution_reopen_allowed,
              'reconciled': view.accounting_reconciled}
    from datetime import timedelta
    from simulation.paper_reservations import ReferenceMark
    pending = view.pending_reservations(
        {'RELIANCE': ReferenceMark(Decimal(100), at(10), 'synthetic-mark')},
        evaluated_at=at(10), max_price_age=timedelta(seconds=5))
    result['pending'] = {
        'notional': str(pending.pending_buy_notional),
        'quantity': sum(p.quantity for p in pending.pending_intents),
        'reopen': pending.execution_reopen_allowed,
        'halts': list(pending.active_halt_ids),
    }
    try:
        unexpected = PaperSessionLease.acquire(root, identity)
    except SessionRecoveryRequired:
        result['restart_blocked'] = True
    else:
        unexpected.close()
        result['restart_blocked'] = False
    print(json.dumps(result), flush=True)
    sys.exit(0)
store = OperatorControlStore(
    Path(spec['controls']), Path(spec['public_key']).read_bytes(), 'test-operator')
authority = PaperSessionAuthority(
    store, 'grant-1', 'session-1', spec['hashes'], ControlHead(**spec['control_head']))
clock = [at(0)]
lease = PaperSessionLease.acquire(root, identity)
broker = DurablePaperBroker(
    config, model, authority=authority, clock=lambda: clock[0], lease=lease)
coordinator = module.PaperSettlementCoordinator(broker, risk_version, clock=lambda: clock[0])
approval = RiskDecision(
    'candidate_synthetic', (RiskCheckResult('RR-1', True, 'test-only approval'),),
    RiskVerdict.APPROVE, risk_version, approved_qty=10,
    risk_decision_id=request.risk_decision_id)

def ready():
    _, broker_head = read_execution_journal(root, identity)
    _, settlement_head = module._read(root, identity, risk_version)
    print(json.dumps({'ready': True, 'broker_head': asdict(broker_head),
                      'settlement_head': asdict(settlement_head)}), flush=True)
    sys.stdin.readline()
    raise RuntimeError('test child must be killed at boundary')

original_write = module._sync_write

def pause_write(path, document):
    original_write(path, document)
    body = document['records'][-1]['body']
    records = body['lifecycle']['body']['records']
    if not records:
        return
    fills = records[0]['applied_fills']
    pf = body['portfolio']['body']['applied_fills']
    applied = body['lifecycle']['body']['portfolio_applied']
    if mode == 'after-intent' and body['broker_head']['sequence'] == 0:
        ready()
    if mode == 'after-lifecycle-fill' and fills and not pf:
        ready()
    if mode == 'after-portfolio-fill' and pf and not applied:
        ready()
    if mode == 'after-applied-receipt' and pf and applied:
        ready()

original_step = broker._execution_step

def pause_step(kind, payload, operation, permit=None):
    result = original_step(kind, payload, operation, permit)
    if mode == 'after-order' and kind == 'PLACE':
        ready()
    if mode == 'after-broker-fill' and kind == 'TICK':
        ready()
    return result

module._sync_write = pause_write
broker._execution_step = pause_step
coordinator.submit(request, approval)
clock[0] = at(1)
coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=clock[0])
raise RuntimeError('test child failed to reach boundary')
"""


@pytest.mark.parametrize(
    "boundary",
    [
        "after-intent",
        "after-order",
        "after-broker-fill",
        "after-lifecycle-fill",
        "after-portfolio-fill",
        "after-applied-receipt",
    ],
)
def test_sigkill_then_fresh_joint_reconstruction_at_each_settlement_boundary(rig, boundary):
    import json
    import select
    import subprocess
    import sys
    from dataclasses import asdict

    from governance.config.paper_session import PaperSessionLease
    from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
    from risk_execution.broker.paper_journal import PaperExecutionJournal, pack

    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), rig.authority())
    PaperSessionLease.initialize(rig.ledger, identity)
    PaperExecutionJournal.initialize(rig.ledger, identity)
    approval = decision(10)
    request = request_for(approval, 10, key="process-recovery", inst="RELIANCE")
    public = rig.ledger.parent / "child-test.pub"
    public.write_bytes(rig.public)
    spec = {
        "root": str(rig.ledger),
        "identity": asdict(identity),
        "controls": str(rig.store.root),
        "public_key": str(public),
        "control_head": asdict(rig.head),
        "hashes": rig.hashes,
        "risk_version": RRV,
        "request": pack(request),
    }
    payload = rig.ledger.parent / "synthetic-recovery.json"
    payload.write_text(json.dumps(spec))
    process = subprocess.Popen(
        [sys.executable, "-c", CHILD, str(payload), boundary],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        readable, _, _ = select.select([process.stdout], [], [], 15)
        assert readable, "child did not reach settlement crash boundary"
        line = process.stdout.readline()
        if not line:
            _, error = process.communicate(timeout=5)
            pytest.fail("child exited before crash boundary: " + error)
        ready = json.loads(line)
        assert ready.pop("ready")
        process.kill()
        process.communicate(timeout=5)
        assert process.returncode < 0
        spec.update(ready)
        payload.write_text(json.dumps(spec))
        snapshots = []
        for _ in range(2):
            child = subprocess.run(
                [sys.executable, "-c", CHILD, str(payload), "inspect"],
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            result = json.loads(child.stdout)
            assert result["reconciled"] and result["restart_blocked"]
            assert not result["reopen"]
            assert result["approvals"] == {approval.risk_decision_id: request.idempotency_key}
            expected_fills = 0 if boundary in ("after-intent", "after-order") else 1
            assert result["fills"] == expected_fills
            expected_pending = 0 if boundary == "after-intent" else 10 - 4 * expected_fills
            assert result["pending"]["quantity"] == expected_pending
            assert result["pending"]["notional"] == str(expected_pending * 100)
            assert not result["pending"]["reopen"]
            if boundary == "after-intent":
                assert result["pending"]["halts"]
            body = result["portfolio"]["body"]
            assert body["transaction_count"] == expected_fills
            if expected_fills:
                assert body["holdings"]["RELIANCE"]["quantity"] == 4
            snapshots.append(result["portfolio"])
        assert snapshots[0] == snapshots[1]
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=5)


def test_observed_checkpoint_rollback_poisoning_precedes_any_new_fill(rig):
    from simulation import paper_settlement as module

    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    path = rig.ledger / module.FILENAME
    before = path.read_bytes()
    approval = decision(10)
    request = request_for(approval, 10, key="live-rollback", inst="RELIANCE")
    coordinator.submit(request, approval)
    current = path.read_bytes()
    path.write_bytes(before)
    rig.now = at(1)
    with pytest.raises(module.SettlementError, match="rolled back"):
        coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    path.write_bytes(current)
    with pytest.raises(module.SettlementError, match="poisoned"):
        coordinator.heartbeat(rig.now)
    assert broker.execution_fills() == ()


def test_strict_directory_fsync_failure_stops_before_submission(rig, monkeypatch):
    from risk_execution.order_lifecycle.checkpoint import CheckpointError
    from simulation import paper_settlement as module

    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    approval = decision(10)
    request = request_for(approval, 10, key="strict-sync", inst="RELIANCE")

    def fail(root):
        raise OSError("synthetic mandatory directory fsync failure")

    monkeypatch.setattr(module, "_sync_directory", fail)
    with pytest.raises(CheckpointError):
        coordinator.submit(request, approval)
    assert broker.request_bindings() == {}
    with pytest.raises(module.SettlementError, match="poisoned"):
        coordinator.heartbeat(rig.now)


def test_self_consistent_foreign_portfolio_cannot_override_broker_economics(rig):
    import json
    from decimal import Decimal

    from research.harness.portfolio import ResearchPortfolio
    from risk_execution.broker.paper_journal import JournalHead
    from simulation import paper_settlement as module

    broker, coordinator, request, _ = setup_order(rig)
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head = broker.journal_head
    report = broker.execution_fills()[0]
    rig.leases[-1].close()
    path = rig.ledger / module.FILENAME
    document = json.loads(path.read_text())
    forged = ResearchPortfolio(Decimal(rig.config.initial_cash_inr))
    forged.apply_fill(
        report.fill.fill_id,
        "RELIANCE",
        "BUY",
        4,
        Decimal(100),
        report.charges.total_cost + 1,
        order_id=report.fill.order_id,
    )
    event = document["records"][-1]
    event["body"]["portfolio"] = forged.snapshot()
    event["digest"] = module.digest(event["body"])
    path.write_text(json.dumps(document))
    previous = document["records"][-2]
    anchor = JournalHead(previous["body"]["sequence"], previous["digest"])
    with pytest.raises(module.SettlementRecoveryError, match="broker economics"):
        inspect(rig, request, head, anchor)
