"""Opt-in fresh governed paper composition; never adopt a used session (ADR-47)."""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from threading import Lock

from data.features.universe import make_permitted_universe
from data.live.observation import _utc
from data.live.quality import SessionHealth
from domain.models.enums import Action, OrderState, RiskVerdict
from domain.models.feature_snapshot import FeatureSnapshot
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.startup_authority import (
    StartupAuthorityError,
    current_startup_authority,
    require_account_owner,
)
from risk_execution.risk_engine import KillSwitchState, RiskContext, RiskEngine
from risk_execution.sizing import SizingInputs, size_order
from shared.versioning.runtime_artifact import ArtifactError
from simulation.paper_decision_trace import cap_approval, decisions_payload
from simulation.paper_features import trace_encode
from simulation.paper_feed_recovery import PaperFeedCoordinator, _reference_marks
from simulation.paper_intraday import (
    closeout_outcome,
    deadline,
    intraday_candidates,
    require_intraday_clock,
)
from simulation.paper_operating_limits import require_operating_clock
from simulation.paper_settlement import PaperSettlementCoordinator
from simulation.paper_startup import StartupCheckFailure, _check_pending, bind_paper_configuration
from simulation.paper_supervision import SupervisionError, require_supervised_clock


class PaperSessionBlocked(RuntimeError):
    """The fresh session cannot establish safe execution; reconcile/inspect only."""


@dataclass(frozen=True)
class SessionDecision:
    candidate: object
    risk: object
    sizing: object = None
    submission: object = None


class FreshPaperSession:
    def __init__(
        self,
        config,
        model,
        *,
        authority,
        lease,
        clock,
        strategy,
        risk_config,
        sizing_config,
        mapper,
        quality_policy,
        max_silence,
        dispatch_policy=None,
        feature_policy=None,
        account_policy=None,
        account_lease=None,
    ):
        self._config, self._model = config, model
        self._authority, self._lease, self._clock = authority, lease, clock
        self._account_lease = account_lease
        self._require_supervision(dispatch_policy)
        if getattr(feature_policy, "execution", False) and not getattr(
            clock, "fill_limits_required", False
        ):
            raise PaperSessionBlocked("ORB_EXECUTION_CLOCK_REQUIRED")
        require_account_owner(account_policy, account_lease, lease.root, lease.identity)
        self._components = dict(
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
        self._bound = bind_paper_configuration(config, model, **self._components)
        if risk_config.permitted_account_scope != lease.identity.account_id:
            raise PaperSessionBlocked("ACCOUNT_SCOPE_MISMATCH")
        self._engine = RiskEngine(risk_config)
        self._broker = DurablePaperBroker(
            config, model, authority=authority, lease=lease, clock=clock
        )
        self._lock = Lock()
        self._failed, self._closed, self._last_now = False, False, None
        self._previous_universe = None
        self._recent_orders = []
        self._peak = Decimal(config.initial_cash_inr)
        self._drawdown_latched = False
        from simulation.paper_daily_loss import initial_daily_loss

        self._daily_loss = initial_daily_loss(feature_policy, config)
        self._risk_observer = None
        # Validate before creating settlement/feed evidence (which marks ownership used).
        with self._permission():
            pass
        self._settlement = PaperSettlementCoordinator(
            self._broker, self._bound.risk_rule_version_id, clock=clock
        )
        self._feed = PaperFeedCoordinator(
            self._settlement,
            mapper,
            mapper_fingerprint=self._bound.mapper_fingerprint,
            quality_policy=quality_policy,
            max_silence=max_silence,
        )

    def _require_supervision(self, policy):
        require_intraday_clock(policy, self._clock)
        require_operating_clock(policy, self._clock)
        try:
            require_supervised_clock(policy, self._clock, self._lease.identity)
        except SupervisionError as exc:
            raise PaperSessionBlocked("SUPERVISION_CAPABILITY_REQUIRED") from exc

    def _now(self):
        now = self._clock()
        _utc("session processing time", now)
        if self._last_now is not None and now < self._last_now:
            raise PaperSessionBlocked("CLOCK_REGRESSION")
        self._last_now = now
        return now

    @contextmanager
    def _permission(self, *, cycle_time=None):
        self._require_supervision(self._components["dispatch_policy"])
        require_account_owner(
            self._components["account_policy"],
            self._account_lease,
            self._lease.root,
            self._lease.identity,
        )
        check = getattr(self._clock, "check_dispatch", None)
        if check is not None:
            check()
        now = self._now()
        self._broker.require_execution_owner()
        if bind_paper_configuration(self._config, self._model, **self._components) != self._bound:
            raise PaperSessionBlocked("CONFIGURATION_CHANGED")
        if cycle_time is not None and now != cycle_time:
            raise PaperSessionBlocked("STALE_CYCLE")
        with current_startup_authority(
            self._authority,
            self._lease.identity,
            self._config,
            self._model,
            self._bound.hashes,
            now=now,
        ) as current:
            yield now, current

    @contextmanager
    def _action(self, *, safety_only=False):
        if not self._lock.acquire(blocking=False):
            raise PaperSessionBlocked("CONCURRENT_ACTION")
        try:
            if self._closed or (self._failed and not safety_only):
                raise PaperSessionBlocked("SESSION_BLOCKED")
            yield
        except (StartupAuthorityError, StartupCheckFailure, ArtifactError) as exc:
            self._failed = True
            raise PaperSessionBlocked(
                getattr(exc, "code", "INVALID_CONFIGURATION_ARTIFACT")
            ) from exc
        except BaseException:
            self._failed = True
            raise
        finally:
            self._lock.release()

    def risk_memory(self):
        universe = self._previous_universe
        memory = {
            "peak_equity": str(self._peak),
            "drawdown_halt_latched": self._drawdown_latched,
            "recent_order_timestamps": [t.isoformat() for t in self._recent_orders],
            "previous_universe": None
            if universe is None
            else {
                "version": universe.version,
                "instrument_ids": sorted(universe.instrument_ids),
                "effective_from": universe.effective_from.isoformat(),
            },
        }
        if self._daily_loss is not None:
            from copy import deepcopy

            memory["daily_loss"] = deepcopy(self._daily_loss)
        return memory

    def _risk_event(self, kind, payload):
        if self._risk_observer is not None:
            self._risk_observer(kind, payload)

    def _valuation(self, now, extra=()):
        if self._feed.quality_health(now=now)[0] is not SessionHealth.OK:
            raise PaperSessionBlocked("QUALITY_NOT_HEALTHY")
        marks = self._feed.reference_marks(
            self._settlement.exposure_instruments() | frozenset(extra), now=now
        )
        reservations = self._settlement.pending_reservations(
            marks, evaluated_at=now, max_price_age=self._components["quality_policy"].max_staleness
        )
        if reservations.active_halt_ids:
            raise PaperSessionBlocked("ACTIVE_HALT")
        portfolio = self._settlement.portfolio_state(now)
        equity = reservations.cash + sum(
            (Decimal(r.held_quantity) * r.mark.price for r in reservations.instruments), Decimal(0)
        )
        self._peak = max(self._peak, equity)
        self._drawdown_latched |= self._engine.drawdown_breached(equity, self._peak)
        daily = {}
        if self._daily_loss is not None:
            from simulation.paper_daily_loss import observe_daily_loss

            self._daily_loss = observe_daily_loss(
                self._components["feature_policy"],
                self._config,
                self._model,
                self._broker,
                self._feed._pipeline,
                now,
                self._daily_loss,
            )
            daily["daily_loss"] = self._daily_loss
        self._risk_event(
            "VALUATION",
            {
                "now": now.isoformat(),
                "equity": str(equity),
                "instruments": sorted(marks),
                **daily,
            },
        )
        return portfolio, equity, marks, reservations

    def process(self, item):
        with self._action():
            with self._permission() as (now, _):
                result = self._feed.process(item, now=now)
            # Observe valid held marks after each capture, even outside decision cycles.
            if (
                self._settlement.exposure_instruments()
                and self._feed.quality_health(now=now)[0] is SessionHealth.OK
            ):
                self._valuation(now)
            return result

    def assess(self, observation):
        with self._action():
            with self._permission() as (now, _):
                return self._feed.assess(observation, now=now)

    def decide(self, snapshots=None):
        """Run the bound strategy; caller approvals, quantities and risk contexts are not inputs."""
        with self._action():
            with self._permission() as (now, current):
                universe = make_permitted_universe(current.instruments, now)
                feature_policy = self._components["feature_policy"]
                if feature_policy is not None:
                    if snapshots is not None:
                        raise PaperSessionBlocked("CALLER_FEATURES_FORBIDDEN")
                    self._feed._check()
                    snapshots, evidence = feature_policy.build(
                        self._feed._journal.document, universe, now
                    )
                    self._risk_event("FEATURES", evidence)
                snapshots = tuple(snapshots)
                if (
                    any(
                        not isinstance(s, FeatureSnapshot) or s.decision_timestamp != now
                        for s in snapshots
                    )
                    or len({s.instrument_id for s in snapshots}) != len(snapshots)
                    or {s.instrument_id for s in snapshots} != current.instruments
                    or any(
                        s.universe_version != universe.version or not s.is_permitted
                        for s in snapshots
                    )
                ):
                    raise PaperSessionBlocked("INVALID_CYCLE_SNAPSHOTS")
                # Do not hold the operator lock while arbitrary strategy code runs.
            execution_state = self.orb_execution_state()
            if execution_state["trigger"] is not None:
                for key in self.pending_entries():
                    self._settlement.cancel(key)
            candidates = intraday_candidates(
                (self._components["dispatch_policy"] or {}).get("intraday"),
                now,
                snapshots,
                universe,
                self._previous_universe,
                self._components["strategy"],
                self._settlement.portfolio_snapshot(),
                self._settlement.lifecycle_snapshot(),
                feature_policy=feature_policy,
                execution_state=execution_state,
            )
            if len(candidates) > len(snapshots) or len(
                {c.instrument_id for c in candidates}
            ) != len(candidates):
                raise PaperSessionBlocked("INVALID_STRATEGY_RESULT")
            if feature_policy is not None:
                self._risk_event("CANDIDATES", trace_encode(candidates))
            results = []
            for candidate in candidates:
                # Recheck current STOP/config/time after strategy execution and for EACH order.
                with self._permission(cycle_time=now) as (_, current):
                    if (
                        candidate.strategy_version_id
                        != self._components["strategy"].strategy_version_id
                    ):
                        raise PaperSessionBlocked("STRATEGY_ATTRIBUTION_MISMATCH")
                    if candidate.instrument_id not in current.instruments:
                        raise PaperSessionBlocked("CURRENT_SCOPE_MISMATCH")
                    portfolio, equity, marks, pending = self._valuation(
                        now, (candidate.instrument_id,)
                    )
                    _check_pending(pending, self._components["risk_config"], current)
                    if any(r.quantity > current.max_order_quantity for r in pending.orders):
                        raise PaperSessionBlocked("CURRENT_SCOPE_MISMATCH")
                    lo = now - timedelta(
                        seconds=self._components["risk_config"].order_rate_window_seconds
                    )
                    self._recent_orders = [t for t in self._recent_orders if lo < t <= now]
                    self._risk_event("RATE_WINDOW", {"now": now.isoformat()})
                    context = RiskContext(
                        evaluated_at=now,
                        portfolio=portfolio,
                        equity=equity,
                        peak_equity=self._peak,
                        reference_prices={i: m.price for i, m in marks.items()},
                        pending_intents=pending.pending_intents,
                        permitted_instrument_ids=current.instruments,
                        universe_version=universe.version,
                        account_scope=self._lease.identity.account_id,
                        kill_switch=KillSwitchState.INACTIVE,
                        drawdown_halt_latched=self._drawdown_latched,
                        recent_order_timestamps=tuple(self._recent_orders),
                        snapshot_ids={s.instrument_id: s.snapshot_id for s in snapshots},
                        research_run_id=current.session_id,
                        config_version_id=self._bound.broker_hash,
                        expected_risk_rule_version_id=self._bound.risk_rule_version_id,
                    )
                    risk = self._engine.evaluate(candidate, context)
                    if risk.final_verdict is not RiskVerdict.APPROVE:
                        if feature_policy is not None:
                            self._risk_event(
                                "EVALUATION",
                                {
                                    "candidate_id": candidate.candidate_id,
                                    "context": trace_encode(context),
                                    "risk": trace_encode(risk),
                                    "sizing_inputs": None,
                                    "sizing": None,
                                },
                            )
                        results.append(SessionDecision(candidate, risk))
                        continue
                    risk = cap_approval(risk, current)
                    sizing_inputs = SizingInputs(
                        portfolio,
                        equity,
                        marks[candidate.instrument_id].price,
                        research_run_id=current.session_id,
                        **pending.sizing_reservations(candidate.instrument_id),
                    )
                    sizing = size_order(
                        candidate,
                        risk,
                        sizing_inputs,
                        self._components["sizing_config"],
                    )
                    if feature_policy is not None:
                        self._risk_event(
                            "EVALUATION",
                            {
                                "candidate_id": candidate.candidate_id,
                                "context": trace_encode(context),
                                "risk": trace_encode(risk),
                                "sizing_inputs": trace_encode(sizing_inputs),
                                "sizing": trace_encode(sizing),
                            },
                        )
                    submission = None
                    if sizing.order_request is not None:
                        # Recheck the cycle and configuration after risk/sizing.
                        with self._permission(cycle_time=now):
                            dispatch_check = getattr(self._clock, "check_dispatch", None)
                            if dispatch_check is not None:
                                dispatch_check(instrument_id=sizing.order_request.instrument_id)
                            submission = self._settlement.submit(sizing.order_request, risk)
                        self._recent_orders.append(now)
                        self._risk_event(
                            "SUBMISSION",
                            {
                                "now": now.isoformat(),
                                "key": sizing.order_request.idempotency_key,
                                "approval_id": risk.risk_decision_id,
                            },
                        )
                    results.append(SessionDecision(candidate, risk, sizing, submission))
            # A zero-candidate cycle must not hide a STOP/configuration change in strategy code.
            with self._permission(cycle_time=now):
                if feature_policy is not None:
                    self._risk_event("DECISIONS", decisions_payload(results))
                self._previous_universe = universe
                self._risk_event("UNIVERSE", self.risk_memory()["previous_universe"])
            return tuple(results)

    def execute_quote(self, instrument_id):
        with self._action():
            with self._permission() as (now, current):
                intraday = (self._components["dispatch_policy"] or {}).get("intraday")
                if intraday is not None and now >= deadline(intraday, "entry_cutoff"):
                    for key in self.pending_entries():
                        self._settlement.cancel(key)
                if self._settlement.exposure_instruments() - current.instruments:
                    raise PaperSessionBlocked("CURRENT_SCOPE_MISMATCH")
                if instrument_id not in current.instruments:
                    raise PaperSessionBlocked("CURRENT_SCOPE_MISMATCH")
                _, _, _, pending = self._valuation(now, (instrument_id,))
                if self._daily_loss is not None and self._daily_loss["latched"]:
                    for key in self.pending_entries():
                        self._settlement.cancel(key)
                _check_pending(pending, self._components["risk_config"], current)
                if any(r.quantity > current.max_order_quantity for r in pending.orders):
                    raise PaperSessionBlocked("CURRENT_SCOPE_MISMATCH")
                if self._drawdown_latched and any(
                    r.instrument_id == instrument_id and r.pending_buy_qty
                    for r in pending.instruments
                ):
                    raise PaperSessionBlocked("DRAWDOWN_HALT")
                limits = None
                fp = self._components["feature_policy"]
                if getattr(fp, "execution", False):
                    from simulation.paper_feed_recovery import _eligible
                    from simulation.paper_orb_execution import entry_limits

                    if self.orb_execution_state()["trigger"] is not None:
                        for key in self.pending_entries():
                            self._settlement.cancel(key)
                    tick, _ = _eligible(
                        self._feed._pipeline, instrument_id, now, self._config.quote_policy
                    )
                    if tick is None:
                        raise PaperSessionBlocked("ORB_CURRENT_BOOK_REQUIRED")
                    limits = entry_limits(fp, self._broker, self._feed._journal.document, tick, now)
                result = self._feed.execute_quote(instrument_id, now=now, fill_limits=limits)
                self._valuation(now, (instrument_id,))
                return result

    def cancel(self, key):
        """Confirmed cancellation can reduce pending risk after wrapper denial."""
        with self._action(safety_only=True):
            self._now()
            return self._settlement.cancel(key)

    def orb_execution_state(self, now=None):
        fp = self._components["feature_policy"]
        if not getattr(fp, "execution", False):
            return {"trigger": None, "bracket": None}
        from simulation.paper_orb_execution import execution_state

        self._feed._check()
        token = (self._feed._journal.head, self._broker._journal.head)
        if getattr(self, "_orb_token", None) != token:
            self._orb_base_state = execution_state(
                fp,
                self._broker,
                self._broker._journal._document,
                self._feed._journal.document,
                self._now() if now is None else now,
            )
            self._orb_token = token
        from simulation.paper_daily_loss import with_daily_loss

        self._orb_state = with_daily_loss(self._orb_base_state, self._daily_loss)
        return self._orb_state

    def check_dispatch_quote(self, now, instrument_id):
        """Owner-thread read of captured eligibility during an in-progress broker transaction."""
        self._broker._require_owner()
        pipeline = self._feed._pipeline
        if pipeline.quality.health(now)[0] is not SessionHealth.OK:
            raise PaperSessionBlocked("QUALITY_NOT_HEALTHY")
        _reference_marks(
            pipeline, self._feed._last_now, self._config.quote_policy, (instrument_id,), now
        )

    def cancel_all(self):
        """Safety-only cancellation; return only after all known pending orders are terminal."""
        with self._action(safety_only=True):
            self._now()
            return self._settlement.cancel_all()

    def pending_entries(self):
        return tuple(
            r.key
            for r in self._settlement._manager.records()
            if r.request.side is Action.BUY
            and r.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
        )

    def cancel_entries(self):
        with self._action(safety_only=True):
            self._now()
            return tuple(self._settlement.cancel(key) for key in self.pending_entries())

    def intraday_close(self):
        with self._action(safety_only=True):
            result = closeout_outcome(
                self._components["dispatch_policy"]["intraday"],
                self._now(),
                self._settlement.portfolio_snapshot(),
                self._settlement.lifecycle_snapshot(),
            )
            self._risk_event("INTRADAY_CLOSE", result)
            return result

    def reconcile_if_due(self):
        """Avoid durable no-op heartbeat traffic while checking TTL independently of quotes."""
        with self._action(safety_only=True):
            now = self._now()
            return self._settlement.heartbeat(now) if self._broker.heartbeat_due(now) else ()

    def reconcile(self):
        """Safety-only heartbeat/confirmed cancellation; permitted even after wrapper denial."""
        with self._action(safety_only=True):
            return self._settlement.heartbeat(self._now())

    def snapshot(self):
        with self._action(safety_only=True):
            return {
                "failed": self._failed,
                "peak_equity": self._peak,
                "drawdown_halt_latched": self._drawdown_latched,
                "recent_order_timestamps": tuple(self._recent_orders),
                "portfolio": self._settlement.portfolio_snapshot(),
                "lifecycle": self._settlement.lifecycle_snapshot(),
                "broker_head": self._broker.journal_head,
                "settlement_head": self._settlement.head,
                "feed_head": self._feed.head,
                "configuration_hashes": self._bound.hashes,
            }

    def close(self):
        with self._action(safety_only=True):
            self._closed = True
            self._lease.close()
