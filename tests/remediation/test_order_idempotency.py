"""F09: a client key binds one immutable request, never a changed order."""

from dataclasses import replace
from decimal import Decimal

import pytest

from domain.models.enums import Action, OrderState
from domain.models.order_request import OrderType
from risk_execution.broker.interface import BrokerRequestError, IdempotencyConflict
from risk_execution.order_lifecycle import (
    EventStatus,
    OrderLifecycleManager,
    SubmissionStatus,
    SubmitOutcome,
    UnresolvedSubmission,
    event_from_fill_report,
)
from risk_execution.order_lifecycle.checkpoint import CheckpointStore
from tests.slice13c.test_internal_paper_broker import broker as paper_broker
from tests.slice13c.test_internal_paper_broker import lv, tick
from tests.unit._lifecycle_helpers import RRV, Rig, decision, request_for
from tests.unit.test_simulated_broker import T0, T1, A, broker, req

CHANGES = [
    {"instrument_id": "OTHER"},
    {"side": Action.SELL},
    {"quantity": 11},
    {"order_type": OrderType.LIMIT, "limit_price": 50},
    {"risk_decision_id": "different-approval"},
]


def test_broker_refuses_changed_quantity_under_existing_key():
    adapter, session = broker()
    request = req(qty=10)
    original = adapter.place_order(session, request)
    with pytest.raises(BrokerRequestError):
        adapter.place_order(session, replace(request, quantity=20))
    assert adapter.get_order_status(session, original.broker_order_id) == original


def test_lifecycle_refuses_changed_quantity_under_existing_key():
    rig = Rig()
    request, approval, _ = rig.submit(qty=10)
    with pytest.raises(BrokerRequestError):
        rig.mgr.submit(replace(request, quantity=20), approval, rig.broker, rig.session)


@pytest.mark.parametrize("factory", [broker, paper_broker])
@pytest.mark.parametrize("changes", CHANGES)
def test_each_order_term_is_bound_in_both_brokers(factory, changes):
    adapter, session = factory()
    request = req(qty=10)
    original = adapter.place_order(session, request)
    ledger = adapter.ledger_snapshot()
    with pytest.raises(IdempotencyConflict):
        adapter.place_order(session, replace(request, **changes))
    assert adapter.get_order_status(session, original.broker_order_id) == original
    assert adapter.ledger_snapshot() == ledger
    assert len(adapter.order_statuses(session)) == 1
    assert adapter.duplicate_submissions == 0
    assert adapter.conflicting_submissions == 1
    retry = adapter.place_order(session, replace(request, quantity=10.0))
    assert retry == replace(original, duplicate=True)


@pytest.mark.parametrize("factory", [broker, paper_broker])
@pytest.mark.parametrize("price", [49, 50.00000000001])
def test_limit_price_is_bound_even_for_an_original_rejected_order(factory, price):
    adapter, session = factory()
    request = replace(req(qty=10), order_type=OrderType.LIMIT, limit_price=50)
    original = adapter.place_order(session, request)
    assert original.state is OrderState.REJECTED
    with pytest.raises(IdempotencyConflict):
        adapter.place_order(session, replace(request, limit_price=price))
    assert adapter.place_order(session, replace(request)).state is OrderState.REJECTED


@pytest.mark.parametrize(
    "changes",
    CHANGES[:3]
    + [{"order_type": OrderType.MARKET, "limit_price": None}]
    + CHANGES[4:]
    + [{"limit_price": 51}],
)
@pytest.mark.parametrize("restored", [False, True])
def test_lifecycle_checks_every_term_before_duplicate_return_or_resend(changes, restored):
    rig = Rig()
    # A LIMIT request is rejected by the broker, but still permanently binds its key.
    approval = decision(10)
    request = replace(
        req(qty=10),
        risk_decision_id=approval.risk_decision_id,
        order_type=OrderType.LIMIT,
        limit_price=50,
    )
    result = rig.mgr.submit(request, approval, rig.broker, rig.session)
    original_state = result.record.order.state
    if restored:
        rig.mgr = OrderLifecycleManager.restore(
            rig.mgr.snapshot(), lambda: T0, {request.idempotency_key: replace(request)}
        )
    with pytest.raises(IdempotencyConflict):
        rig.mgr.submit(replace(request, **changes), approval, rig.broker, rig.session)
    assert rig.broker.duplicate_submissions == 0  # never reached the broker
    assert rig.broker.conflicting_submissions == 0
    assert rig.mgr.record(request.idempotency_key).request == request
    assert rig.mgr.record(request.idempotency_key).order.state is original_state
    assert rig.mgr.active_halts()[0].code == "IDEMPOTENCY_CONFLICT"
    assert not rig.mgr.can_submit()[0]
    retry = rig.mgr.submit(replace(request), approval, rig.broker, rig.session)
    assert retry.outcome is SubmitOutcome.DUPLICATE_NOT_RESENT


@pytest.mark.parametrize("status", ["accepted", "uncertain", "filled", "cancelled"])
def test_changed_retry_after_restore_preserves_original_order_and_accounting(status, tmp_path):
    rig = Rig()
    approval = decision(20)
    request = request_for(approval, qty=10)
    store = CheckpointStore(tmp_path / "lifecycle.json")
    manager = OrderLifecycleManager(RRV, lambda: rig.now["t"], store)
    if status == "uncertain":
        rig.broker.inject_fault("FAIL_AFTER_ACCEPT")
    manager.submit(request, approval, rig.broker, rig.session)
    if status == "filled":
        for report in rig.advance(1):
            manager.apply_event(event_from_fill_report(report))
    elif status == "cancelled":
        from risk_execution.order_lifecycle import BrokerEvent, EventKind

        record = manager.record(request.idempotency_key)
        rig.broker.cancel_order(rig.session, record.order.broker_order_id)
        manager.apply_event(
            BrokerEvent(
                EventKind.CANCEL_CONFIRMED, record.order.broker_order_id, request.idempotency_key
            )
        )
    manager = OrderLifecycleManager.restore_from_store(
        store, lambda: T1, {request.idempotency_key: replace(request)}
    )
    record = manager.record(request.idempotency_key)
    state, fills = record.order.state, dict(record.applied_fills)
    ledger = rig.broker.ledger_snapshot()
    # Both quantities are within the same approval ceiling: this is a payload check.
    with pytest.raises(IdempotencyConflict):
        manager.submit(replace(request, quantity=15), approval, rig.broker, rig.session)
    assert record.order.state is state
    assert record.applied_fills == fills
    assert rig.broker.ledger_snapshot() == ledger
    again = OrderLifecycleManager.restore_from_store(
        store, lambda: T1, {request.idempotency_key: request}
    )
    assert any(h.code == "IDEMPOTENCY_CONFLICT" for h in again.active_halts())
    assert again.record(request.idempotency_key).event_log[-1]["status"] == "IDEMPOTENCY_CONFLICT"


def test_rejected_local_retry_does_not_block_real_fills_for_the_original_intent():
    rig = Rig()
    request, approval, _ = rig.submit(qty=10)
    with pytest.raises(IdempotencyConflict):
        rig.mgr.submit(replace(request, quantity=9), approval, rig.broker, rig.session)
    report = rig.advance(1)[0]
    assert rig.mgr.apply_event(event_from_fill_report(report)).status is EventStatus.APPLIED
    assert rig.mgr.record(request.idempotency_key).filled_qty == 10
    assert not rig.mgr.can_submit()[0]


def test_identical_request_does_not_accept_a_different_approval_argument():
    from risk_execution.order_lifecycle import ApprovalError

    rig = Rig()
    request, _, _ = rig.submit(qty=10)
    with pytest.raises(ApprovalError):
        rig.mgr.submit(request, decision(10), rig.broker, rig.session)
    assert rig.broker.duplicate_submissions == 0


def test_v2_snapshot_remains_readable_without_rewriting_historical_data():
    from shared.versioning.content_hash import hash_json_stable

    rig = Rig()
    request, approval, _ = rig.submit(qty=10)
    snapshot = rig.mgr.snapshot()
    snapshot["body"]["version"] = "order-lifecycle-snapshot-v2"
    snapshot["checksum"] = hash_json_stable(snapshot["body"])
    restored = OrderLifecycleManager.restore(
        snapshot, lambda: T0, {request.idempotency_key: request}
    )
    assert restored.submit(request, approval, rig.broker, rig.session).outcome is (
        SubmitOutcome.DUPLICATE_NOT_RESENT
    )


@pytest.mark.parametrize("state", ["partial", "filled", "cancelled"])
def test_conflict_after_fill_or_cancel_does_not_change_money_or_original_terms(state):
    adapter, session = paper_broker()
    request = req(qty=10)
    original = adapter.place_order(session, request)
    adapter.on_tick(tick(1, [lv(20, 49, 10 if state == "filled" else 4, 50)]))
    if state == "cancelled":
        adapter.cancel_order(session, original.broker_order_id)
    before = adapter.get_order_status(session, original.broker_order_id)
    ledger, fills = adapter.ledger_snapshot(), tuple(adapter.paper_fills)
    with pytest.raises(IdempotencyConflict):
        adapter.place_order(session, replace(request, quantity=11))
    assert adapter.place_order(session, replace(request)) == replace(before, duplicate=True)
    assert adapter.ledger_snapshot() == ledger
    assert tuple(adapter.paper_fills) == fills


@pytest.mark.parametrize("fault", ["FAIL_BEFORE_ACCEPT", "FAIL_AFTER_ACCEPT"])
def test_existing_keys_are_checked_before_faults_and_do_not_consume_them(fault):
    adapter, session = broker()
    request = req(qty=10)
    original = adapter.place_order(session, request)
    adapter.inject_fault(fault)
    with pytest.raises(IdempotencyConflict):
        adapter.place_order(session, replace(request, quantity=20))
    assert adapter.place_order(session, replace(request)).duplicate
    with pytest.raises((ConnectionError, TimeoutError)):
        adapter.place_order(session, replace(request, idempotency_key="new-key"))
    assert adapter.get_order_status(session, original.broker_order_id) == original
    count = 1 if fault == "FAIL_BEFORE_ACCEPT" else 2
    assert len(adapter.order_statuses(session)) == count


def test_lost_response_binds_payload_before_retry():
    adapter, session = broker()
    request = req(qty=10)
    adapter.inject_fault("FAIL_AFTER_ACCEPT")
    with pytest.raises(TimeoutError):
        adapter.place_order(session, request)
    with pytest.raises(IdempotencyConflict):
        adapter.place_order(session, replace(request, quantity=20))
    assert adapter.place_order(session, replace(request)).quantity == 10


def test_foreign_broker_binding_is_durable_and_cannot_be_adopted_by_key(tmp_path):
    rig = Rig()
    approval = decision(10)
    request = request_for(approval, qty=10)
    foreign = replace(request, quantity=5)
    original = rig.broker.place_order(rig.session, foreign)
    store = CheckpointStore(tmp_path / "checkpoint.json")
    manager = OrderLifecycleManager(RRV, lambda: T0, store)
    with pytest.raises(IdempotencyConflict):
        manager.submit(request, approval, rig.broker, rig.session)
    manager = OrderLifecycleManager.restore_from_store(
        store, lambda: T1, {request.idempotency_key: replace(request)}
    )
    record = manager.record(request.idempotency_key)
    assert record.submission is SubmissionStatus.IDEMPOTENCY_CONFLICT
    assert record.order.broker_order_id is None
    assert manager.active_halts()[0].code == "IDEMPOTENCY_CONFLICT"
    assert manager.recover_after_restart(rig.broker, rig.session)["resolved"] == []
    assert "nothing to resolve" in manager.resolve_uncertain_submission(
        request.idempotency_key, rig.broker, rig.session
    )
    reports = rig.broker.advance(T1, {A: Decimal(50)})
    assert reports[0].broker_order_id == original.broker_order_id
    assert manager.apply_event(event_from_fill_report(reports[0])).status is EventStatus.QUARANTINED
    assert record.filled_qty == 0
    assert manager.fills_pending_portfolio_application() == ()
    with pytest.raises(UnresolvedSubmission):
        manager.submit(request, approval, rig.broker, rig.session)


def test_restore_rejects_a_request_hidden_under_the_wrong_mapping_key():
    rig = Rig()
    request, _, _ = rig.submit(qty=10)
    with pytest.raises(ValueError, match="missing or different"):
        OrderLifecycleManager.restore(
            rig.mgr.snapshot(),
            lambda: T0,
            {request.idempotency_key: replace(request, idempotency_key="wrong-key")},
        )
