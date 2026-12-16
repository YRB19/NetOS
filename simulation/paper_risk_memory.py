"""Read-only reconstruction of observed risk memory and physical dispatch checks (ADR-49)."""

import json
import math
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal

from data.features.universe import make_permitted_universe
from data.live.observation import _utc
from data.live.quality import SessionHealth
from risk_execution.broker.adapters.durable_paper import _replay, locked_paper_recovery
from risk_execution.broker.adapters.paper_internal import InternalPaperBroker
from risk_execution.broker.paper_journal import JournalHead, read_execution_journal, unpack_input
from risk_execution.broker.startup_authority import verified_dispatch_windows
from risk_execution.risk_engine import RiskEngine
from simulation.paper_daily_loss import initial_daily_loss, observe_daily_loss, with_daily_loss
from simulation.paper_decision_trace import DecisionTraceReplay
from simulation.paper_feed_journal import POLICY as FEED_POLICY
from simulation.paper_feed_journal import decode_input, read_feed_journal
from simulation.paper_feed_recovery import (
    _advance,
    _apply,
    _new_pipeline,
    _reference_marks,
    _state,
    recover_feed_from_locked_broker,
)
from simulation.paper_intraday import closeout_outcome, deadline
from simulation.paper_risk_journal import MAX_EVENTS, POLICY, RiskMemoryError, read_risk_journal
from simulation.paper_settlement import _read, canonical_bytes, digest
from simulation.paper_startup import bind_paper_configuration


def _require(condition, message):
    if not condition:
        raise RiskMemoryError(message)


def _time(value):
    result = datetime.fromisoformat(value)
    _utc("risk evidence time", result)
    _require(result.isoformat() == value, "noncanonical risk time")
    return result


def _head(value):
    _require(set(value) == {"sequence", "digest"}, "invalid risk anchor schema")
    return JournalHead(**value)


def _anchors(document, genesis):
    return {0: genesis, **{r["body"]["sequence"]: r["digest"] for r in document["records"]}}


@dataclass(frozen=True)
class RecoveredRiskMemory:
    peak_equity: Decimal
    drawdown_halt_latched: bool
    recent_order_timestamps: tuple[datetime, ...]
    previous_universe: bytes
    dispatch_policy: bytes
    dispatch_receipts: tuple[bytes, ...]
    broker_head: JournalHead
    settlement_head: JournalHead
    feed_head: JournalHead
    risk_head: JournalHead
    evidence_hash: str
    decision_traces: tuple[bytes, ...] = ()
    feature_provenance_qualified: bool = False
    intraday_outcome: bytes | None = None
    orb_execution: bytes | None = None
    daily_loss: bytes | None = None
    execution_reopen_allowed: bool = field(default=False, init=False)


class _Replay:
    def __init__(
        self, config, model, components, broker, settlement, feed, requests, identity, bound
    ):
        self.requests, self.identity, self.bound = requests, identity, bound
        self.config, self.components = config, components
        self.broker, self.settlement, self.feed = broker, settlement, feed
        self.paper = InternalPaperBroker(config, model)
        self.pipeline = _new_pipeline(
            components["mapper"], components["quality_policy"], components["max_silence"]
        )
        self.bi, self.fi, self.last_now = 0, 0, None

    def advance(self, heads):
        b, f = heads["broker"].sequence, heads["feed"].sequence
        _require(b % 2 == f % 2 == 0, "risk state observes unresolved execution/feed intent")
        _require(b >= self.bi and f >= self.fi, "risk prefix replay regressed")
        while self.bi < b:
            intent = self.broker["records"][self.bi]["body"]["payload"]
            _replay(self.paper, intent["operation"], unpack_input(intent["input"]))
            self.bi += 2
        while self.fi < f:
            intent = self.feed["records"][self.fi]["body"]["payload"]
            effect = self.feed["records"][self.fi + 1]["body"]["payload"]
            now = decode_input(intent["now"])
            self.last_now = _advance(self.last_now, now)
            if intent["operation"] != "EXECUTE":
                _apply(self.pipeline, intent["operation"], decode_input(intent["input"]), now)
            _require(
                digest(_state(self.pipeline, self.last_now)) == effect["after_state"],
                "risk feed-prefix replay differs",
            )
            self.fi += 2
        state = self.settlement["records"][heads["settlement"].sequence - 1]["body"]
        _require(
            state["broker_head"] == asdict(heads["broker"]),
            "risk settlement and broker prefixes differ",
        )
        ledger = self.paper.ledger_snapshot()
        portfolio = state["portfolio"]["body"]
        _require(
            Decimal(portfolio["cash"]) == ledger["cash"]
            and {i: q["quantity"] for i, q in portfolio["holdings"].items() if q["quantity"]}
            == ledger["positions"],
            "risk accounting prefixes differ",
        )
        return state, ledger

    def valuation(self, payload, heads, now, daily_loss=None):
        _require(
            set(payload)
            == {"now", "equity", "instruments"}
            | ({"daily_loss"} if daily_loss is not None else set()),
            "invalid valuation schema",
        )
        _require(_time(payload["now"]) == now, "valuation differs from logical action time")
        state, ledger = self.advance(heads)
        instruments = payload["instruments"]
        _require(
            isinstance(instruments, list) and instruments == sorted(set(instruments)),
            "noncanonical valuation instruments",
        )
        exposure = set(ledger["positions"])
        for row in state["lifecycle"]["body"]["records"]:
            if row["history"][-1]["to"] in ("ACKNOWLEDGED", "PARTIALLY_FILLED"):
                exposure.add(row["request"]["instrument_id"])
        _require(exposure <= set(instruments), "valuation omits held/pending exposure")
        _require(
            self.pipeline.quality.health(now)[0] is SessionHealth.OK,
            "risk valuation quality is unhealthy",
        )
        marks = _reference_marks(
            self.pipeline, self.last_now, self.config.quote_policy, instruments, now
        )
        equity = ledger["cash"] + sum(
            (Decimal(q) * marks[i].price for i, q in ledger["positions"].items()), Decimal(0)
        )
        _require(str(equity) == payload["equity"], "recorded equity differs from replay")
        if daily_loss is not None:
            expected = observe_daily_loss(
                self.components["feature_policy"],
                self.config,
                self.paper._neutral,
                self.paper,
                self.pipeline,
                now,
                daily_loss,
            )
            _require(
                digest(payload["daily_loss"]) == digest(expected),
                "daily loss observation differs from replay",
            )
        return equity


def _dispatch_receipt(payload, now, policy, windows, previous, supervision_binding=None):
    _require(
        set(payload)
        == {
            "logical_time",
            "sample_monotonic",
            "checked_at",
            "checked_monotonic",
            "completed_at",
            "completed_monotonic",
            "sample_system_monotonic",
            "checked_system_monotonic",
            "completed_system_monotonic",
            "instrument_id",
            "window",
        }
        | ({"supervision"} if "supervision" in policy else set())
        | ({"operating"} if "operating" in policy else set())
        | ({"intraday_order"} if "intraday" in policy and "intraday_order" in payload else set()),
        "invalid physical dispatch receipt schema",
    )
    if "supervision" in policy:
        ack = payload["supervision"]
        _require(
            isinstance(ack, dict)
            and set(ack)
            == {
                "binding_hash",
                "sequence",
                "nonce",
                "kind",
                "ack",
            }
            and ack["binding_hash"] == supervision_binding
            and type(ack["sequence"]) is int
            and 0 < ack["sequence"] <= policy["supervision"]["max_checks"]
            and ack["kind"] == "CHECK"
            and isinstance(ack["nonce"], str)
            and len(ack["nonce"]) == 64
            and all(c in "0123456789abcdef" for c in ack["nonce"])
            and ack["ack"] == digest({k: v for k, v in ack.items() if k != "ack"}),
            "invalid supervision acknowledgment receipt",
        )
    logical, checked, completed = map(
        _time, (payload["logical_time"], payload["checked_at"], payload["completed_at"])
    )
    samples = [
        float.fromhex(payload[k])
        for k in ("sample_monotonic", "checked_monotonic", "completed_monotonic")
    ]
    system_fields = (
        "sample_system_monotonic",
        "checked_system_monotonic",
        "completed_system_monotonic",
    )
    system = [float.fromhex(payload[k]) for k in system_fields]
    _require(
        all(
            math.isfinite(v) and float(v).hex() == payload[k]
            for k, v in zip(system_fields, system, strict=True)
        )
        and system[0] <= system[1] <= system[2],
        "invalid system monotonic receipt",
    )
    _require(
        all(
            math.isfinite(v) and float(v).hex() == payload[k]
            for k, v in zip(
                ("sample_monotonic", "checked_monotonic", "completed_monotonic"),
                samples,
                strict=True,
            )
        ),
        "invalid physical monotonic receipt",
    )
    _require(
        logical == now
        and logical <= checked <= completed
        and samples[0] <= samples[1] <= samples[2],
        "physical clock regression",
    )
    timeout = timedelta(microseconds=policy["action_timeout_us"])
    _require(
        completed - logical < timeout
        and samples[2] - samples[0] < timeout.total_seconds()
        and system[2] - system[0] < timeout.total_seconds(),
        "physical action expired",
    )
    if previous is not None:
        _require(
            samples[0] == previous[0] and samples[1] >= previous[1] and checked >= previous[2],
            "physical checks regress within action",
        )
        _require(
            system[0] == previous[3] and system[1] >= previous[4],
            "system checks regress within action",
        )
    window = payload["window"]
    expected, issued = windows[(window["control_sequence"], window["control_digest"])]
    _require(digest(window) == digest(expected), "physical signed-window receipt differs")
    _require(
        _time(issued) <= checked
        and _time(window["valid_from"]) <= logical
        and completed < _time(window["expires_at"]),
        "physical signed window expired",
    )
    instrument = payload["instrument_id"]
    _require(
        instrument is None or instrument in window["instruments"],
        "physical dispatch instrument outside signed scope",
    )
    return samples[0], samples[2], completed, system[0], system[2]


def _reduce(document, tables, replay, risk_config, policy, windows):
    memory = {
        "peak_equity": str(Decimal(replay.config.initial_cash_inr)),
        "drawdown_halt_latched": False,
        "recent_order_timestamps": [],
        "previous_universe": None,
    }
    daily = initial_daily_loss(replay.components.get("feature_policy"), replay.config)
    if daily is not None:
        memory["daily_loss"] = daily
    records, receipts, previous, covered = document["records"], [], None, set()
    traces = []
    intraday_outcome = None
    safety_actions = {
        "cancel_all",
        "heartbeat",
        "intraday_cancel_entries",
        "intraday_close",
        "daily_loss_cancel_entries",
    }
    engine = RiskEngine(risk_config)
    last_now, last_physical = None, None
    last_control = 0
    last_supervision = 0
    operating_start, operating_actions = None, 0
    supervision_binding = None
    if "supervision" in policy:
        supervision_binding = digest(
            {
                "schema": policy["supervision"]["policy"],
                "identity": document["header"]["identity"],
                "policy": policy["supervision"],
            }
        )

    def anchors(raw):
        nonlocal previous
        _require(set(raw) == set(tables), "invalid risk anchors")
        heads = {name: _head(value) for name, value in raw.items()}
        for name, head in heads.items():
            _require(
                tables[name].get(head.sequence) == head.digest,
                "risk anchor is absent from verified history",
            )
            if previous is not None:
                _require(head.sequence >= previous[name].sequence, "risk anchors regressed")
        previous = heads
        return heads

    _require(len(records) % 2 == 0, "unresolved risk intent; inspect accounting separately")
    for index in range(0, len(records), 2):
        intent = records[index]["body"]["payload"]
        effect = records[index + 1]["body"]["payload"]
        _require(
            set(intent) == {"action", "logical_time", "memory", "heads"}
            and set(effect) == {"intent_digest", "events", "memory", "heads"}
            and effect["intent_digest"] == records[index]["digest"],
            "risk pair schema differs",
        )
        _require(
            intent["action"]
            in {
                "process",
                "assess",
                "decide",
                "decision_cycle",
                "execute_quote",
                "cancel_all",
                "heartbeat",
                "intraday_cancel_entries",
                "intraday_close",
                "daily_loss_cancel_entries",
            },
            "unknown risk action",
        )
        if intent["action"].startswith("intraday_"):
            _require("intraday" in policy, "intraday action lacks signed policy")
        if "operating" in policy and intent["action"] not in safety_actions:
            operating_actions += 1
            _require(
                operating_actions <= policy["operating"]["max_actions"],
                "operating action limit exceeded",
            )
        now = _time(intent["logical_time"])
        _require(last_now is None or now >= last_now, "risk action clock regressed")
        last_now = now
        _require(digest(intent["memory"]) == digest(memory), "risk action pre-memory differs")
        start = anchors(intent["heads"])
        start_state, _ = replay.advance(start)
        fill_start = len(replay.paper.paper_fills)
        trace = (
            DecisionTraceReplay(replay, memory, now)
            if (
                replay.components.get("feature_policy") is not None
                and intent["action"] in {"decide", "decision_cycle"}
            )
            else None
        )
        if index == 0:
            _require(
                {k: v.sequence for k, v in start.items()}
                == {
                    "broker": 0,
                    "settlement": 1,
                    "feed": 0,
                },
                "risk evidence does not begin at fresh composition",
            )
        replay.advance(start)
        events = effect["events"]
        _require(
            isinstance(events, list) and len(events) <= MAX_EVENTS, "risk event capacity exceeded"
        )
        physical, valuation_count, universe_count, last_kind = None, 0, 0, None
        order_checks = set()
        for event in events:
            _require(set(event) == {"kind", "payload", "heads"}, "invalid risk event schema")
            heads = anchors(event["heads"])
            kind, payload = event["kind"], event["payload"]
            if kind == "DISPATCH":
                first_check = physical is None
                physical = _dispatch_receipt(
                    payload, now, policy, windows, physical, supervision_binding
                )
                if "intraday_order" in payload:
                    order = payload["intraday_order"]
                    _require(
                        isinstance(order, dict) and set(order) == {"key", "side", "instrument_id"},
                        "invalid intraday order receipt",
                    )
                    request = replay.requests[order["key"]]
                    _require(
                        order["side"] != "BUY" or not memory.get("daily_loss", {}).get("latched"),
                        "daily loss halt admitted a BUY",
                    )
                    _require(
                        request.side.value == order["side"]
                        and request.instrument_id
                        == order["instrument_id"]
                        == payload["instrument_id"]
                        and deadline(policy["intraday"], "opens_at") <= _time(payload["checked_at"])
                        and _time(payload["completed_at"])
                        < deadline(
                            policy["intraday"],
                            "entry_cutoff" if order["side"] == "BUY" else "flat_by",
                        ),
                        "intraday order receipt violates schedule or request",
                    )
                    order_checks.add(order["key"])
                if "operating" in policy:
                    observation = payload["operating"]
                    _require(
                        type(observation) is dict
                        and set(observation) == {"started_system_monotonic", "action_index"},
                        "invalid operating receipt",
                    )
                    started = float.fromhex(observation["started_system_monotonic"])
                    _require(
                        math.isfinite(started)
                        and started >= 0
                        and float(started).hex() == observation["started_system_monotonic"],
                        "invalid operating start",
                    )
                    if operating_start is None:
                        operating_start = started
                    _require(
                        started == operating_start
                        and type(observation["action_index"]) is int
                        and observation["action_index"] == operating_actions
                        and operating_actions > 0,
                        "operating receipt continuity mismatch",
                    )
                    _require(
                        started <= physical[3] <= physical[4]
                        and physical[4] - started
                        < policy["operating"]["max_duration_us"] / 1000000,
                        "operating duration exceeded",
                    )
                if "supervision" in policy:
                    sequence = payload["supervision"]["sequence"]
                    _require(sequence > last_supervision, "supervision receipt sequence regressed")
                    last_supervision = sequence
                if last_physical is not None:
                    _require(
                        _time(payload["checked_at"]) >= last_physical[2]
                        and float.fromhex(payload["checked_monotonic"]) >= last_physical[1]
                        and float.fromhex(payload["checked_system_monotonic"]) >= last_physical[4]
                        and (
                            not first_check
                            or float.fromhex(payload["sample_system_monotonic"]) >= last_physical[4]
                        ),
                        "physical checks regress across actions",
                    )
                sequence = payload["window"]["control_sequence"]
                _require(sequence >= last_control, "physical control history regressed")
                last_control, last_physical = sequence, physical
                receipts.append(canonical_bytes(payload))
            elif kind == "VALUATION":
                equity = replay.valuation(payload, heads, now, memory.get("daily_loss"))
                if "daily_loss" in memory:
                    memory["daily_loss"] = payload["daily_loss"]
                peak = max(Decimal(memory["peak_equity"]), equity)
                memory["peak_equity"] = str(peak)
                memory["drawdown_halt_latched"] |= engine.drawdown_breached(equity, peak)
                valuation_count += 1
            elif kind == "RATE_WINDOW":
                _require(
                    set(payload) == {"now"}
                    and _time(payload["now"]) == now
                    and last_kind == "VALUATION",
                    "rate window lacks fresh valuation",
                )
                lo = now - timedelta(seconds=risk_config.order_rate_window_seconds)
                memory["recent_order_timestamps"] = [
                    t for t in memory["recent_order_timestamps"] if lo < _time(t) <= now
                ]
            elif kind == "SUBMISSION":
                _require(
                    set(payload) == {"now", "key", "approval_id"}
                    and _time(payload["now"]) == now
                    and valuation_count > 0,
                    "submission lacks risk valuation",
                )
                state, _ = replay.advance(heads)
                row = next(
                    r
                    for r in state["lifecycle"]["body"]["records"]
                    if r["request"]["idempotency_key"] == payload["key"]
                )
                _require(
                    row["approval_id"] == payload["approval_id"], "submission approval differs"
                )
                memory["recent_order_timestamps"].append(now.isoformat())
                if trace is not None:
                    trace.submission(payload, heads, duplicate=payload["key"] in covered)
                covered.add(payload["key"])
            elif kind == "INTRADAY_CLOSE":
                _require(
                    intent["action"] == "intraday_close"
                    and "intraday" in policy
                    and intraday_outcome is None,
                    "unexpected intraday close evidence",
                )
                state, _ = replay.advance(heads)
                expected = closeout_outcome(
                    policy["intraday"], now, state["portfolio"], state["lifecycle"]
                )
                _require(
                    digest(payload) == digest(expected), "intraday close differs from accounting"
                )
                intraday_outcome = canonical_bytes(expected)
            elif kind in {"FEATURES", "CANDIDATES", "EVALUATION", "DECISIONS"}:
                _require(trace is not None and physical is not None, "unexpected decision trace")
                trace.accept(kind, payload, heads, memory, json.loads(receipts[-1])["window"])
            elif kind == "UNIVERSE":
                universe = make_permitted_universe(payload["instrument_ids"], now)
                expected = {
                    "version": universe.version,
                    "instrument_ids": sorted(universe.instrument_ids),
                    "effective_from": now.isoformat(),
                }
                _require(
                    digest(payload) == digest(expected) and receipts, "universe evidence differs"
                )
                _require(
                    payload["instrument_ids"] == json.loads(receipts[-1])["window"]["instruments"],
                    "universe differs from signed scope",
                )
                memory["previous_universe"] = expected
                universe_count += 1
            else:
                raise RiskMemoryError("unknown risk memory event")
            if kind != "DISPATCH":
                last_kind = kind
        end = anchors(effect["heads"])
        state, ledger = replay.advance(end)
        action = intent["action"]
        if action == "intraday_close":
            _require(
                sum(e["kind"] == "INTRADAY_CLOSE" for e in events) == 1,
                "intraday close requires exactly one accounting observation",
            )
        if action == "daily_loss_cancel_entries":
            _require(memory.get("daily_loss", {}).get("latched"), "daily cancellation lacks halt")
            _require(
                not any(
                    r["request"]["side"] == "BUY"
                    and r["history"][-1]["to"] not in {"FILLED", "CANCELLED", "REJECTED"}
                    for r in state["lifecycle"]["body"]["records"]
                ),
                "daily cancellation leaves an active entry",
            )
        if action in {"intraday_cancel_entries", "daily_loss_cancel_entries"}:
            if action == "intraday_cancel_entries":
                _require(
                    now >= deadline(policy["intraday"], "entry_cutoff"),
                    "entry cancellation too early",
                )
            entries = {
                r["broker_order_id"]
                for r in start_state["lifecycle"]["body"]["records"]
                if r["request"]["side"] == "BUY"
            }
            for record in replay.broker["records"][
                start["broker"].sequence : end["broker"].sequence : 2
            ]:
                operation = record["body"]["payload"]
                _require(
                    operation["operation"] == "CANCEL"
                    and unpack_input(operation["input"])["broker_order_id"] in entries,
                    "entry cancellation changed another broker operation",
                )
        risk_action = action not in safety_actions
        _require(not risk_action or physical is not None, "action lacks physical dispatch receipt")
        if "intraday" in policy and risk_action:
            _require(
                physical[2] < deadline(policy["intraday"], "flat_by"),
                "physical intraday session deadline expired",
            )
            placed = {
                unpack_input(r["body"]["payload"]["input"])["request"].idempotency_key
                for r in replay.broker["records"][
                    start["broker"].sequence : end["broker"].sequence : 2
                ]
                if r["body"]["payload"]["operation"] == "PLACE"
            }
            filled_ids = {f.order_id for f in replay.paper.paper_fills[fill_start:]}
            filled_keys = {
                bo.request.idempotency_key
                for bo in replay.paper._orders.values()
                if bo.order.order_id in filled_ids
            }
            _require(placed | filled_keys <= order_checks, "intraday effect lacks order receipt")
        if action in {"decide", "decision_cycle"}:
            _require(universe_count == 1, "decision lacks final universe evidence")
            if trace is not None:
                _require(
                    len(trace.evaluations) == valuation_count,
                    "decision risk evaluation/valuation coverage differs",
                )
                traces.append(trace.finish())
            _require(
                valuation_count == sum(e["kind"] == "RATE_WINDOW" for e in events),
                "decision valuation/rate-window coverage differs",
            )
        else:
            _require(
                universe_count == 0
                and not any(e["kind"] in {"RATE_WINDOW", "SUBMISSION"} for e in events),
                "non-decision changed rate/universe memory",
            )
        if action == "execute_quote":
            _require(valuation_count == 2, "execution lacks both observed valuations")
        if action == "process":
            exposed = bool(ledger["positions"]) or any(
                r["history"][-1]["to"] in {"ACKNOWLEDGED", "PARTIALLY_FILLED"}
                for r in state["lifecycle"]["body"]["records"]
            )
            expected_count = int(
                exposed and replay.pipeline.quality.health(now)[0] is SessionHealth.OK
            )
            _require(valuation_count == expected_count, "capture valuation coverage differs")
        if action in {"assess", *safety_actions}:
            _require(valuation_count == 0, "unexpected risk valuation")
        feed_delta = end["feed"].sequence - start["feed"].sequence
        _require(
            feed_delta == (2 if action in {"process", "assess", "execute_quote"} else 0),
            "risk action does not cover exact feed operation",
        )
        if action == "process" and valuation_count:
            last_valuation = next(e for e in reversed(events) if e["kind"] == "VALUATION")
            _require(last_valuation["heads"] == effect["heads"], "capture valuation is not final")
        _require(
            digest(effect["memory"]) == digest(memory), "risk memory differs from derived events"
        )
    placed = {
        unpack_input(r["body"]["payload"]["input"])["request"].idempotency_key
        for r in replay.broker["records"][::2]
        if r["body"]["payload"]["operation"] == "PLACE"
    }
    _require(placed == covered, "rate memory does not cover exact broker placements")
    return memory, tuple(receipts), previous, tuple(traces), intraday_outcome


def inspect_risk_memory(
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
    dispatch_policy,
    broker_minimum_head,
    settlement_minimum_head,
    feed_minimum_head,
    risk_minimum_head,
    requests,
    feature_policy=None,
    account_policy=None,
):
    """Require four externally retained minima; return immutable evidence, never execution.

    Replays fresh broker/feed/accounting objects while one recovery guard excludes writers.
    Physical timestamps are trusted-clock observations, not independent time attestations.
    """
    try:
        from simulation.paper_dispatcher import dispatcher_policy as actual_policy

        _require(
            dispatch_policy
            == actual_policy(
                timedelta(microseconds=dispatch_policy["action_timeout_us"]),
                timedelta(microseconds=dispatch_policy["heartbeat_interval_us"]),
                supervision_policy=dispatch_policy.get("supervision"),
                operating_policy=dispatch_policy.get("operating"),
                intraday_policy=dispatch_policy.get("intraday"),
            ),
            "dispatch timing/source policy differs",
        )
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
        replay_components = {**components, "mapper": deepcopy(mapper)}
        header = {
            "policy": POLICY,
            "identity": asdict(identity),
            "configuration": bound.hashes,
            "broker_hash": bound.broker_hash,
            "dispatch_policy": dispatch_policy,
        }
        with locked_paper_recovery(
            root, identity, config, model, minimum_head=broker_minimum_head
        ) as broker:
            with verified_dispatch_windows(
                authority, identity, config, model, bound.hashes
            ) as windows:
                document, risk_head = read_risk_journal(root, header)
                risk_anchors = _anchors(document, digest(header))
                _require(
                    isinstance(risk_minimum_head, JournalHead)
                    and risk_minimum_head.sequence % 2 == 0
                    and risk_anchors.get(risk_minimum_head.sequence) == risk_minimum_head.digest,
                    "risk evidence is missing required external head",
                )
                view = recover_feed_from_locked_broker(
                    broker,
                    root,
                    identity,
                    config,
                    settlement_minimum_head=settlement_minimum_head,
                    feed_minimum_head=feed_minimum_head,
                    requests=requests,
                    expected_risk_rule_version_id=bound.risk_rule_version_id,
                    clock=lambda: config_clock(document),
                    mapper=mapper,
                    configuration=json.loads(bound.feed_configuration),
                    quality_policy=quality_policy,
                    max_silence=max_silence,
                )
                bdoc, _ = read_execution_journal(root, identity)
                sdoc, _ = _read(root, identity, bound.risk_rule_version_id)
                fdoc, _ = read_feed_journal(
                    root,
                    {
                        "policy": FEED_POLICY,
                        "identity": asdict(identity),
                        "configuration": json.loads(bound.feed_configuration),
                    },
                )
                tables = {
                    "broker": _anchors(bdoc, digest({k: bdoc[k] for k in ("schema", "identity")})),
                    "settlement": _anchors(sdoc, "0" * 64),
                    "feed": _anchors(fdoc, digest(fdoc["header"])),
                }
                if getattr(feature_policy, "execution", False):
                    from simulation.paper_orb_execution import verify_execution_history

                    verify_execution_history(feature_policy, config, model, bdoc, fdoc)
                memory, receipts, heads, traces, intraday_outcome = _reduce(
                    document,
                    tables,
                    _Replay(
                        config,
                        model,
                        replay_components,
                        bdoc,
                        sdoc,
                        fdoc,
                        requests,
                        identity,
                        bound,
                    ),
                    risk_config,
                    dispatch_policy,
                    windows,
                )
                expected_heads = {
                    "broker": broker.head,
                    "settlement": view.accounting.head,
                    "feed": view.head,
                }
                _require(heads == expected_heads, "uncovered accounting/feed suffix")
                _require(
                    bind_paper_configuration(config, model, **components) == bound,
                    "configuration changed during risk inspection",
                )
                orb_execution = None
                if getattr(feature_policy, "execution", False):
                    from simulation.paper_orb_execution import execution_state

                    orb_execution = canonical_bytes(
                        with_daily_loss(
                            execution_state(
                                feature_policy, broker._paper, bdoc, fdoc, config_clock(document)
                            ),
                            memory.get("daily_loss"),
                        )
                    )
                return RecoveredRiskMemory(
                    Decimal(memory["peak_equity"]),
                    memory["drawdown_halt_latched"],
                    tuple(_time(t) for t in memory["recent_order_timestamps"]),
                    canonical_bytes(memory["previous_universe"]),
                    canonical_bytes(dispatch_policy),
                    receipts,
                    broker.head,
                    view.accounting.head,
                    view.head,
                    risk_head,
                    digest(
                        {
                            "risk": asdict(risk_head),
                            "heads": {k: asdict(v) for k, v in heads.items()},
                            "memory": memory,
                        }
                    ),
                    traces,
                    feature_policy is not None and bool(traces),
                    intraday_outcome,
                    orb_execution,
                    None if "daily_loss" not in memory else canonical_bytes(memory["daily_loss"]),
                )
    except RiskMemoryError:
        raise
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ArithmeticError,
        RecursionError,
        StopIteration,
        RuntimeError,
    ) as exc:
        raise RiskMemoryError("risk reconstruction incomplete; execution remains blocked") from exc


def config_clock(document):
    """Historical reconstruction clock only; never used for current permission."""
    _require(bool(document["records"]), "no completed observed risk history")
    return _time(document["records"][-2]["body"]["payload"]["logical_time"])
