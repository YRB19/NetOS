"""Captured ORB-15 signals with an explicit opt-in governed execution contract."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from data.live.finalized_bar import FinalizedMinuteBar
from data.live.observation import _utc
from domain.models.enums import Action
from domain.models.feature_snapshot import FeatureSnapshot, MarketDataRef
from domain.models.market_data import MarketData
from domain.models.trade import CandidateTrade
from markets.lane import MarketLane, SessionPhase
from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    VersionedObservation,
)
from research.harness.jsonio import jsonable
from research.intraday_screen import screen_session
from research.orb15 import Orb15Spec
from shared.costs import CostModel, TradeType
from shared.costs.neutral import IndiaNeutralCostModel
from shared.costs.schedule import default_registry
from shared.versioning.runtime_artifact import source_fingerprint
from simulation.paper_features import trace_encode
from simulation.paper_feed_journal import decode_input
from simulation.paper_risk_journal import RiskMemoryError
from simulation.paper_settlement import digest

VERSION = "captured-orb15-signal-only-v1"
EXECUTION_VERSION = "captured-orb15-governed-execution-v1"


@dataclass(frozen=True)
class CapturedOrb15Policy:
    spec: Orb15Spec
    session_open: datetime
    venue: str
    max_observations: int
    max_signal_delay: timedelta
    execution: bool = False
    daily_loss_limit: Decimal | None = None

    def __post_init__(self):
        _utc("ORB session open", self.session_open)
        if (
            type(self.spec) is not Orb15Spec
            or self.spec.errors(self.session_open)
            or not isinstance(self.venue, str)
            or not self.venue.strip()
            or type(self.max_observations) is not int
            or not 16 <= self.max_observations <= 256
            or not isinstance(self.max_signal_delay, timedelta)
            or not timedelta(0) < self.max_signal_delay < timedelta(minutes=1)
            or type(self.execution) is not bool
        ):
            raise ValueError("explicit valid bounded ORB-15 signal policy required")
        if self.daily_loss_limit is not None and (
            not self.execution
            or not isinstance(self.daily_loss_limit, Decimal)
            or not self.daily_loss_limit.is_finite()
            or not Decimal(0) < self.daily_loss_limit <= self.spec.plan.capital
        ):
            raise ValueError("daily loss requires an explicit positive bounded execution limit")

    def configuration_payload(self):
        result = {
            "policy": VERSION,
            "spec": jsonable(self.spec.payload()),
            "session_open": self.session_open.isoformat(),
            "venue": self.venue,
            "max_observations": self.max_observations,
            "max_signal_delay_us": self.max_signal_delay // timedelta(microseconds=1),
            "implementations": [
                source_fingerprint(c)
                for c in (
                    FinalizedMinuteBar,
                    Orb15Spec,
                    AvailabilityLedger,
                    VersionedObservation,
                    CostModel,
                    FeatureSnapshot,
                    CapturedOrb15Policy,
                    default_registry,
                    IndiaNeutralCostModel,
                    decode_input,
                )
            ],
            "screen_implementation": source_fingerprint(screen_session),
            "screen_cost_schedule": IndiaNeutralCostModel(
                self.spec.plan.cost_schedule_version
            ).schedule_content_hash(),
        }
        if self.execution:
            from risk_execution.broker.adapters.paper_internal import InternalPaperBroker
            from risk_execution.broker.fill_limits import entry_cap
            from simulation.paper_orb_execution import entry_limits

            result["execution"] = {
                "contract": EXECUTION_VERSION,
                "implementations": [
                    source_fingerprint(c) for c in (InternalPaperBroker, entry_cap, entry_limits)
                ],
            }
            if self.daily_loss_limit is not None:
                from simulation.paper_daily_loss import POLICY, observe_daily_loss

                result["execution"]["daily_loss"] = {
                    "contract": POLICY,
                    "limit_INR": str(self.daily_loss_limit),
                    "baseline": "SIGNED_INITIAL_CASH",
                    "valuation": "CASH_PLUS_ADVERSE_BID_MARK_LESS_STANDALONE_EXIT_FEE",
                    "implementation": source_fingerprint(observe_daily_loss),
                }
        return result

    @property
    def contract_version(self):
        return EXECUTION_VERSION if self.execution else VERSION

    def validate_binding(self, config, model, dispatch, strategy):
        from simulation.paper_intraday import deadline

        intraday = (dispatch or {}).get("intraday")
        if (
            intraday is None
            or config.trade_type is not TradeType.INTRADAY
            or deadline(intraday, "opens_at") != self.session_open
            or self.spec.last_signal_close + timedelta(seconds=self.spec.plan.delivery_lag_seconds)
            >= deadline(intraday, "entry_cutoff")
            or self.spec.plan.capital != config.initial_cash_inr
            or self.spec.plan.cost_schedule_version != model.schedule_version
            or type(model) is not IndiaNeutralCostModel
            or type(model._model) is not CostModel
            or model.schedule_content_hash()
            != IndiaNeutralCostModel(self.spec.plan.cost_schedule_version).schedule_content_hash()
            or type(strategy) is not CapturedOrb15Strategy
            or strategy.configuration_payload()
            != CapturedOrb15Strategy(self).configuration_payload()
        ):
            raise ValueError("ORB signal binding differs from signed intraday/cost/strategy inputs")
        if self.execution and (
            self.spec.plan.tick_size % Decimal(".01")
            or config.assumptions.allow_ltp_fallback
            or self.spec.plan.sizing_slippage_bps < config.assumptions.extra_slippage_bps
        ):
            raise ValueError("governed ORB execution requires compatible tick, depth and slippage")

    def build(self, document, universe, now):
        _utc("ORB feature time", now)
        if universe.instrument_ids != frozenset({self.spec.instrument_id}):
            raise RiskMemoryError("ORB signal policy requires its exact single-instrument universe")
        records = document["records"]
        if len(records) % 2:
            raise RiskMemoryError("ORB captured history has an unresolved intent")
        versions, sources, seen = [], [], {}
        for index in range(0, len(records), 2):
            intent = records[index]["body"]["payload"]
            if intent["operation"] != "ASSESS":
                continue
            observed, processed = decode_input(intent["input"]), decode_input(intent["now"])
            if type(observed) is not FinalizedMinuteBar:
                continue
            if observed.instrument_id != self.spec.instrument_id:
                raise RiskMemoryError("ORB bar outside pinned instrument")
            if (
                observed.provider_id != self.spec.source
                or observed.venue != self.venue
                or observed.session is not SessionPhase.REGULAR
                or observed.lane is not MarketLane.IN_EQUITIES
                or observed.currency != "INR"
                or observed.event_time < self.session_open
            ):
                raise RiskMemoryError("ORB bar outside pinned source/session contract")
            available = max(
                observed.available_time,
                observed.ingestion_time,
                observed.publication_time,
                processed,
            )
            if available > now:
                raise RiskMemoryError("ORB captured prefix contains future evidence")
            if observed.event_time >= self.spec.last_signal_close:
                continue
            verdict = records[index + 1]["body"]["payload"]["result"]["fields"]["verdict"]["value"]
            if verdict not in {"ACCEPTED", "CORRECTION_ACCEPTED", "OUT_OF_ORDER"}:
                continue
            key = (observed.event_time, observed.revision)
            if key in seen:
                if seen[key] != observed.content_hash():
                    raise RiskMemoryError("ambiguous ORB captured revision")
                continue
            seen[key] = observed.content_hash()
            sources.append(
                {
                    "sequence": index + 1,
                    "observation_hash": observed.content_hash(),
                    "available_at": available.isoformat(),
                    "verdict": verdict,
                }
            )
            if len(sources) > self.max_observations:
                raise RiskMemoryError("ORB captured capacity exceeded; no pruning")
            md = MarketData(
                observed.instrument_id,
                observed.event_time,
                observed.open,
                observed.high,
                observed.low,
                observed.close,
                observed.volume,
                observed.provider_id,
                observed.ingestion_time,
                observed.content_hash(),
                adjusted=observed.adjusted,
                raw_ref=observed.source_ref,
            )
            versions.append(
                VersionedObservation(
                    md, observed.revision, available, AvailabilityBasis.INGESTION_RECORDED
                )
            )
        if versions:
            screen = self.spec.screen(
                AvailabilityLedger(versions), self.session_open, now, CostModel()
            )
        elif now < self.session_open + timedelta(
            minutes=1, seconds=self.spec.plan.delivery_lag_seconds
        ):
            screen = {
                "status": "AWAITING_DATA",
                "signal": None,
                "consumed_observations": [],
                "consumed_prefix_sha256": digest([]),
            }
        else:
            raise RiskMemoryError("ORB required minute unavailable in captured history")
        if screen["status"] == "BLOCKED":
            raise RiskMemoryError("ORB " + screen["reason"])
        signal = screen["signal"]
        signal_expired = signal is not None and now > signal["decision_at"] + self.max_signal_delay
        policy_hash = digest(self.configuration_payload())
        prefix = screen["consumed_prefix_sha256"]
        selected = screen["consumed_observations"]
        reference = float(selected[-1]["market_data"]["close"]) if selected else None
        snapshot = FeatureSnapshot(
            self.spec.instrument_id,
            now,
            {
                "orb15_signal": float(screen["status"] == "CANDIDATE" and not signal_expired),
                "orb15_signal_expired": float(signal_expired),
                "allocation": float(self.spec.plan.position_fraction),
                "range_low": float(signal["range_low"]) if signal else 0.0,
                "range_high": float(signal["range_high"]) if signal else 0.0,
            },
            self.contract_version + ":" + policy_hash,
            source_market_data_ids=tuple(digest(jsonable(r)) for r in selected),
            snapshot_id=str(
                uuid5(
                    NAMESPACE_URL, digest([policy_hash, prefix, now.isoformat(), universe.version])
                )
            ),
            data_snapshot_version=prefix,
            universe_version=universe.version,
            is_permitted=True,
            reference_price=reference,
            incomplete=reference is None,
            missing_fields=("finalized_minutes",) if reference is None else (),
            source_refs=tuple(
                MarketDataRef(
                    self.spec.instrument_id, r["market_data"]["timestamp"], self.spec.source
                )
                for r in selected
            ),
        )
        return (snapshot,), {
            "policy": policy_hash,
            "sources": sources,
            "screen": jsonable(screen),
            "snapshots": trace_encode((snapshot,)),
            "actual_source_qualification": False,
            "signal_expired": signal_expired,
        }

    def qualify_candidates(self, candidates, snapshots, lifecycle):
        expected = tuple(
            CapturedOrb15Strategy(self).generate_candidate_trades(snapshots, None, None)
        )
        if tuple(candidates) != expected:
            raise RiskMemoryError("ORB candidates differ from captured signal features")
        attempted = any(r["request"]["side"] == "BUY" for r in lifecycle["body"]["records"])
        return (
            tuple(
                replace(
                    c,
                    action=Action.HOLD,
                    size_hint=None,
                    rationale="ORB signal already submitted in this session",
                    candidate_id=str(uuid5(NAMESPACE_URL, c.candidate_id + ":already-submitted")),
                )
                for c in candidates
            )
            if attempted
            else tuple(candidates)
        )


class CapturedOrb15Strategy:
    """Stateless feature-to-candidate adapter; receives no feed, ledger or authority."""

    def __init__(self, policy):
        if type(policy) is not CapturedOrb15Policy:
            raise ValueError("concrete captured ORB policy required")
        self.policy_hash = digest(policy.configuration_payload())
        self.contract_version = policy.contract_version
        self.instrument_id = policy.spec.instrument_id
        self.strategy_version_id = str(
            uuid5(NAMESPACE_URL, self.contract_version + ":" + self.policy_hash)
        )

    def configuration_payload(self):
        return {
            "contract": self.contract_version,
            "policy_sha256": self.policy_hash,
            "instrument_id": self.instrument_id,
            "strategy_version_id": self.strategy_version_id,
        }

    def generate_candidate_trades(self, snapshots, current, previous):
        rows = []
        for s in snapshots:
            if (
                s.instrument_id != self.instrument_id
                or s.feature_set_version != self.contract_version + ":" + self.policy_hash
            ):
                raise ValueError("captured ORB feature/strategy binding differs")
            if s.is_complete and s.value("orb15_signal") == 1.0:
                rows.append(
                    CandidateTrade(
                        s.instrument_id,
                        s.decision_timestamp,
                        Action.BUY,
                        1.0,
                        (
                            "Captured ORB-15 governed entry/exit; operator risk/sizing required"
                            if self.contract_version == EXECUTION_VERSION
                            else "Captured ORB-15 signal only; operator risk/sizing required; "
                            "brackets unqualified"
                        ),
                        s.snapshot_id,
                        self.strategy_version_id,
                        size_hint=s.value("allocation"),
                        candidate_id=str(
                            uuid5(
                                NAMESPACE_URL,
                                self.strategy_version_id + ":" + s.data_snapshot_version,
                            )
                        ),
                    )
                )
        return rows
