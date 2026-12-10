"""Opt-in feed evidence and joint read-only reconstruction (ADR-45)."""

from __future__ import annotations

import hashlib
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import timedelta
from decimal import Decimal

from data.live.feed_contract import FeedFrame, FeedSupervisor, TransportEvent
from data.live.feed_pipeline import FeedPipeline
from data.live.observation import LiveObservation, _utc
from data.live.quality import QualityEngine, QualityPolicy
from markets.lane import MarketLane
from risk_execution.broker.adapters.durable_paper import locked_paper_recovery
from risk_execution.broker.paper_journal import (
    JournalHead,
    PaperRecoveryError,
    read_execution_journal,
    unpack_input,
)
from simulation.multi_market.paper_feed import ExecutionQuoteRejected, quote_to_tick
from simulation.paper_feed_journal import (
    POLICY,
    FeedJournal,
    FeedRecoveryError,
    FeedStateError,
    decode_input,
    encode,
    read_feed_journal,
)
from simulation.paper_reservations import ReferenceMark
from simulation.paper_settlement import (
    PaperSettlementCoordinator,
    SettlementError,
    _read,
    digest,
    recover_settlement_from_locked_broker,
)


@dataclass(frozen=True)
class FeedExecution:
    feed_eligible: bool
    problems: tuple[str, ...]
    fills: tuple


def _configuration(mapper, fingerprint, quality_policy, max_silence, quote_policy):
    if (
        not isinstance(fingerprint, str)
        or len(fingerprint) != 64
        or any(c not in "0123456789abcdef" for c in fingerprint)
        or not isinstance(getattr(mapper, "provider_id", None), str)
        or not mapper.provider_id
        or not isinstance(quality_policy, QualityPolicy)
        or quality_policy.lane is not MarketLane.IN_EQUITIES
        or quality_policy.currency != "INR"
        or not isinstance(max_silence, timedelta)
        or max_silence <= timedelta(0)
        or quote_policy is None
    ):
        raise FeedStateError("explicit India-paper feed configuration is required")
    for name in ("max_event_to_available_lag", "max_staleness", "max_feed_gap"):
        value = getattr(quality_policy, name)
        if not isinstance(value, timedelta) or value <= timedelta(0):
            raise FeedStateError("positive explicit quality time bounds are required")
    return encode(
        {
            "mapper_type": f"{type(mapper).__module__}.{type(mapper).__qualname__}",
            "provider_id": mapper.provider_id,
            "mapper_fingerprint": fingerprint,
            "quality_policy": quality_policy,
            "max_silence": max_silence,
            "execution_quote_policy": quote_policy.payload(),
        }
    )


def _new_pipeline(mapper, quality_policy, max_silence):
    return FeedPipeline(mapper, FeedSupervisor(max_silence), quality=QualityEngine(quality_policy))


def _state(pipeline, last_now):
    return encode(
        {
            "quality": vars(pipeline.quality),
            "quotes": pipeline._quotes,
            "mapping_results": pipeline.results,
            "transport": vars(pipeline.supervisor),
            "last_now": last_now,
        }
    )


def _advance(last_now, now):
    _utc("processing time", now)
    if last_now is not None and now < last_now:
        raise FeedStateError("feed processing time regressed")
    return now


def _apply(pipeline, operation, value, now):
    if operation == "PROCESS" and isinstance(value, (FeedFrame, TransportEvent)):
        timestamp = value.receive_time if isinstance(value, FeedFrame) else value.at
        if timestamp > now:
            raise FeedStateError("future feed input")
        result = pipeline.process(value)
        if isinstance(value, FeedFrame):
            for q in result.quotes:
                if (
                    q.provider_id != pipeline.mapper.provider_id
                    or q.source_ref != f"{value.run_id}:{value.seq}"
                    or q.frame_sha256 != hashlib.sha256(value.payload).hexdigest()
                ):
                    raise FeedStateError("mapped quote is not bound to its captured frame")
        return result
    if operation == "ASSESS" and isinstance(value, LiveObservation):
        if value.ingestion_time > now or value.available_time > now:
            raise FeedStateError("future observation")
        return pipeline.quality.assess(value)
    raise FeedStateError("unknown feed operation/input schema")


def _eligible(pipeline, instrument_id, now, quote_policy):
    if not isinstance(instrument_id, str) or not instrument_id:
        raise FeedStateError("instrument ID is required")
    if not pipeline.usable(now):
        return None, ("FEED_NOT_READY",)
    quote = pipeline._quotes.get(instrument_id)
    if quote is None:
        return None, ("NO_CURRENT_QUOTE",)
    try:
        return quote_to_tick(quote, policy=quote_policy, now=now), ()
    except ExecutionQuoteRejected as exc:
        return None, exc.problems
    except ValueError:
        return None, ("EXECUTION_LANE_REJECTED",)


def _snapshot(pipeline, last_now, replay, now):
    _advance(last_now, now)
    return {
        "feed_state": _state(pipeline, last_now),
        "quality_health": encode(pipeline.quality.health(now)),
        "transport_state": pipeline.supervisor.state(now).value,
        "quote_ready": pipeline.usable(now),
        "quote_replay_evidence": encode(replay),
    }


def _reference_marks(pipeline, last_now, quote_policy, instrument_ids, now):
    """Current valuation inputs from replay-backed, currently eligible cached quotes."""
    _advance(last_now, now)
    if not pipeline.usable(now):
        raise FeedStateError("feed is not ready for reconciliation marks")
    marks = {}
    for instrument in sorted(instrument_ids):
        tick, problems = _eligible(pipeline, instrument, now, quote_policy)
        if tick is None:
            raise FeedStateError("no eligible current reconciliation quote")
        quote = pipeline._quotes[instrument]
        if not timedelta(0) <= now - quote.available_time <= pipeline.quality.policy.max_staleness:
            raise FeedStateError("stale reconciliation quote")
        marks[instrument] = ReferenceMark(
            Decimal(str(quote.ltp)),
            quote.available_time,
            f"{quote.frame_sha256}:{quote.source_ref}",
        )
    return marks


class PaperFeedCoordinator:
    """One fresh feed composition. Existing evidence is inspectable, never resumable."""

    def __init__(self, settlement, mapper, *, mapper_fingerprint, quality_policy, max_silence):
        if not isinstance(settlement, PaperSettlementCoordinator):
            raise FeedStateError("a fresh settlement coordinator is required")
        self._settlement, self._broker = settlement, settlement._broker
        if self._broker.journal_head.sequence or settlement.head.sequence != 1:
            raise FeedStateError("feed evidence must start before broker use")
        self._configuration = _configuration(
            mapper,
            mapper_fingerprint,
            quality_policy,
            max_silence,
            self._broker.paper_config.quote_policy,
        )
        self._pipeline = _new_pipeline(mapper, quality_policy, max_silence)
        self._last_now = None
        self._state_hash = digest(_state(self._pipeline, self._last_now))
        self._expected_broker = self._broker.journal_head
        self._journal = FeedJournal(
            self._broker.ledger_root,
            self._broker.ledger_identity,
            self._configuration,
            self._broker.admit_composition_mutation,
        )

    def _check(self):
        self._journal.check()
        try:
            self._settlement._require_current()
            if digest(_state(self._pipeline, self._last_now)) != self._state_hash:
                raise FeedStateError("feed state changed outside composition")
            document, head = read_execution_journal(
                self._broker.ledger_root, self._broker.ledger_identity
            )
            if head.sequence < self._expected_broker.sequence or any(
                r["body"]["payload"]["operation"] == "TICK"
                for r in document["records"][self._expected_broker.sequence :: 2]
            ):
                raise FeedStateError("broker tick has no feed admission evidence")
        except BaseException:
            self._journal.failed = True
            raise

    @property
    def head(self):
        self._check()
        return self._journal.head

    def _run(self, operation, value, now):
        self._check()
        try:
            _advance(self._last_now, now)
            intent = {
                "operation": operation,
                "input": encode(value),
                "now": encode(now),
                "before_state": self._state_hash,
                "broker_head": asdict(self._broker.journal_head),
                "settlement_head": asdict(self._settlement.head),
            }
            receipt = self._journal.append("INTENT", intent)
            self._last_now = now
            if operation == "EXECUTE":
                instrument = value["instrument_id"] if isinstance(value, dict) else value
                limits = value["fill_limits"] if isinstance(value, dict) else None
                tick, problems = _eligible(
                    self._pipeline, instrument, now, self._broker.paper_config.quote_policy
                )
                fills = (
                    self._settlement.on_tick(tick, now=now, fill_limits=limits)
                    if tick is not None
                    else ()
                )
                result = FeedExecution(tick is not None, problems, fills)
            else:
                result = _apply(self._pipeline, operation, value, now)
            after = digest(_state(self._pipeline, self._last_now))
            self._journal.append(
                "EFFECT",
                {
                    "intent_digest": receipt.digest,
                    "result": encode(result),
                    "after_state": after,
                    "broker_head": asdict(self._broker.journal_head),
                    "settlement_head": asdict(self._settlement.head),
                },
            )
            self._state_hash, self._expected_broker = after, self._broker.journal_head
            return deepcopy(result)
        except BaseException:
            self._journal.failed = True
            raise

    def process(self, item, *, now):
        return self._run("PROCESS", item, now)

    def assess(self, observation, *, now):
        return self._run("ASSESS", observation, now)

    def execute_quote(self, instrument_id, *, now, fill_limits=None):
        value = (
            instrument_id
            if fill_limits is None
            else {"instrument_id": instrument_id, "fill_limits": fill_limits}
        )
        return self._run("EXECUTE", value, now)

    def reference_marks(self, instrument_ids, *, now):
        self._check()
        return _reference_marks(
            self._pipeline,
            self._last_now,
            self._broker.paper_config.quote_policy,
            instrument_ids,
            now,
        )

    def quality_health(self, *, now):
        self._check()
        _advance(self._last_now, now)
        return deepcopy(self._pipeline.quality.health(now))

    def snapshot(self, *, now):
        self._check()
        return _snapshot(self._pipeline, self._last_now, self._broker.quote_replay_evidence(), now)


class RecoveredFeedView:
    execution_reopen_allowed = False

    def __init__(self, accounting, pipeline, last_now, head, broker, quote_policy):
        self.accounting, self.head = accounting, head
        self._pipeline, self._last_now = pipeline, last_now
        self._replay = broker.quote_replay_evidence()
        self._quote_policy = quote_policy

    def snapshot(self, *, now):
        return _snapshot(self._pipeline, self._last_now, self._replay, now)

    def quality_health(self, *, now):
        _advance(self._last_now, now)
        return deepcopy(self._pipeline.quality.health(now))

    def reference_marks(self, instrument_ids, *, now):
        return _reference_marks(
            self._pipeline, self._last_now, self._quote_policy, instrument_ids, now
        )

    def quote_replay_status(self, quote, *, now):
        _advance(self._last_now, now)
        try:
            tick = quote_to_tick(quote, policy=self._quote_policy, now=now)
        except ValueError:
            return "INELIGIBLE"
        identity = tick.liquidity_identity()
        for kind, value in (("ref", tick.source_ref), ("frame", tick.frame_sha256)):
            previous = self._replay["aliases"].get(
                (kind, tick.provider_id, tick.instrument_id, value)
            )
            if value and previous is not None and previous != identity:
                return "CONFLICT"
        return "DUPLICATE" if identity in self._replay["seen"] else "UNSEEN"


def _anchor(document, head):
    if not isinstance(head, JournalHead):
        raise FeedRecoveryError("external feed receipt is required")
    if head.sequence == 0:
        return digest(document["header"]) == head.digest
    return (
        head.sequence <= len(document["records"])
        and document["records"][head.sequence - 1]["digest"] == head.digest
    )


def _check_heads(intent, effect, broker, accounting, settlement_document, previous):
    before, after = JournalHead(**intent["broker_head"]), JournalHead(**effect["broker_head"])
    sb, sa = JournalHead(**intent["settlement_head"]), JournalHead(**effect["settlement_head"])
    if (
        not broker.contains_journal_head(before)
        or not broker.contains_journal_head(after)
        or not accounting.contains_settlement_head(sb)
        or not accounting.contains_settlement_head(sa)
        or before.sequence % 2
        or after.sequence % 2
        or not previous[0] <= before.sequence <= after.sequence
        or not previous[1] <= sb.sequence <= sa.sequence
    ):
        raise FeedRecoveryError("feed receipt names foreign/regressed accounting history")
    for s, b in ((sb, before), (sa, after)):
        if s.sequence == 0 or settlement_document["records"][s.sequence - 1]["body"][
            "broker_head"
        ] != asdict(b):
            raise FeedRecoveryError("feed settlement/broker anchors do not agree")
    return before, after, sb, sa


def _replay_feed(
    document, pipeline, broker_document, broker, accounting, settlement_document, quote_policy
):
    records, covered, last_now, previous = document["records"], set(), None, (0, 0)
    if len(records) % 2:
        raise FeedRecoveryError("unresolved feed intent; outcome is uncertain")
    for index in range(0, len(records), 2):
        intent, effect = records[index]["body"]["payload"], records[index + 1]["body"]["payload"]
        if (
            set(intent)
            != {"operation", "input", "now", "before_state", "broker_head", "settlement_head"}
            or set(effect)
            != {"intent_digest", "result", "after_state", "broker_head", "settlement_head"}
            or effect["intent_digest"] != records[index]["digest"]
            or intent["before_state"] != digest(_state(pipeline, last_now))
        ):
            raise FeedRecoveryError("feed replay pre-state/schema mismatch")
        before, after, sb, sa = _check_heads(
            intent, effect, broker, accounting, settlement_document, previous
        )
        value, now = decode_input(intent["input"]), decode_input(intent["now"])
        if digest(encode(value)) != digest(intent["input"]) or digest(encode(now)) != digest(
            intent["now"]
        ):
            raise FeedRecoveryError("noncanonical feed input")
        last_now = _advance(last_now, now)
        if intent["operation"] == "EXECUTE":
            instrument = value["instrument_id"] if isinstance(value, dict) else value
            limits = value["fill_limits"] if isinstance(value, dict) else None
            tick, problems = _eligible(pipeline, instrument, now, quote_policy)
            fills = encode(())
            if tick is not None:
                if after.sequence != before.sequence + 2:
                    raise FeedRecoveryError("feed execution has no exact broker action")
                bi = broker_document["records"][before.sequence]["body"]["payload"]
                be = broker_document["records"][before.sequence + 1]["body"]["payload"]
                payload = unpack_input(bi["input"])
                expected_input = {"now": now, "tick": tick}
                if limits is not None:
                    expected_input["fill_limits"] = limits
                if bi["operation"] == "TICK" and payload == expected_input:
                    covered.add(before.sequence)
                    fills = be["result"]
                elif bi["operation"] != "HALT" or payload.get("now") != now:
                    raise FeedRecoveryError("broker tick differs from admitted feed evidence")
            elif before != after or sb != sa:
                raise FeedRecoveryError("ineligible feed changed accounting")
            expected = {
                "dataclass": "FeedExecution",
                "fields": {
                    "feed_eligible": tick is not None,
                    "problems": encode(problems),
                    "fills": fills,
                },
            }
        else:
            if before != after or sb != sa:
                raise FeedRecoveryError("feed observation changed accounting")
            expected = encode(_apply(pipeline, intent["operation"], value, now))
        if (
            digest(expected) != digest(effect["result"])
            or digest(_state(pipeline, last_now)) != effect["after_state"]
        ):
            raise FeedRecoveryError("feed replay result/state mismatch")
        previous = after.sequence, sa.sequence
    ticks = {
        i
        for i in range(0, len(broker_document["records"]), 2)
        if broker_document["records"][i]["body"]["payload"]["operation"] == "TICK"
    }
    if ticks != covered:
        raise FeedRecoveryError("broker tick is missing feed admission evidence")
    return last_now


def inspect_feed_recovery(
    root,
    identity,
    config,
    model,
    *,
    broker_minimum_head,
    settlement_minimum_head,
    feed_minimum_head,
    requests,
    expected_risk_rule_version_id,
    clock,
    mapper,
    mapper_fingerprint,
    quality_policy,
    max_silence,
):
    """One exclusive guard across broker, accounting and feed histories; no reopening."""
    try:
        configuration = _configuration(
            mapper, mapper_fingerprint, quality_policy, max_silence, config.quote_policy
        )
        with locked_paper_recovery(
            root, identity, config, model, minimum_head=broker_minimum_head
        ) as broker:
            return recover_feed_from_locked_broker(
                broker,
                root,
                identity,
                config,
                settlement_minimum_head=settlement_minimum_head,
                feed_minimum_head=feed_minimum_head,
                requests=requests,
                expected_risk_rule_version_id=expected_risk_rule_version_id,
                clock=clock,
                mapper=mapper,
                configuration=configuration,
                quality_policy=quality_policy,
                max_silence=max_silence,
            )
    except FeedRecoveryError:
        raise
    except (
        FeedStateError,
        PaperRecoveryError,
        SettlementError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ArithmeticError,
        RecursionError,
    ) as exc:
        raise FeedRecoveryError("joint feed recovery failed; execution remains blocked") from exc


def recover_feed_from_locked_broker(
    broker,
    root,
    identity,
    config,
    *,
    settlement_minimum_head,
    feed_minimum_head,
    requests,
    expected_risk_rule_version_id,
    clock,
    mapper,
    configuration,
    quality_policy,
    max_silence,
):
    """Internal read-only composition; caller must retain the ledger recovery guard."""
    accounting = recover_settlement_from_locked_broker(
        broker,
        root,
        identity,
        config,
        settlement_minimum_head=settlement_minimum_head,
        requests=requests,
        expected_risk_rule_version_id=expected_risk_rule_version_id,
        clock=clock,
    )
    header = {
        "policy": POLICY,
        "identity": asdict(identity),
        "configuration": configuration,
    }
    document, head = read_feed_journal(root, header)
    if not _anchor(document, feed_minimum_head):
        raise FeedRecoveryError("feed history is missing a required head")
    broker_document, _ = read_execution_journal(root, identity)
    settlement_document, _ = _read(root, identity, expected_risk_rule_version_id)
    pipeline = _new_pipeline(mapper, quality_policy, max_silence)
    last_now = _replay_feed(
        document,
        pipeline,
        broker_document,
        broker,
        accounting,
        settlement_document,
        config.quote_policy,
    )
    return RecoveredFeedView(accounting, pipeline, last_now, head, broker, config.quote_policy)
