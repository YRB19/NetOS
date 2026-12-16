"""Opt-in durable governed-paper component and offline reconstruction (ADR-42).

Inspection never returns a broker execution capability or changes the restart gate.
Full lifecycle/portfolio/feed recovery must be composed before reopening can exist.
"""

from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal

from domain.models.enums import OrderState
from governance.config.paper_authority import AuthorityError, digest
from governance.config.paper_session import PaperSessionLease
from risk_execution.broker.adapters.governed_paper import AuthorizedEffect, GovernedPaperBroker
from risk_execution.broker.adapters.paper_internal import InternalPaperBroker
from risk_execution.broker.interface import BrokerError, BrokerOperationNotSupported
from risk_execution.broker.paper_journal import (
    JOURNAL_POLICY,
    ExecutionDurabilityError,
    JournalHead,
    PaperExecutionJournal,
    PaperRecoveryError,
    broker_state_hash,
    pack,
    read_execution_journal,
    unpack_input,
)

DURABLE_POLICY = "durable-governed-paper-v2"


class DurablePaperBroker(GovernedPaperBroker):
    # Construction requires _require_owner; this subclass never permits no lease.
    _lease: PaperSessionLease

    def __init__(self, config, cost_model, *, authority, clock, lease):
        self._inside_step = False
        super().__init__(config, cost_model, authority=authority, clock=clock, lease=lease)
        self._require_owner()
        self._journal = PaperExecutionJournal(lease.root, lease.identity, self._require_owner)

    @staticmethod
    def configuration_hash(config, model):
        return digest(
            {
                "governed_broker": GovernedPaperBroker.configuration_hash(config, model),
                "durable_policy": DURABLE_POLICY,
                "execution_journal_policy": JOURNAL_POLICY,
            }
        )

    def assumptions_payload(self):
        return {
            **super().assumptions_payload(),
            "durable_execution_policy": DURABLE_POLICY,
            "execution_journal_policy": JOURNAL_POLICY,
        }

    @property
    def journal_head(self):
        """Copy this receipt to trusted external storage; it is not a recovery grant."""
        self._journal.require_current()
        return self._journal.head

    @property
    def ledger_root(self):
        return self._lease.root

    @property
    def ledger_identity(self):
        return self._lease.identity

    def recovery_state_hash(self):
        return broker_state_hash(self)

    def require_execution_owner(self):
        """Check composition ownership and durability without admitting a mutation."""
        self._require_owner()
        self._journal.require_current()

    def admit_composition_mutation(self):
        """Persist used ownership before local composition evidence can change."""
        self._journal.require_current()
        self._require_owner(mutate=True)

    def quote_replay_evidence(self):
        return _quote_replay_evidence(self)

    def request_bindings(self):
        return _request_bindings(self)

    def execution_fills(self):
        return _execution_fills(self)

    def _book(self, request, quantity, price, turnover, cost):
        check = getattr(self._processing_clock, "check_dispatch", None)
        if check is not None:
            kwargs = (
                {"request": request} if getattr(self._processing_clock, "order_check", None) else {}
            )
            check(instrument_id=request.instrument_id, **kwargs)
        return super()._book(request, quantity, price, turnover, cost)

    def cancel_all_resting(self):
        """Owner-only safety batch; never expires orders, books fills or admits risk."""
        self._require_owner(mutate=True)
        session = self.authenticate()

        def cancel():
            return tuple(
                self.cancel_order(session, status.broker_order_id)
                for status in self.order_statuses(session).values()
                if status.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
            )

        return self._execution_step("CANCEL_ALL", {}, cancel)

    def heartbeat_due(self, now):
        self.require_execution_owner()
        ttl = self.paper_config.assumptions.order_ttl_seconds
        if ttl is None:
            return False
        for order in self._orders.values():
            if order.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED):
                age = now - order.accepted_at
                micros = (age.days * 86400 + age.seconds) * 1000000 + age.microseconds
                if Decimal(micros) / Decimal(1000000) > ttl:
                    return True
        return False

    def preflight(self):
        grant = super().preflight()
        self._journal.require_current()
        return grant

    def _execution_step(self, kind, payload, operation, permit=None):
        # Parent on_tick/stop calls heartbeat/cancel internally. One outer intent
        # covers all of those effects and the outer authorization evidence.
        if self._inside_step:
            return operation()
        self._journal.require_current()
        dispatch_check = getattr(self._processing_clock, "check_dispatch", None)
        instrument = getattr(
            payload.get("request") if kind == "PLACE" else payload.get("tick"),
            "instrument_id",
            None,
        )
        kwargs = (
            {"request": payload["request"]}
            if kind == "PLACE" and getattr(self._processing_clock, "order_check", None)
            else {}
        )
        if kind in ("PLACE", "TICK") and dispatch_check is not None:
            dispatch_check(instrument_id=instrument, **kwargs)
        try:
            receipt = None
            if permit is not None:
                receipt = {
                    "authorization_id": permit.grant.authorization_id,
                    "session_id": permit.grant.session_id,
                    "control_sequence": permit.head.sequence,
                    "control_digest": permit.head.digest,
                    "operator_key_sha256": permit.operator_key_sha256,
                }
            intent = {
                "operation": kind,
                "input": pack(payload),
                "before_state": broker_state_hash(self),
                "broker_configuration_hash": self._configuration_hash(),
                "authorization": receipt,
            }
        except (ValueError, TypeError, RecursionError) as exc:
            self._journal.poison()
            raise ExecutionDurabilityError(
                "execution input cannot be recorded; session halted", outcome_may_exist=False
            ) from exc
        self._journal.begin(intent)
        self._inside_step = True
        try:
            # A slow intent fsync must not turn a stale sample into execution permission.
            if kind in ("PLACE", "TICK") and dispatch_check is not None:
                dispatch_check(instrument_id=instrument, **kwargs)
            result = operation()
            try:
                effect = {
                    "result": pack(result),
                    "after_state": broker_state_hash(self),
                    "admissions": pack(self.authorization_evidence()),
                    "last_authority_denial": self.last_authority_denial,
                }
            except (ValueError, TypeError, RecursionError) as exc:
                raise ExecutionDurabilityError(
                    "executed effect cannot be recorded; outcome requires recovery"
                ) from exc
            self._journal.complete(effect)
            return result
        except BaseException:
            # Do not fabricate an EFFECT for a partially applied/failed action.
            self._journal.poison()
            raise
        finally:
            self._inside_step = False

    def inject_fault(self, kind):
        raise BrokerOperationNotSupported("fault injection is not a durable execution input")

    def inject_ambiguous_response(self, broker_order_id, detail="ambiguous"):
        raise BrokerOperationNotSupported("fault injection is not a durable execution input")


class RecoveredPaperView:
    """Read-only offline reconstruction. No submission/tick/lease/reset interface."""

    def __init__(self, paper, head, admissions, last_denial, identity, journal_heads):
        self._paper = paper
        self.head = head
        self.state_hash = broker_state_hash(paper)
        self._admissions = tuple(admissions)
        self.last_authority_denial = last_denial
        self.identity = identity
        self._journal_heads = frozenset(journal_heads)

    def contains_journal_head(self, head):
        return isinstance(head, JournalHead) and (head.sequence, head.digest) in self._journal_heads

    def ledger_snapshot(self):
        return deepcopy(self._paper.ledger_snapshot())

    def order_statuses(self):
        return deepcopy(self._paper.order_statuses(self._paper.authenticate()))

    def get_fills(self):
        return deepcopy(self._paper.get_fills(self._paper.authenticate()))

    def authorization_evidence(self):
        return self._admissions

    def verify_ledger(self):
        return self._paper.verify_ledger()

    def request_bindings(self):
        return _request_bindings(self._paper)

    def quote_replay_evidence(self):
        return _quote_replay_evidence(self._paper)

    def execution_fills(self):
        return _execution_fills(self._paper)


def _quote_replay_evidence(paper):
    return deepcopy(
        {
            "seen": paper._seen_ticks,
            "aliases": paper._tick_aliases,
            "latest_book_time": paper._latest_book_time,
            "duplicate_ticks": paper.duplicate_ticks,
        }
    )


def _request_bindings(paper):
    return {order.request.idempotency_key: order.request for order in paper._orders.values()}


def _execution_fills(paper):
    # get_fills groups by order, which can differ from actual cross-order execution
    # chronology. Settlement must preserve the original book/cash sequence.
    reports = paper.get_fills(paper.authenticate())
    by_id = {report.fill.fill_id: report for report in reports}
    ids = [record.fill_id for record in paper.paper_fills]
    if len(by_id) != len(reports) or len(set(ids)) != len(ids) or set(ids) != set(by_id):
        raise PaperRecoveryError("paper execution fill ordering is inconsistent")
    return deepcopy(tuple(by_id[fill_id] for fill_id in ids))


def _replay(paper, kind, payload):
    session = paper.authenticate()
    if kind == "PLACE" and set(payload) == {"now", "request"}:
        paper.heartbeat(payload["now"])
        return paper.place_order(session, payload["request"])
    if kind == "TICK" and set(payload) in ({"now", "tick"}, {"now", "tick", "fill_limits"}):
        return paper.on_tick(
            payload["tick"], now=payload["now"], fill_limits=payload.get("fill_limits")
        )
    if kind == "HEARTBEAT" and set(payload) == {"now"}:
        return paper.heartbeat(payload["now"])
    if kind == "CANCEL" and set(payload) == {"broker_order_id"}:
        return paper.cancel_order(session, payload["broker_order_id"])
    if kind == "CANCEL_ALL" and payload == {}:
        return tuple(
            paper.cancel_order(session, status.broker_order_id)
            for status in paper.order_statuses(session).values()
            if status.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
        )
    if kind == "HALT" and set(payload) == {"now", "reason"}:
        expired = list(paper.heartbeat(payload["now"]))
        for status in paper.order_statuses(session).values():
            if status.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED):
                expired.append(paper.cancel_order(session, status.broker_order_id))
        return tuple(expired)
    raise PaperRecoveryError("unknown paper execution operation/schema")


def _admissions_after(admissions, intent, payload, result):
    receipt = intent["authorization"]
    kind = intent["operation"]
    if kind in ("PLACE", "TICK", "HEARTBEAT"):
        if not isinstance(receipt, dict) or set(receipt) != {
            "authorization_id",
            "session_id",
            "control_sequence",
            "control_digest",
            "operator_key_sha256",
        }:
            raise PaperRecoveryError("missing execution authorization receipt")
        JournalHead(receipt["control_sequence"], receipt["control_digest"])
        if not isinstance(receipt["operator_key_sha256"], str):
            raise PaperRecoveryError("invalid execution key receipt")
    elif receipt is not None:
        raise PaperRecoveryError("unexpected cancellation authorization receipt")
    effects = []
    if kind == "PLACE":
        effects = [("ORDER", payload["request"].idempotency_key)]
    elif kind == "TICK":
        effects = [("FILL", report.fill.fill_id) for report in result]
    for effect_kind, effect_id in effects:
        admissions.setdefault(
            (effect_kind, effect_id),
            AuthorizedEffect(
                effect_kind,
                effect_id,
                **receipt,
                processing_time=payload["now"],
                broker_configuration_hash=intent["broker_configuration_hash"],
            ),
        )


@contextmanager
def locked_paper_recovery(root, identity, config, model, *, minimum_head: JournalHead):
    """Replay a fully paired stream under ownership exclusion; never authorize reopening.

    The caller retains a trusted external journal head. Historic admission receipts
    are reconstructed, not independently re-signed or reauthorized under current controls.
    Current STOP/expiry remains relevant to any future execution composition.
    """
    if not isinstance(minimum_head, JournalHead):
        raise PaperRecoveryError("an external execution journal head receipt is required")
    try:
        with PaperSessionLease.recovery_guard(root, identity):
            document, head = read_execution_journal(root, identity)
            records = document["records"]
            anchor = digest({"schema": document["schema"], "identity": document["identity"]})
            if minimum_head.sequence:
                if minimum_head.sequence > head.sequence:
                    raise PaperRecoveryError("execution history is missing a required head")
                anchor = records[minimum_head.sequence - 1]["digest"]
            if anchor != minimum_head.digest:
                raise PaperRecoveryError("execution history is missing a required head")
            if head.sequence % 2:
                raise PaperRecoveryError("unresolved execution intent; effect outcome is uncertain")
            paper = InternalPaperBroker(config, model)
            broker_hash = DurablePaperBroker.configuration_hash(config, model)
            admissions: dict[tuple[str, str], AuthorizedEffect] = {}
            last_denial = None
            for index in range(0, len(records), 2):
                intent = records[index]["body"]["payload"]
                effect = records[index + 1]["body"]["payload"]
                if (
                    set(intent)
                    != {
                        "operation",
                        "input",
                        "before_state",
                        "broker_configuration_hash",
                        "authorization",
                    }
                    or set(effect)
                    != {
                        "intent_digest",
                        "result",
                        "after_state",
                        "admissions",
                        "last_authority_denial",
                    }
                    or intent["broker_configuration_hash"] != broker_hash
                    or intent["before_state"] != broker_state_hash(paper)
                    or effect["intent_digest"] != records[index]["digest"]
                ):
                    raise PaperRecoveryError("execution replay identity/pre-state mismatch")
                payload = unpack_input(intent["input"])
                result = _replay(paper, intent["operation"], payload)
                _admissions_after(admissions, intent, payload, result)
                if intent["operation"] == "HALT":
                    last_denial = payload["reason"]
                if (
                    pack(result) != effect["result"]
                    or broker_state_hash(paper) != effect["after_state"]
                    or pack(tuple(admissions.values())) != effect["admissions"]
                    or effect["last_authority_denial"] != last_denial
                ):
                    raise PaperRecoveryError("execution replay result/state/admission mismatch")
            if paper.verify_ledger():
                raise PaperRecoveryError("reconstructed paper fills do not reconcile to ledger")
            heads = [(0, digest({"schema": document["schema"], "identity": document["identity"]}))]
            heads.extend((r["body"]["sequence"], r["digest"]) for r in records)
            yield RecoveredPaperView(paper, head, admissions.values(), last_denial, identity, heads)
    except PaperRecoveryError:
        raise
    except (
        AuthorityError,
        BrokerError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ArithmeticError,
        RecursionError,
    ) as exc:
        raise PaperRecoveryError("paper reconstruction failed; execution remains blocked") from exc


def inspect_paper_recovery(root, identity, config, model, *, minimum_head: JournalHead):
    """Return read-only broker evidence; release inspection exclusion before returning."""
    with locked_paper_recovery(root, identity, config, model, minimum_head=minimum_head) as view:
        return view
