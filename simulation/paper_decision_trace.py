"""Pure replay of captured feature, strategy, risk and sizing evidence (ADR-50)."""

from copy import deepcopy
from dataclasses import replace
from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace

from data.features.universe import make_permitted_universe
from domain.models.enums import OrderState, PortfolioStateSource, RiskVerdict
from domain.models.portfolio import PortfolioState, Position
from domain.models.risk_decision import RiskCheckResult
from risk_execution.broker.adapters.durable_paper import _request_bindings
from risk_execution.order_lifecycle import OrderLifecycleManager, SubmitOutcome
from risk_execution.risk_engine import KillSwitchState, RiskContext, RiskEngine
from risk_execution.sizing import SizingInputs, size_order
from simulation.paper_features import trace_encode
from simulation.paper_feed_recovery import _reference_marks
from simulation.paper_intraday import intraday_candidates
from simulation.paper_reservations import reconstruct_reservations
from simulation.paper_risk_journal import RiskMemoryError
from simulation.paper_settlement import canonical_bytes, digest


def cap_approval(risk, current):
    """Same signed quantity cap for execution and pure verification."""
    return replace(
        risk,
        approved_qty=min(risk.approved_qty, current.max_order_quantity),
        checks_evaluated=risk.checks_evaluated
        + (
            RiskCheckResult(
                "OPERATOR-QTY",
                True,
                "ceiling capped by current signed grant",
                (
                    ("authorization_id", current.authorization_id),
                    ("control_digest", current.control_digest),
                    ("quantity_cap", str(current.max_order_quantity)),
                ),
            ),
        ),
    )


def _require(value, message):
    if not value:
        raise RiskMemoryError(message)


def decisions_payload(results):
    return {
        "tuple": [
            {
                "candidate": trace_encode(r.candidate),
                "risk": trace_encode(r.risk),
                "sizing": trace_encode(r.sizing),
                "submission": None
                if r.submission is None
                else {
                    "outcome": r.submission.outcome.value,
                    "key": r.submission.record.key,
                },
            }
            for r in results
        ]
    }


class DecisionTraceReplay:
    def __init__(self, replay, memory, now):
        self.replay, self.now = replay, now
        self.previous = deepcopy(memory["previous_universe"])
        self.snapshots, self.candidates = None, None
        self.rows, self.evaluations = [], []
        self.features, self.closed, self.last_sizing = None, False, None
        self.pending_submission = False

    def accept(self, kind, payload, heads, memory, window):
        _require(not self.closed, "decision event appears after final trace")
        current = SimpleNamespace(**window)
        universe = make_permitted_universe(current.instruments, self.now)
        if kind == "FEATURES":
            _require(self.features is None, "duplicate feature trace")
            self.replay.advance(heads)
            prefix = {
                **self.replay.feed,
                "records": self.replay.feed["records"][: heads["feed"].sequence],
            }
            self.snapshots, expected = self.replay.components["feature_policy"].build(
                prefix, universe, self.now
            )
            _require(digest(payload) == digest(expected), "captured feature provenance differs")
            self.features = expected
        elif kind == "CANDIDATES":
            _require(
                self.features is not None and self.candidates is None,
                "candidate trace lacks unique features",
            )
            previous = (
                None
                if self.previous is None
                else make_permitted_universe(
                    self.previous["instrument_ids"],
                    datetime.fromisoformat(self.previous["effective_from"]),
                )
            )
            strategy = deepcopy(self.replay.components["strategy"])
            state, _ = self.replay.advance(heads)
            execution_state = None
            if getattr(self.replay.components["feature_policy"], "execution", False):
                from simulation.paper_orb_execution import execution_state as derive

                execution_state = derive(
                    self.replay.components["feature_policy"],
                    self.replay.paper,
                    {
                        **self.replay.broker,
                        "records": self.replay.broker["records"][: heads["broker"].sequence],
                    },
                    {
                        **self.replay.feed,
                        "records": self.replay.feed["records"][: heads["feed"].sequence],
                    },
                    self.now,
                )
                from simulation.paper_daily_loss import with_daily_loss

                execution_state = with_daily_loss(execution_state, memory.get("daily_loss"))
                if execution_state["trigger"] is not None:
                    from simulation.paper_intraday import pending_rows

                    _require(
                        not any(
                            r["request"]["side"] == "BUY" for r in pending_rows(state["lifecycle"])
                        ),
                        "ORB trigger leaves pending entry",
                    )
            self.candidates = intraday_candidates(
                (self.replay.components.get("dispatch_policy") or {}).get("intraday"),
                self.now,
                self.snapshots,
                universe,
                previous,
                strategy,
                state["portfolio"],
                state["lifecycle"],
                feature_policy=self.replay.components["feature_policy"],
                execution_state=execution_state,
            )
            _require(
                digest(payload) == digest(trace_encode(self.candidates)),
                "strategy candidates differ from captured features",
            )
        elif kind == "EVALUATION":
            _require(
                self.candidates is not None
                and len(self.rows) < len(self.candidates)
                and not self.pending_submission,
                "evaluation coverage/order differs",
            )
            candidate = self.candidates[len(self.rows)]
            state, ledger = self.replay.advance(heads)
            manager = OrderLifecycleManager.restore(
                state["lifecycle"], lambda: self.now, self.replay.requests
            )
            exposure = (
                set(ledger["positions"])
                | {candidate.instrument_id}
                | {
                    r.request.instrument_id
                    for r in manager.records()
                    if r.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
                }
            )
            marks = _reference_marks(
                self.replay.pipeline,
                self.replay.last_now,
                self.replay.config.quote_policy,
                exposure,
                self.now,
            )
            pending = reconstruct_reservations(
                manager.records(),
                self.replay.paper.order_statuses(self.replay.paper.authenticate()),
                _request_bindings(self.replay.paper),
                ledger,
                manager.active_halts(),
                broker_head=heads["broker"],
                settlement_head=heads["settlement"],
                reference_marks=marks,
                evaluated_at=self.now,
                max_price_age=self.replay.components["quality_policy"].max_staleness,
            )
            body = state["portfolio"]["body"]
            portfolio = PortfolioState(
                self.now,
                tuple(
                    Position(i, q["quantity"], Decimal(q["cost_basis"]) / q["quantity"])
                    for i, q in body["holdings"].items()
                ),
                Decimal(body["cash"]),
                PortfolioStateSource.BROKER_CONFIRMED,
            )
            equity = ledger["cash"] + sum(
                (Decimal(q) * marks[i].price for i, q in ledger["positions"].items()), Decimal(0)
            )
            context = RiskContext(
                evaluated_at=self.now,
                portfolio=portfolio,
                equity=equity,
                peak_equity=Decimal(memory["peak_equity"]),
                reference_prices={i: m.price for i, m in marks.items()},
                pending_intents=pending.pending_intents,
                permitted_instrument_ids=frozenset(current.instruments),
                universe_version=universe.version,
                account_scope=self.replay.identity.account_id,
                kill_switch=KillSwitchState.INACTIVE,
                drawdown_halt_latched=memory["drawdown_halt_latched"],
                recent_order_timestamps=tuple(
                    datetime.fromisoformat(t) for t in memory["recent_order_timestamps"]
                ),
                snapshot_ids={s.instrument_id: s.snapshot_id for s in self.snapshots},
                research_run_id=current.session_id,
                config_version_id=self.replay.bound.broker_hash,
                expected_risk_rule_version_id=self.replay.bound.risk_rule_version_id,
            )
            risk = RiskEngine(self.replay.components["risk_config"]).evaluate(candidate, context)
            sizing, inputs = None, None
            if risk.final_verdict is RiskVerdict.APPROVE:
                risk = cap_approval(risk, current)
                inputs = SizingInputs(
                    portfolio,
                    equity,
                    marks[candidate.instrument_id].price,
                    research_run_id=current.session_id,
                    **pending.sizing_reservations(candidate.instrument_id),
                )
                sizing = size_order(
                    candidate, risk, inputs, self.replay.components["sizing_config"]
                )
            expected = {
                "candidate_id": candidate.candidate_id,
                "context": trace_encode(context),
                "risk": trace_encode(risk),
                "sizing_inputs": trace_encode(inputs),
                "sizing": trace_encode(sizing),
            }
            _require(digest(payload) == digest(expected), "risk/sizing trace differs from replay")
            self.evaluations.append(expected)
            self.rows.append(
                {
                    "candidate": trace_encode(candidate),
                    "risk": trace_encode(risk),
                    "sizing": trace_encode(sizing),
                    "submission": None,
                }
            )
            self.last_sizing = sizing
            self.pending_submission = sizing is not None and sizing.order_request is not None
        elif kind == "DECISIONS":
            _require(
                self.candidates is not None
                and len(self.rows) == len(self.candidates)
                and not self.pending_submission,
                "incomplete candidate evaluation trace",
            )
            _require(
                digest(payload) == digest({"tuple": self.rows}),
                "final decisions differ from risk/sizing/submission trace",
            )
            self.closed = True
        else:
            raise RiskMemoryError("unknown decision trace event")

    def submission(self, payload, heads, *, duplicate):
        _require(self.pending_submission and not self.closed, "unattributed trace submission")
        request = self.last_sizing.order_request
        _require(
            request.idempotency_key == payload["key"]
            and request.risk_decision_id == payload["approval_id"],
            "trace submission differs from sized request",
        )
        _require(
            trace_encode(self.replay.requests[payload["key"]]) == trace_encode(request),
            "original submitted request differs from sizing replay",
        )
        state, _ = self.replay.advance(heads)
        row = next(
            r
            for r in state["lifecycle"]["body"]["records"]
            if r["request"]["idempotency_key"] == payload["key"]
        )
        outcome = (
            SubmitOutcome.DUPLICATE_NOT_RESENT if duplicate else SubmitOutcome(row["submission"])
        )
        self.rows[-1]["submission"] = {"outcome": outcome.value, "key": payload["key"]}
        self.pending_submission = False

    def finish(self):
        _require(self.closed, "complete captured decision trace is missing")
        return canonical_bytes(
            {
                "features": self.features,
                "candidates": trace_encode(self.candidates),
                "evaluations": self.evaluations,
                "decisions": {"tuple": self.rows},
            }
        )
