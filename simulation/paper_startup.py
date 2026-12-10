"""Actual configuration binding and read-only startup reconciliation (ADR-46)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from decimal import Decimal

from data.live.feed_contract import FeedSupervisor
from data.live.feed_pipeline import FeedPipeline
from data.live.observation import _utc
from data.live.quality import QualityEngine, SessionHealth
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker, locked_paper_recovery
from risk_execution.broker.paper_journal import JournalHead, PaperRecoveryError
from risk_execution.broker.startup_authority import (
    StartupAuthorityError,
    account_policy_artifact,
    current_startup_authority,
)
from risk_execution.risk_engine import RiskConfig, RiskEngine
from risk_execution.sizing import SizingConfig
from shared.versioning.content_hash import hash_bytes
from shared.versioning.runtime_artifact import (
    ArtifactError,
    canonical,
    runtime_artifact,
    source_fingerprint,
)
from simulation.multi_market.paper_feed import quote_to_tick
from simulation.paper_feed_journal import FeedRecoveryError, FeedStateError, encode
from simulation.paper_feed_recovery import _configuration, recover_feed_from_locked_broker
from simulation.paper_reservations import ReservationError
from simulation.paper_settlement import PaperSettlementCoordinator, SettlementError, digest

POLICY = "paper-startup-reconciliation-v1"
REMAINING_GATES = (
    "REOPEN_NOT_IMPLEMENTED",
    "FRESH_ORDER_RISK_CONTEXT_REQUIRED",
    "OPERATIONAL_QUALIFICATION_OPEN",
)


class StartupCheckFailure(RuntimeError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class BoundPaperConfiguration:
    artifacts: tuple[tuple[str, bytes], ...]
    mapper_fingerprint: str
    broker_hash: str
    risk_rule_version_id: str
    feed_configuration: bytes

    @property
    def hashes(self):
        return {name: hash_bytes(value) for name, value in self.artifacts}


def _described(component):
    method = getattr(component, "configuration_payload", None)
    if not callable(method):
        raise ArtifactError("a component configuration_payload contract is required")
    payload = method()
    if not isinstance(payload, dict) or not payload:
        raise ArtifactError("component configuration must be a nonempty mapping")
    return runtime_artifact(component, payload)


def bind_paper_configuration(
    config,
    model,
    *,
    strategy,
    risk_config,
    sizing_config,
    mapper,
    quality_policy,
    max_silence,
    dispatch_policy=None,
    feature_policy=None,
    account_policy=None,
):
    """Compute hashes from supplied configured components; accept no precomputed role hashes."""
    if type(risk_config) is not RiskConfig or type(sizing_config) is not SizingConfig:
        raise ArtifactError("concrete risk/sizing configurations are required")
    if risk_config.validate() or sizing_config.validate() or config.validate():
        raise ArtifactError("invalid paper risk/sizing/broker configuration")
    if dispatch_policy is not None and "intraday" in dispatch_policy:
        from shared.costs import TradeType
        from simulation.paper_intraday import validate_intraday_policy

        validate_intraday_policy(dispatch_policy["intraday"])
        if config.trade_type is not TradeType.INTRADAY or feature_policy is None:
            raise ValueError("intraday schedule requires INTRADAY costs and captured features")
    strategy_artifact = _described(strategy)
    mapper_artifact = _described(mapper)
    fingerprint = hash_bytes(canonical(mapper_artifact))
    feed = _configuration(mapper, fingerprint, quality_policy, max_silence, config.quote_policy)
    values = {
        "strategy": strategy_artifact,
        "risk": {
            "configuration": runtime_artifact(risk_config, risk_config.payload()),
            "engine": source_fingerprint(RiskEngine),
        },
        "sizing": runtime_artifact(sizing_config, sizing_config.payload()),
        "data": {
            "feed": feed,
            "mapper": mapper_artifact,
            "implementations": [
                source_fingerprint(c)
                for c in (
                    QualityEngine,
                    FeedSupervisor,
                    FeedPipeline,
                    quote_to_tick,
                    PaperSettlementCoordinator,
                    DurablePaperBroker,
                )
            ],
        },
    }
    if dispatch_policy is not None:
        values["data"]["dispatch_policy"] = dispatch_policy
    if account_policy is not None:
        values["data"]["account_binding"] = account_policy_artifact(account_policy)
    if feature_policy is not None:
        from simulation.paper_decision_trace import cap_approval
        from simulation.paper_features import CapturedFeaturePolicy
        from simulation.paper_orb15 import CapturedOrb15Policy

        if type(feature_policy) not in {CapturedFeaturePolicy, CapturedOrb15Policy}:
            raise ArtifactError("concrete captured-feature policy is required")
        if type(feature_policy) is CapturedOrb15Policy:
            feature_policy.validate_binding(config, model, dispatch_policy, strategy)
        values["data"]["features"] = _described(feature_policy)
        values["data"]["decision_implementation"] = source_fingerprint(cap_approval)
    return BoundPaperConfiguration(
        tuple(
            (role, canonical({"policy": POLICY, "role": role, "artifact": value}))
            for role, value in sorted(values.items())
        ),
        fingerprint,
        DurablePaperBroker.configuration_hash(config, model),
        risk_config.risk_rule_version().version_id,
        canonical(feed),
    )


@dataclass(frozen=True)
class StartupReconciliation:
    reconciled: bool
    blocking_reasons: tuple[str, ...]
    configuration_hashes: tuple[tuple[str, str], ...] = ()
    broker_head: JournalHead | None = None
    settlement_head: JournalHead | None = None
    feed_head: JournalHead | None = None
    control_receipt: tuple[int, str] | None = None
    pending_buy_notional: Decimal | None = None
    evaluated_at: datetime | None = None
    completed_at: datetime | None = None
    evidence_hash: str | None = None
    remaining_gates: tuple[str, ...] = REMAINING_GATES
    execution_reopen_allowed: bool = field(default=False, init=False)


def _check_pending(reservations, risk_config, current):
    if reservations.active_halt_ids:
        raise StartupCheckFailure("ACTIVE_HALT")
    if {r.instrument_id for r in reservations.instruments} - current.instruments:
        raise StartupCheckFailure("CURRENT_SCOPE_MISMATCH")
    held = sum(
        (Decimal(r.held_quantity) * r.mark.price for r in reservations.instruments), Decimal(0)
    )
    equity = reservations.cash + held
    if not equity.is_finite() or equity <= 0:
        raise StartupCheckFailure("PENDING_RISK_LIMIT")
    if (
        reservations.gross_exposure > Decimal(risk_config.max_gross_exposure_fraction) * equity
        or reservations.gross_exposure > Decimal(risk_config.max_leverage) * equity
        or any(
            Decimal(r.held_quantity + r.pending_buy_qty) * r.mark.price
            > Decimal(risk_config.max_position_fraction) * equity
            for r in reservations.instruments
        )
    ):
        raise StartupCheckFailure("PENDING_RISK_LIMIT")


def assess_paper_startup(
    root,
    identity,
    config,
    model,
    *,
    authority,
    strategy,
    risk_config,
    sizing_config,
    mapper,
    quality_policy,
    max_silence,
    broker_minimum_head,
    settlement_minimum_head,
    feed_minimum_head,
    requests,
    clock,
    dispatch_policy=None,
    feature_policy=None,
    account_policy=None,
):
    """Snapshot current controls plus all recovered evidence. Never reopen or clear state."""
    bound, started = None, None
    try:
        started = clock()
        _utc("startup time", started)
        components = dict(
            strategy=strategy,
            risk_config=risk_config,
            sizing_config=sizing_config,
            mapper=mapper,
            quality_policy=quality_policy,
            max_silence=max_silence,
            dispatch_policy=dispatch_policy,
            feature_policy=feature_policy,
            account_policy=account_policy,
        )
        bound = bind_paper_configuration(config, model, **components)
        if risk_config.permitted_account_scope != identity.account_id:
            raise StartupCheckFailure("ACCOUNT_SCOPE_MISMATCH")
        # Keep lock ordering identical to execution: ledger ownership, then controls.
        with locked_paper_recovery(
            root, identity, config, model, minimum_head=broker_minimum_head
        ) as broker:
            with current_startup_authority(
                authority, identity, config, model, bound.hashes, now=started
            ) as current:
                import json

                view = recover_feed_from_locked_broker(
                    broker,
                    root,
                    identity,
                    config,
                    settlement_minimum_head=settlement_minimum_head,
                    feed_minimum_head=feed_minimum_head,
                    requests=requests,
                    expected_risk_rule_version_id=bound.risk_rule_version_id,
                    clock=lambda: started,
                    mapper=mapper,
                    configuration=json.loads(bound.feed_configuration),
                    quality_policy=quality_policy,
                    max_silence=max_silence,
                )
                ended = clock()
                _utc("startup completion time", ended)
                if ended < started:
                    raise StartupCheckFailure("CLOCK_REGRESSION")
                if bind_paper_configuration(config, model, **components) != bound:
                    raise StartupCheckFailure("CONFIGURATION_CHANGED_DURING_CHECK")
                # Recheck expiry and clock at completion while the original
                # control lock remains held.
                with current_startup_authority(
                    authority, identity, config, model, bound.hashes, now=ended
                ) as final:
                    if final != current:
                        raise StartupCheckFailure("CONTROL_CHANGED_DURING_CHECK")
                    if view.quality_health(now=ended)[0] is not SessionHealth.OK:
                        raise StartupCheckFailure("QUALITY_NOT_HEALTHY")
                    snapshot = view.snapshot(now=ended)
                    if not snapshot["quote_ready"]:
                        raise StartupCheckFailure("FEED_NOT_READY")
                    marks = view.reference_marks(view.accounting.exposure_instruments(), now=ended)
                    pending = view.accounting.pending_reservations(
                        marks,
                        evaluated_at=ended,
                        max_price_age=quality_policy.max_staleness,
                    )
                    _check_pending(pending, risk_config, current)
                    if any(
                        r.quantity > current.max_order_quantity
                        or r.instrument_id not in current.instruments
                        for r in view.accounting.active_requests()
                    ):
                        raise StartupCheckFailure("CURRENT_SCOPE_MISMATCH")
                    return StartupReconciliation(
                        True,
                        (),
                        tuple(sorted(bound.hashes.items())),
                        broker.head,
                        view.accounting.head,
                        view.head,
                        (current.control_sequence, current.control_digest),
                        pending.pending_buy_notional,
                        started,
                        ended,
                        digest(
                            encode(
                                {
                                    "policy": POLICY,
                                    "configuration": bound.hashes,
                                    "control": asdict(current),
                                    "feed": snapshot,
                                    "pending": pending,
                                }
                            )
                        ),
                    )
    except (StartupCheckFailure, StartupAuthorityError) as exc:
        code = exc.code
    except ArtifactError:
        code = "INVALID_CONFIGURATION_ARTIFACT"
    except ReservationError:
        code = "PENDING_RISK_UNRECONCILED"
    except (PaperRecoveryError, SettlementError, FeedRecoveryError):
        code = "RECOVERY_INCOMPLETE"
    except FeedStateError:
        code = "FEED_NOT_READY"
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ArithmeticError,
        RecursionError,
    ):
        code = "INVALID_STARTUP_INPUT"
    return StartupReconciliation(
        False, (code,), tuple(sorted(bound.hashes.items())) if bound else (), evaluated_at=started
    )
