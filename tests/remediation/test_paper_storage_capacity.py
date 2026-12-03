"""Storage capacity, checkpoint reuse and durable safety cancellation."""

import json
import tracemalloc

import pytest

from shared.versioning.atomic_json import write_json_atomic
from simulation.paper_settlement import PaperSettlementCoordinator
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_settlement_recovery import rig as rig
from tests.unit._lifecycle_helpers import RRV


def test_atomic_json_large_journal_preserves_bytes_with_bounded_transient_memory(tmp_path):
    document = {
        "records": [
            {
                "sequence": i,
                "body": {"values": list(range(20)), "unicode": "₹", "payload": "x" * 128},
            }
            for i in range(10000)
        ]
    }
    path = tmp_path / "large.json"
    tracemalloc.start()
    try:
        write_json_atomic(path, document)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < 8 * 1024 * 1024, f"JSON serialization transient peak: {peak}"
    assert path.read_bytes() == json.dumps(
        document,
        sort_keys=True,
        indent=1,
        allow_nan=False,
    ).encode("utf-8")


def test_identical_settlement_checkpoint_preserves_head_bytes_and_capacity(rig):
    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    coordinator._save()
    head = coordinator.head
    before = coordinator._store.path.read_bytes()
    coordinator._save()
    assert coordinator.head == head
    assert coordinator._store.path.read_bytes() == before


def test_noop_checkpoint_still_refuses_changed_storage(rig):
    from simulation.paper_settlement import SettlementError

    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    coordinator._save()
    coordinator._store.path.write_text("{}")
    with pytest.raises(SettlementError):
        coordinator._save()


def test_failed_json_encoding_keeps_previous_complete_document(tmp_path):
    path = tmp_path / "existing.json"
    write_json_atomic(path, {"keep": True})
    before = path.read_bytes()
    with pytest.raises(ValueError):
        write_json_atomic(path, {"prefix": list(range(100)), "invalid": float("nan")})
    assert path.read_bytes() == before
    assert list(tmp_path.glob("*.tmp")) == []


def test_changed_broker_prefix_is_retained_even_with_same_financial_state(rig):
    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    coordinator._save()
    head = coordinator.head
    broker.heartbeat(rig.now)
    coordinator._save()
    assert coordinator.head.sequence == head.sequence + 1
    assert coordinator._store.document["records"][-1]["body"]["broker_head"]["sequence"] > 0


def test_cancel_all_retains_one_batch_intent_and_recovers_every_order(rig):
    from domain.models.enums import OrderState
    from simulation.paper_settlement import inspect_settlement_recovery
    from tests.slice13c.test_internal_paper_broker import at, lv, tick
    from tests.unit._lifecycle_helpers import decision, request_for

    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    requests = {}
    for quantity in (10, 11):
        approval = decision(quantity)
        request = request_for(approval, quantity, key=f"batch-{quantity}", inst="RELIANCE")
        coordinator.submit(request, approval)
        requests[request.idempotency_key] = request
    rig.now = at(1)
    coordinator.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    before_finances = broker.ledger_snapshot()
    before = broker.journal_head
    statuses = coordinator.cancel_all()
    assert len(statuses) == 2
    assert all(s.state is OrderState.CANCELLED for s in statuses)
    assert broker.journal_head.sequence == before.sequence + 2
    assert broker.ledger_snapshot() == before_finances
    broker_head, settlement_head = broker.journal_head, coordinator.head
    rig.leases[-1].close()
    view = inspect_settlement_recovery(
        rig.ledger,
        rig.leases[-1].identity,
        rig.config,
        rig.model(),
        broker_minimum_head=broker_head,
        settlement_minimum_head=settlement_head,
        requests=requests,
        expected_risk_rule_version_id=RRV,
        clock=lambda: rig.now,
    )
    histories = view.lifecycle_snapshot()["body"]["records"]
    assert len(histories) == 2
    assert all(r["history"][-1]["to"] == OrderState.CANCELLED.value for r in histories)
    assert view.active_requests() == ()
    assert len(view.get_fills()) == 1
    assert not view.execution_reopen_allowed


def test_interrupted_cancel_batch_keeps_open_intent_and_refuses_recovery(rig, monkeypatch):
    from risk_execution.broker.adapters.durable_paper import inspect_paper_recovery
    from risk_execution.broker.adapters.paper_internal import InternalPaperBroker
    from risk_execution.broker.paper_journal import PaperRecoveryError
    from tests.unit._lifecycle_helpers import decision, request_for

    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    for quantity in (10, 11):
        approval = decision(quantity)
        coordinator.submit(
            request_for(approval, quantity, key=f"interrupt-{quantity}", inst="RELIANCE"), approval
        )
    before_head, before_finances = broker.journal_head, broker.ledger_snapshot()
    original = InternalPaperBroker.cancel_order
    calls = []

    def interrupted(*args):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("synthetic interruption between cancellations")
        return original(*args)

    monkeypatch.setattr(InternalPaperBroker, "cancel_order", interrupted)
    with pytest.raises(RuntimeError, match="synthetic interruption"):
        coordinator.cancel_all()
    assert broker.ledger_snapshot() == before_finances
    path = rig.ledger / "paper-execution.json"
    records = json.loads(path.read_bytes())["records"]
    assert len(records) == before_head.sequence + 1
    assert records[-1]["body"]["payload"]["operation"] == "CANCEL_ALL"
    rig.leases[-1].close()
    with pytest.raises(PaperRecoveryError):
        inspect_paper_recovery(
            rig.ledger, rig.leases[-1].identity, rig.config, rig.model(), minimum_head=before_head
        )


def test_safety_batch_cancels_after_ttl_without_expiring_or_filling(rig):
    from dataclasses import replace
    from decimal import Decimal

    from domain.models.enums import OrderState
    from governance.config.paper_authority import PaperSessionAuthority
    from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
    from tests.slice13c.test_internal_paper_broker import at
    from tests.unit._lifecycle_helpers import decision, request_for

    rig.config = replace(
        rig.config, assumptions=replace(rig.config.assumptions, order_ttl_seconds=Decimal(2))
    )
    rig.scope["authorization_id"] = "batch-ttl"
    rig.scope["configuration_hashes"]["broker"] = DurablePaperBroker.configuration_hash(
        rig.config, rig.model()
    )
    rig.append("AUTHORIZE", rig.scope)
    rig.authority = lambda: PaperSessionAuthority(
        rig.store, "batch-ttl", "session-1", rig.hashes, rig.head
    )
    broker, _ = rig.broker()
    coordinator = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    approval = decision(10)
    coordinator.submit(request_for(approval, 10, key="late-cancel", inst="RELIANCE"), approval)
    before = broker.ledger_snapshot()
    rig.now = at(3)
    result = coordinator.cancel_all()
    assert len(result) == 1
    assert result[0].state is OrderState.CANCELLED
    assert broker.ledger_snapshot() == before
    assert broker.paper_fills == []
