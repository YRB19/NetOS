"""Atomic lifecycle/portfolio checkpoints and read-only paper recovery (ADR-43).

This leaf composes research accounting with execution without adding an import path
between those planes. Recovery never clears a halt or grants a new session lease.
"""

from __future__ import annotations

import json
import os
import stat
from copy import deepcopy
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from domain.models.enums import OrderState
from research.harness.failures import FailureCategory, ResearchRunFailure
from research.harness.portfolio import ResearchPortfolio
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker, locked_paper_recovery
from risk_execution.broker.paper_journal import JournalHead, PaperRecoveryError
from risk_execution.order_lifecycle import (
    BrokerEvent,
    EventKind,
    OrderLifecycleManager,
    SubmitOutcome,
    event_from_fill_report,
)
from risk_execution.order_lifecycle.checkpoint import CheckpointError
from shared.costs.booking import COMPONENTS
from shared.versioning.atomic_json import write_json_atomic
from shared.versioning.content_hash import hash_bytes
from simulation.paper_reservations import reconstruct_reservations

POLICY = "paper-lifecycle-portfolio-v1"
FILENAME = "paper-settlement.json"
MAX_BYTES = 16 * 1024 * 1024
MAX_RECORD_BYTES = 1024 * 1024
MAX_RECORDS = 512
ZERO = "0" * 64


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hash_bytes(canonical_bytes(value))


class SettlementError(RuntimeError):
    """No further coordinator mutation is allowed; preserve evidence for inspection."""


class SettlementRecoveryError(SettlementError):
    """Joint accounting/approval reconstruction could not be established."""


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SettlementRecoveryError("duplicate settlement checkpoint field")
        result[key] = value
    return result


def _read(root, identity, risk_version):
    try:
        fd = os.open(Path(root) / FILENAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise SettlementRecoveryError("settlement checkpoint must be a regular file")
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise SettlementRecoveryError("settlement byte capacity exceeded")
        document = json.loads(raw, object_pairs_hook=_pairs)
        if (
            not isinstance(document, dict)
            or set(document) != {"policy", "identity", "records"}
            or document["policy"] != POLICY
            or document["identity"] != asdict(identity)
            or not isinstance(document["records"], list)
            or not 1 <= len(document["records"]) <= MAX_RECORDS
        ):
            raise SettlementRecoveryError("settlement identity/schema/capacity mismatch")
        previous = ZERO
        for seq, record in enumerate(document["records"], 1):
            if not isinstance(record, dict) or set(record) != {"body", "digest"}:
                raise SettlementRecoveryError("invalid settlement record")
            body = record["body"]
            if (
                not isinstance(body, dict)
                or set(body)
                != {
                    "sequence",
                    "previous",
                    "broker_head",
                    "risk_rule_version_id",
                    "lifecycle",
                    "portfolio",
                }
                or type(body["sequence"]) is not int
                or body["sequence"] != seq
                or body["previous"] != previous
                or record["digest"] != digest(body)
                or body["risk_rule_version_id"] != risk_version
                or len(canonical_bytes(record)) > MAX_RECORD_BYTES
            ):
                raise SettlementRecoveryError("settlement chain/configuration mismatch")
            JournalHead(**body["broker_head"])
            previous = record["digest"]
        return document, JournalHead(len(document["records"]), previous)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        raise SettlementRecoveryError(
            "settlement checkpoint is missing, corrupt or unavailable"
        ) from exc


def _sync_write(path, document):
    write_json_atomic(path, document)
    _sync_directory(path.parent)


def _sync_directory(root):
    descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class _Store:
    def __init__(self, broker, risk_version):
        self.broker, self.risk_version = broker, risk_version
        self.path = broker.ledger_root / FILENAME
        self.document = {
            "policy": POLICY,
            "identity": asdict(broker.ledger_identity),
            "records": [],
        }
        self.head = JournalHead(0, ZERO)
        self.failed = False
        broker.require_execution_owner()
        if self.path.exists() or self.path.is_symlink():
            raise SettlementError("existing settlement evidence requires offline recovery")

    def check(self):
        if self.failed:
            raise SettlementError("settlement coordinator is poisoned; recovery required")
        try:
            self.broker.require_execution_owner()
            if self.head.sequence:
                document, head = _read(
                    self.path.parent, self.broker.ledger_identity, self.risk_version
                )
                if document != self.document or head != self.head:
                    raise SettlementError("settlement evidence changed or rolled back")
            elif self.path.exists() or self.path.is_symlink():
                raise SettlementError("settlement evidence appeared before initialization")
        except Exception:
            self.failed = True
            raise

    def write(self, lifecycle, portfolio):
        self.check()
        # Check durable bytes/ownership first. Reuse an identical current state;
        # broker/feed/risk journals retain the operation evidence independently.
        if self.document["records"]:
            previous = self.document["records"][-1]["body"]
            if (
                previous["broker_head"] == asdict(self.broker.journal_head)
                and previous["lifecycle"] == lifecycle
                and previous["portfolio"] == portfolio
            ):
                return
        try:
            body = {
                "sequence": self.head.sequence + 1,
                "previous": self.head.digest,
                "broker_head": asdict(self.broker.journal_head),
                "risk_rule_version_id": self.risk_version,
                "lifecycle": deepcopy(lifecycle),
                "portfolio": deepcopy(portfolio),
            }
            record = {"body": body, "digest": digest(body)}
            document = {**self.document, "records": [*self.document["records"], record]}
            if (
                len(document["records"]) > MAX_RECORDS
                or len(canonical_bytes(record)) > MAX_RECORD_BYTES
                or len(json.dumps(document, sort_keys=True, indent=1).encode()) > MAX_BYTES
            ):
                raise SettlementError(
                    "settlement checkpoint capacity exceeded; no automatic pruning"
                )
            _sync_write(self.path, document)
        except Exception as exc:
            self.failed = True
            raise SettlementError("combined settlement checkpoint was not durable") from exc
        self.document, self.head = document, JournalHead(body["sequence"], record["digest"])


class _LifecycleCheckpoint:
    def __init__(self, owner):
        self.owner = owner

    def write(self, snapshot):
        try:
            self.owner._save(lifecycle=snapshot)
        except Exception as exc:
            raise CheckpointError("combined lifecycle/portfolio checkpoint failed") from exc


class _PortfolioCheckpoint:
    def __init__(self, owner):
        self.owner = owner
        self.path = owner._store.path

    def exists(self):
        return self.path.exists()

    def write(self, snapshot):
        try:
            self.owner._save(portfolio=snapshot)
        except Exception as exc:
            raise ResearchRunFailure(
                FailureCategory.PORTFOLIO_CHECKPOINT_ERROR,
                "combined lifecycle/portfolio checkpoint failed",
            ) from exc


class _BrokerQueries:
    """Adapt copied recovery/live queries to the existing lifecycle recovery API."""

    def __init__(self, evidence):
        self.evidence = evidence

    def get_fills(self, session, broker_order_id=None):
        return tuple(
            r
            for r in self.evidence.execution_fills()
            if broker_order_id is None or r.broker_order_id == broker_order_id
        )

    def get_order_status(self, session, broker_order_id):
        return self._statuses()[broker_order_id]

    def _statuses(self):
        if isinstance(self.evidence, DurablePaperBroker):
            return self.evidence.order_statuses(self.evidence.authenticate())
        return self.evidence.order_statuses()

    def find_order_by_client_key(self, session, key):
        request = self.evidence.request_bindings().get(key)
        if request is None:
            return None
        from risk_execution.broker.interface import broker_order_id_for_idempotency_key

        return self._statuses()[broker_order_id_for_idempotency_key(key)]


def _validate(manager, portfolio, broker):
    """Cross-check all existing effects before permitting an ephemeral recovery sweep."""
    records = manager.records()
    local = {record.key: record for record in records}
    approvals = {record.approval_id: record.key for record in records}
    snap = manager.snapshot()["body"]
    if (
        len(local) != len(records)
        or len(approvals) != len(records)
        or approvals != snap["approvals"]
        or type(snap["seq"]) is not int
        or snap["seq"] < 0
        or any(r.approval_id != r.request.risk_decision_id for r in records)
    ):
        raise SettlementRecoveryError("approval consumption/binding mismatch")
    bindings = broker.request_bindings()
    if any(key not in local or local[key].request != request for key, request in bindings.items()):
        raise SettlementRecoveryError("broker order has no matching original lifecycle intent")
    statuses = _BrokerQueries(broker)._statuses()
    for record in records:
        bid = record.order.broker_order_id
        if bid is not None and (
            bid not in statuses
            or bindings.get(record.key) != record.request
            or statuses[bid].order_id != record.order.order_id
        ):
            raise SettlementRecoveryError("lifecycle broker binding is missing or foreign")
    ordered = broker.execution_fills()
    reports = {report.fill.fill_id: report for report in ordered}
    for record in records:
        for fill in record.applied_fills.values():
            report = reports.get(fill.fill_id)
            if report is None:
                raise SettlementRecoveryError("lifecycle fill is absent from broker evidence")
            components = tuple((name, str(getattr(report.charges, name))) for name in COMPONENTS)
            if (
                report.idempotency_key != record.key
                or fill.side != record.request.side.value
                or fill.quantity != int(report.fill.quantity)
                or fill.price != Decimal(str(report.fill.price))
                or fill.charges_total != report.charges.total_cost
                or fill.charges_components != components
                or fill.schedule_version != report.charges.schedule_version
                or fill.order_id != report.fill.order_id
                or fill.via_correction
                or fill.fingerprint != event_from_fill_report(report).fingerprint()
            ):
                raise SettlementRecoveryError("lifecycle fill disagrees with broker economics")
    entries = portfolio.snapshot()["body"]["applied_fills"]
    ids = [entry["fill_id"] for entry in entries]
    if ids != [r.fill.fill_id for r in ordered[: len(ids)]]:
        raise SettlementRecoveryError("portfolio fill ledger is not an execution-order prefix")
    lifecycle_fills = {f.fill_id for r in records for f in r.applied_fills.values()}
    if not set(ids) <= lifecycle_fills or not set(snap["portfolio_applied"]) <= set(ids):
        raise SettlementRecoveryError("portfolio application receipt is missing or unbacked")
    for entry in entries:
        report = reports[entry["fill_id"]]
        request = bindings[report.idempotency_key]
        if (
            entry["instrument_id"] != request.instrument_id
            or entry["side"] != request.side.value
            or entry["quantity"] != int(report.fill.quantity)
            or Decimal(entry["price"]) != Decimal(str(report.fill.price))
            or Decimal(entry["cost"]) != report.charges.total_cost
            or entry["order_id"] != report.fill.order_id
        ):
            raise SettlementRecoveryError("portfolio fill disagrees with broker economics")
    return ordered


def _settle(manager, portfolio, broker, *, recovering):
    ordered = _validate(manager, portfolio, broker)
    adapter = _BrokerQueries(broker)
    if recovering:
        manager.recover_after_restart(adapter, None)  # lookup/replay only; never submits
    else:
        for report in ordered:
            record = manager.record(report.idempotency_key)
            if report.fill.fill_id not in record.applied_fills:
                manager.apply_event(event_from_fill_report(report))
        for bid, status in adapter._statuses().items():
            record = next(r for r in manager.records() if r.order.broker_order_id == bid)
            kind = {
                OrderState.REJECTED: EventKind.REJECTED,
                OrderState.CANCELLED: EventKind.CANCEL_CONFIRMED,
            }.get(status.state)
            if kind is not None and record.order.state is not status.state:
                manager.apply_event(BrokerEvent(kind, bid, record.key, detail=status.last_response))
    _validate(manager, portfolio, broker)
    if manager.unresolved_orders():
        raise SettlementRecoveryError(
            "lifecycle remains unresolved; operator reconciliation required"
        )
    applied = set(manager.snapshot()["body"]["portfolio_applied"])
    for report in ordered:
        record = manager.record(report.idempotency_key)
        fill = record.applied_fills.get(report.fill.fill_id)
        if fill is None:
            raise SettlementRecoveryError("broker fill was not ingested by lifecycle")
        portfolio.apply_fill(
            fill.fill_id,
            record.request.instrument_id,
            fill.side,
            fill.quantity,
            fill.price,
            fill.charges_total,
            order_id=fill.order_id,
            source=report.adapter_id,
        )
        if fill.fill_id not in applied:
            manager.mark_portfolio_applied(fill.fill_id)
            applied.add(fill.fill_id)
    _validate(manager, portfolio, broker)
    ledger = broker.ledger_snapshot()
    body = portfolio.snapshot()["body"]
    positions = {key: item["quantity"] for key, item in body["holdings"].items()}
    avg = {
        key: Decimal(item["cost_basis"]) / Decimal(item["quantity"])
        for key, item in body["holdings"].items()
    }
    if (
        portfolio.cash != ledger["cash"]
        or positions != ledger["positions"]
        or avg != ledger["avg_costs"]
    ):
        raise SettlementRecoveryError("portfolio cash/position/cost basis does not reconcile")
    for key in broker.request_bindings():
        record = manager.record(key)
        status = adapter.find_order_by_client_key(None, key)
        if record.order.state is not status.state or record.filled_qty != status.filled_quantity:
            raise SettlementRecoveryError("lifecycle terminal/filled state does not reconcile")


class PaperSettlementCoordinator:
    """Explicit new-ledger composition; no constructor/restart shortcut for used state."""

    def __init__(self, broker, expected_risk_rule_version_id, *, clock):
        if not isinstance(broker, DurablePaperBroker) or broker.journal_head.sequence != 0:
            raise SettlementError("a new unused durable paper broker is required")
        self._broker, self._clock = broker, clock
        self._store = _Store(broker, expected_risk_rule_version_id)
        self._manager = OrderLifecycleManager(
            expected_risk_rule_version_id, clock, checkpoint=_LifecycleCheckpoint(self)
        )
        self._portfolio = ResearchPortfolio(
            Decimal(broker.paper_config.initial_cash_inr), checkpoint=_PortfolioCheckpoint(self)
        )

    def _save(self, *, lifecycle=None, portfolio=None):
        self._store.write(
            lifecycle if lifecycle is not None else self._manager.snapshot(),
            portfolio if portfolio is not None else self._portfolio.snapshot(),
        )

    @property
    def head(self):
        self._store.check()
        return self._store.head

    def _require_current(self):
        self._store.check()
        expected = JournalHead(**self._store.document["records"][-1]["body"]["broker_head"])
        if self._broker.journal_head != expected:
            self._store.failed = True
            raise SettlementError("broker changed outside settlement composition")

    def _run(self, operation):
        self._require_current()
        try:
            result = operation()
            _settle(self._manager, self._portfolio, self._broker, recovering=False)
            self._save()
            return deepcopy(result)
        except BaseException:
            self._store.failed = True
            raise

    def submit(self, request, risk_decision):
        def operation():
            result = self._manager.submit(
                request, risk_decision, self._broker, self._broker.authenticate()
            )
            if result.outcome is SubmitOutcome.UNCERTAIN:
                raise SettlementError("submission outcome is uncertain; coordinator halted")
            return deepcopy(result)

        return self._run(operation)

    def on_tick(self, tick, *, now, fill_limits=None):
        kwargs = {} if fill_limits is None else {"fill_limits": fill_limits}
        return self._run(lambda: self._broker.on_tick(tick, now=now, **kwargs))

    def heartbeat(self, now):
        return self._run(lambda: self._broker.heartbeat(now))

    def cancel(self, key):
        def operation():
            record = self._manager.record(key)
            if record is None or record.order.broker_order_id is None:
                raise SettlementError("no confirmed broker order to cancel")
            return self._broker.cancel_order(
                self._broker.authenticate(), record.order.broker_order_id
            )

        return self._run(operation)

    def cancel_all(self):
        self._require_current()
        _validate(self._manager, self._portfolio, self._broker)
        if self._manager.unresolved_orders():
            raise SettlementError("unresolved orders prevent confirmed cancellation")
        pending = any(
            r.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
            for r in self._manager.records()
        )
        results = self._run(self._broker.cancel_all_resting) if pending else ()
        _validate(self._manager, self._portfolio, self._broker)
        if any(
            r.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
            for r in self._manager.records()
        ):
            raise SettlementError("pending cancellation is unconfirmed")
        return results

    def portfolio_snapshot(self):
        return deepcopy(self._portfolio.snapshot())

    def lifecycle_snapshot(self):
        return deepcopy(self._manager.snapshot())

    def exposure_instruments(self):
        self._require_current()
        return frozenset(self._portfolio.held_instruments()) | frozenset(
            r.request.instrument_id
            for r in self._manager.records()
            if r.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
        )

    def portfolio_state(self, now):
        from domain.models.enums import PortfolioStateSource
        from domain.models.portfolio import PortfolioState, Position

        self._require_current()
        body = self._portfolio.snapshot()["body"]
        positions = tuple(
            Position(i, row["quantity"], Decimal(row["cost_basis"]) / row["quantity"])
            for i, row in body["holdings"].items()
        )
        return PortfolioState(
            now, positions, Decimal(body["cash"]), PortfolioStateSource.BROKER_CONFIRMED
        )

    def pending_reservations(self, reference_marks, *, evaluated_at, max_price_age):
        self._require_current()
        _validate(self._manager, self._portfolio, self._broker)
        return reconstruct_reservations(
            self._manager.records(),
            _BrokerQueries(self._broker)._statuses(),
            self._broker.request_bindings(),
            self._broker.ledger_snapshot(),
            self._manager.active_halts(),
            broker_head=self._broker.journal_head,
            settlement_head=self._store.head,
            reference_marks=reference_marks,
            evaluated_at=evaluated_at,
            max_price_age=max_price_age,
        )


class RecoveredSettlementView:
    accounting_reconciled = True
    execution_reopen_allowed = False

    def __init__(self, broker, manager, portfolio, head, history=()):
        self._broker = broker
        self._lifecycle = manager.snapshot()
        self._portfolio = portfolio.snapshot()
        self._reservation_records = deepcopy(manager.records())
        self._reservation_halts = deepcopy(manager.active_halts())
        self.head, self.broker_head = head, broker.head
        self._settlement_heads = frozenset([(0, ZERO), *history])

    def contains_settlement_head(self, head):
        return (
            isinstance(head, JournalHead) and (head.sequence, head.digest) in self._settlement_heads
        )

    def portfolio_snapshot(self):
        return deepcopy(self._portfolio)

    def lifecycle_snapshot(self):
        return deepcopy(self._lifecycle)

    def pending_reservations(self, reference_marks, *, evaluated_at, max_price_age):
        return reconstruct_reservations(
            self._reservation_records,
            self._broker.order_statuses(),
            self._broker.request_bindings(),
            self._broker.ledger_snapshot(),
            self._reservation_halts,
            broker_head=self.broker_head,
            settlement_head=self.head,
            reference_marks=reference_marks,
            evaluated_at=evaluated_at,
            max_price_age=max_price_age,
        )

    def approval_bindings(self):
        return dict(self._lifecycle["body"]["approvals"])

    def active_requests(self):
        return tuple(
            deepcopy(r.request)
            for r in self._reservation_records
            if r.order.state
            in (
                OrderState.ACKNOWLEDGED,
                OrderState.PARTIALLY_FILLED,
            )
        )

    def exposure_instruments(self):
        return frozenset(self._portfolio["body"]["holdings"]) | frozenset(
            request.instrument_id for request in self.active_requests()
        )

    def get_fills(self):
        return self._broker.execution_fills()


def inspect_settlement_recovery(
    root,
    identity,
    config,
    model,
    *,
    broker_minimum_head,
    settlement_minimum_head,
    requests,
    expected_risk_rule_version_id,
    clock,
):
    """Read-only fresh reconstruction. Original sizing requests are mandatory inputs."""
    if not isinstance(settlement_minimum_head, JournalHead):
        raise SettlementRecoveryError("an external settlement-head receipt is required")
    try:
        with locked_paper_recovery(
            root, identity, config, model, minimum_head=broker_minimum_head
        ) as broker:
            return recover_settlement_from_locked_broker(
                broker,
                root,
                identity,
                config,
                settlement_minimum_head=settlement_minimum_head,
                requests=requests,
                expected_risk_rule_version_id=expected_risk_rule_version_id,
                clock=clock,
            )
    except SettlementRecoveryError:
        raise
    except (
        PaperRecoveryError,
        ResearchRunFailure,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ArithmeticError,
        RecursionError,
    ) as exc:
        raise SettlementRecoveryError(
            "joint paper recovery failed; execution remains blocked"
        ) from exc


def recover_settlement_from_locked_broker(
    broker,
    root,
    identity,
    config,
    *,
    settlement_minimum_head,
    requests,
    expected_risk_rule_version_id,
    clock,
):
    """Internal read-only composition; caller must hold locked_paper_recovery exclusion."""
    if not isinstance(settlement_minimum_head, JournalHead):
        raise SettlementRecoveryError("an external settlement-head receipt is required")
    document, head = _read(root, identity, expected_risk_rule_version_id)
    required = settlement_minimum_head
    anchor = (
        ZERO
        if required.sequence == 0
        else (
            document["records"][required.sequence - 1]["digest"]
            if required.sequence <= head.sequence
            else None
        )
    )
    if anchor != required.digest:
        raise SettlementRecoveryError("settlement history is missing a required head")
    for record in document["records"]:
        if not broker.contains_journal_head(JournalHead(**record["body"]["broker_head"])):
            raise SettlementRecoveryError("settlement checkpoint names foreign broker history")
    body = document["records"][-1]["body"]
    if body["lifecycle"]["body"]["risk_rule_version_id"] != expected_risk_rule_version_id:
        raise SettlementRecoveryError("lifecycle risk version mismatch")
    manager = OrderLifecycleManager.restore(body["lifecycle"], clock, requests)
    if manager.snapshot() != body["lifecycle"]:
        raise SettlementRecoveryError("lifecycle checkpoint is not canonical or complete")
    portfolio = ResearchPortfolio.restore(body["portfolio"])
    if portfolio.initial_capital != Decimal(config.initial_cash_inr):
        raise SettlementRecoveryError("portfolio opening capital does not match broker")
    _settle(manager, portfolio, broker, recovering=True)
    history = [(r["body"]["sequence"], r["digest"]) for r in document["records"]]
    return RecoveredSettlementView(broker, manager, portfolio, head, history)
