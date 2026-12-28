"""Opt-in operator authority around the offline paper adapter (ADR-40).

This is an execution gate, not the complete governed feed/strategy/recovery runner.
Raw research adapters keep their historical API and are not authorized session entry points.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from domain.models.enums import OrderState
from domain.models.order_request import OrderRequest
from governance.config.paper_authority import AuthorityError, PaperSessionAuthority, digest, utc
from governance.config.paper_session import (
    SESSION_OWNERSHIP_POLICY,
    PaperSessionIdentity,
    PaperSessionLease,
)
from risk_execution.broker.adapters.paper_internal import (
    InternalPaperBroker,
    InternalPaperConfig,
)
from risk_execution.broker.interface import BrokerRequestError
from shared.costs.neutral import IndiaNeutralCostModel

GOVERNED_POLICY = "signed-private-paper-session-v2"


class AuthorizationDenied(BrokerRequestError):
    """No new submission/fill is allowed under current operator controls."""


@dataclass(frozen=True)
class AuthorizedEffect:
    kind: str
    effect_id: str
    authorization_id: str
    session_id: str
    control_sequence: int
    control_digest: str
    operator_key_sha256: str
    processing_time: datetime
    broker_configuration_hash: str


class GovernedPaperBroker(InternalPaperBroker):
    def __init__(
        self,
        config: InternalPaperConfig,
        cost_model: IndiaNeutralCostModel,
        *,
        authority: PaperSessionAuthority,
        clock: Callable[[], datetime],
        lease: PaperSessionLease | None = None,
    ):
        if not isinstance(authority, PaperSessionAuthority) or not callable(clock):
            raise ValueError("a read-only session authority and explicit clock are required")
        policy = config.quote_policy
        if policy is not None and policy.trial_receipt_clock:
            raise ValueError("governed paper sessions refuse the trial receipt clock")
        super().__init__(config, cost_model)
        self._authority, self._processing_clock = authority, clock
        self.last_authority_denial: str | None = None
        self._authorized_effects: dict[tuple[str, str], AuthorizedEffect] = {}
        self._lease, self._lease_binding = lease, None
        if lease is not None:
            try:
                if not isinstance(lease, PaperSessionLease):
                    raise AuthorityError("an exclusive paper-session lease is required")
                self._lease_binding = lease.bind(
                    self.session_identity(config, cost_model, authority)
                )
            except AuthorityError as exc:
                raise AuthorizationDenied(str(exc)) from exc

    @classmethod
    def session_identity(cls, config, model, authority) -> PaperSessionIdentity:
        context = authority.identity_payload()
        return PaperSessionIdentity(
            config.label,
            context["session_id"],
            digest(
                {
                    "broker": cls.configuration_hash(config, model),
                    "configuration_hashes": context["configuration_hashes"],
                    "operator_id": context["operator_id"],
                    "operator_key_sha256": context["operator_key_sha256"],
                }
            ),
        )

    def _require_owner(self, *, mutate=False):
        if self._lease is None:
            raise AuthorityError("an acquired exclusive paper-session lease is required")
        if self._lease.identity != self.session_identity(
            self.paper_config, self._neutral, self._authority
        ):
            raise AuthorityError("paper-session ownership configuration does not match")
        if mutate:
            self._lease.admit(self._lease_binding)
        else:
            self._lease.require_owner(self._lease_binding)

    def assumptions_payload(self):
        return {
            **super().assumptions_payload(),
            "governed_execution_policy": GOVERNED_POLICY,
            "operator_authority": self._authority.identity_payload(),
            "session_ownership_policy": SESSION_OWNERSHIP_POLICY,
        }

    def authorization_evidence(self) -> tuple[AuthorizedEffect, ...]:
        return tuple(self._authorized_effects.values())

    def _record_authorized_effect(self, kind, effect_id, permit, now, broker_hash):
        self._authorized_effects.setdefault(
            (kind, effect_id),
            AuthorizedEffect(
                kind,
                effect_id,
                permit.grant.authorization_id,
                permit.grant.session_id,
                permit.head.sequence,
                permit.head.digest,
                permit.operator_key_sha256,
                now,
                broker_hash,
            ),
        )

    @staticmethod
    def configuration_hash(config: InternalPaperConfig, model: IndiaNeutralCostModel) -> str:
        # Bind the real broker configuration, including initial funds/account label.
        broker = InternalPaperBroker(config, model)
        return digest(
            {
                "governed_policy": GOVERNED_POLICY,
                "session_ownership_policy": SESSION_OWNERSHIP_POLICY,
                "label": config.label,
                "initial_cash_inr": str(Decimal(config.initial_cash_inr)),
                "cost_schedule_hash": model.schedule_content_hash(),
                "broker": broker.assumptions_payload(),
            }
        )

    def _configuration_hash(self):
        # Recompute; replacing config/model after construction cannot retain authority.
        return self.configuration_hash(self.paper_config, self._neutral)

    def _processing_time(self, supplied=None):
        now = utc(self._processing_clock())
        if supplied is not None and utc(supplied) != now:
            raise AuthorityError("supplied processing time differs from the session clock")
        return now

    def _execution_step(self, kind, payload, operation, permit=None):
        """Composition hook for durable execution; the base remains an in-memory component."""
        return operation()

    def preflight(self):
        """Validate current startup evidence; this grants no cached future permission."""
        try:
            now = self._processing_time()
            with self._authority.permit(now, self._configuration_hash()) as permit:
                self._require_owner()
                return permit.grant
        except AuthorityError as exc:
            raise AuthorizationDenied(str(exc)) from exc

    def _cancel_resting(self, now, reason):
        self._require_owner(mutate=True)

        def stop():
            expired = list(InternalPaperBroker.heartbeat(self, now))
            session = self.authenticate()
            for status in self.order_statuses(session).values():
                if status.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED):
                    expired.append(self.cancel_order(session, status.broker_order_id))
            self.last_authority_denial = str(reason)
            return tuple(expired)

        return self._execution_step("HALT", {"now": now, "reason": str(reason)}, stop)

    def place_order(self, session, request):
        if not isinstance(request, OrderRequest):
            raise BrokerRequestError("place_order requires an OrderRequest")
        now = None
        try:
            now = self._processing_time()
            broker_hash = self._configuration_hash()
            with self._authority.permit(now, broker_hash, request) as permit:
                self._require_owner(mutate=True)

                def submit():
                    InternalPaperBroker.heartbeat(self, now)
                    status = InternalPaperBroker.place_order(self, session, request)
                    self._record_authorized_effect(
                        "ORDER", request.idempotency_key, permit, now, broker_hash
                    )
                    return status

                return self._execution_step(
                    "PLACE", {"now": now, "request": request}, submit, permit
                )
        except AuthorityError as exc:
            if now is not None and (self._now is None or now >= self._now):
                try:
                    self._cancel_resting(now, exc)
                except AuthorityError:
                    pass  # Never mutate state through an absent/lost lease during cleanup.
            raise AuthorizationDenied(str(exc)) from exc

    def heartbeat(self, now):
        try:
            now = self._processing_time(now)
            with self._authority.permit(now, self._configuration_hash()) as permit:
                self._require_owner(mutate=True)
                return self._execution_step(
                    "HEARTBEAT",
                    {"now": now},
                    lambda: InternalPaperBroker.heartbeat(self, now),
                    permit,
                )
        except AuthorityError as exc:
            # Only the trusted clock can advance time or justify cancellation.
            trusted = self._processing_time()
            if self._now is not None and trusted < self._now:
                raise AuthorizationDenied(str(exc)) from exc
            try:
                return self._cancel_resting(trusted, exc)
            except AuthorityError as ownership:
                raise AuthorizationDenied(str(ownership)) from ownership

    def on_tick(self, tick, *, now=None, fill_limits=None):
        if getattr(self._processing_clock, "fill_limits_required", False) and fill_limits is None:
            raise ValueError("bound execution fill limits required")
        trusted = None
        try:
            trusted = self._processing_time(now)
            broker_hash = self._configuration_hash()
            with self._authority.permit(trusted, broker_hash) as permit:
                self._require_owner(mutate=True)

                def consume():
                    reports = InternalPaperBroker.on_tick(
                        self, tick, now=trusted, fill_limits=fill_limits
                    )
                    for report in reports:
                        self._record_authorized_effect(
                            "FILL", report.fill.fill_id, permit, trusted, broker_hash
                        )
                    return reports

                payload = {"now": trusted, "tick": tick}
                if fill_limits is not None:
                    payload["fill_limits"] = fill_limits
                return self._execution_step("TICK", payload, consume, permit)
        except AuthorityError as exc:
            if trusted is not None and (self._now is None or trusted >= self._now):
                try:
                    self._cancel_resting(trusted, exc)
                    return ()
                except AuthorityError as ownership:
                    raise AuthorizationDenied(str(ownership)) from ownership
            raise AuthorizationDenied(str(exc)) from exc

    def cancel_order(self, session, broker_order_id):
        try:
            self._require_owner(mutate=True)
        except AuthorityError as exc:
            raise AuthorizationDenied(str(exc)) from exc
        return self._execution_step(
            "CANCEL",
            {"broker_order_id": broker_order_id},
            lambda: InternalPaperBroker.cancel_order(self, session, broker_order_id),
        )
