"""Synthetic feed-state recovery; historical readiness never grants execution."""

import hashlib
import json
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from data.live.feed_contract import FeedFrame, MapResult, TransportEvent, TransportEventKind
from data.live.quality import QualityVerdict
from data.live.quote import DepthLevel, QuoteObservation
from markets.lane import DataProvenance, MarketLane, SessionPhase
from simulation.paper_feed_recovery import PaperFeedCoordinator, inspect_feed_recovery
from simulation.paper_reservations import ReferenceMark
from simulation.paper_settlement import PaperSettlementCoordinator
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_settlement_recovery import rig as rig
from tests.slice13.helpers import obs, policy
from tests.slice13c.test_internal_paper_broker import at
from tests.unit._lifecycle_helpers import RRV, decision, request_for

MAPPER_HASH = "b" * 64


class SyntheticMapper:
    provider_id = "SYNTH_A"

    def map_frame(self, frame):
        values = json.loads(frame.payload)
        return MapResult(
            quotes=[
                QuoteObservation(
                    lane=MarketLane.IN_EQUITIES,
                    provider_id=self.provider_id,
                    instrument_id="RELIANCE",
                    provider_instrument_key="SYNTH:RELIANCE",
                    venue="NSE",
                    event_time=at(values.get("event", 1)),
                    available_time=frame.receive_time,
                    ingestion_time=frame.receive_time,
                    ltp=values.get("price", 100),
                    currency="INR",
                    provenance=DataProvenance.SYNTHETIC,
                    session=SessionPhase.REGULAR,
                    depth=(DepthLevel(4, 100, 4, 100),),
                    book_time=at(values.get("book", 1)),
                    book_time_basis="SYNTHETIC_DECLARED",
                    source_ref=f"{frame.run_id}:{frame.seq}",
                    frame_sha256=hashlib.sha256(frame.payload).hexdigest(),
                )
            ]
        )


def quality_policy():
    return replace(
        policy(MarketLane.IN_EQUITIES, ("RELIANCE",), ("RELIANCE",)),
        max_staleness=timedelta(seconds=5),
    )


def frame(second=1, *, seq=1, **values):
    return FeedFrame(at(second), json.dumps(values).encode(), "synthetic", seq)


def setup_feed(rig):
    broker, _ = rig.broker()
    settlement = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    feed = PaperFeedCoordinator(
        settlement,
        SyntheticMapper(),
        mapper_fingerprint=MAPPER_HASH,
        quality_policy=quality_policy(),
        max_silence=timedelta(seconds=10),
    )
    approval = decision(10)
    request = request_for(approval, 10, key="feed-recovery", inst="RELIANCE")
    settlement.submit(request, approval)
    return broker, settlement, feed, request


def recover(rig, request, heads, **overrides):
    arguments = dict(
        broker_minimum_head=heads[0],
        settlement_minimum_head=heads[1],
        feed_minimum_head=heads[2],
        requests={request.idempotency_key: request},
        expected_risk_rule_version_id=RRV,
        clock=lambda: rig.now,
        mapper=SyntheticMapper(),
        mapper_fingerprint=MAPPER_HASH,
        quality_policy=quality_policy(),
        max_silence=timedelta(seconds=10),
    )
    arguments.update(overrides)
    return inspect_feed_recovery(
        rig.ledger,
        rig.leases[-1].identity,
        rig.config,
        rig.model(),
        **arguments,
    )


def test_fresh_quality_transport_and_consumption_reconstruction(rig):
    broker, settlement, feed, request = setup_feed(rig)
    observation = obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0))
    assert feed.assess(observation, now=at(0)).verdict is QualityVerdict.ACCEPTED
    assert feed.assess(observation, now=at(0)).verdict is QualityVerdict.DUPLICATE
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    assert len(feed.execute_quote("RELIANCE", now=rig.now).fills) == 1
    expected = feed.snapshot(now=rig.now)
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    view = recover(rig, request, heads)
    assert view.snapshot(now=rig.now) == expected
    assert not view.execution_reopen_allowed
    assert view.accounting.pending_reservations(
        {"RELIANCE": ReferenceMark(Decimal(100), rig.now, "synthetic-mark")},
        evaluated_at=rig.now,
        max_price_age=timedelta(seconds=5),
    ).pending_buy_notional == Decimal(600)


def test_redelivery_never_replenishes_book_before_or_after_recovery(rig):
    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    feed.execute_quote("RELIANCE", now=rig.now)
    rig.now = at(2)
    feed.process(frame(2, seq=2), now=rig.now)
    assert feed.execute_quote("RELIANCE", now=rig.now).fills == ()
    heads = broker.journal_head, settlement.head, feed.head
    quote = SyntheticMapper().map_frame(frame(2, seq=2)).quotes[0]
    rig.leases[-1].close()
    view = recover(rig, request, heads)
    assert view.quote_replay_status(quote, now=rig.now) == "DUPLICATE"
    assert len(view.accounting.get_fills()) == 1
    assert not hasattr(view, "execute_quote")


@pytest.mark.parametrize("kind", [TransportEventKind.DISCONNECTED, TransportEventKind.AUTH_FAILED])
def test_disconnect_and_sticky_failure_survive_reconstruction(rig, kind):
    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    feed.process(TransportEvent(kind, at(1), "synthetic"), now=at(1))
    rig.now = at(2)
    feed.process(TransportEvent(TransportEventKind.CONNECTED, at(2), "synthetic"), now=rig.now)
    assert not feed.snapshot(now=rig.now)["quote_ready"]
    assert not feed.execute_quote("RELIANCE", now=rig.now).feed_eligible
    feed.process(frame(2, seq=2), now=rig.now)
    expected = feed.snapshot(now=rig.now)
    assert expected["quote_ready"] is (kind is TransportEventKind.DISCONNECTED)
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    view = recover(rig, request, heads)
    assert view.snapshot(now=rig.now) == expected
    assert not view.execution_reopen_allowed
    assert len(view.accounting.get_fills()) == 0


@pytest.mark.parametrize("kind", ["correction", "late", "invalid", "nonfinite", "out-of-order"])
def test_quality_history_is_replayed_into_a_fresh_engine(rig, kind):
    broker, settlement, feed, request = setup_feed(rig)
    original = obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0))
    feed.assess(original, now=at(0))
    if kind == "correction":
        observation, verdict = replace(original, revision=1), QualityVerdict.CORRECTION_ACCEPTED
    elif kind == "late":
        observation = obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(1), lag=61)
        verdict = QualityVerdict.LATE
    elif kind == "out-of-order":
        observation = obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(-1), lag=2)
        verdict = QualityVerdict.OUT_OF_ORDER
    else:
        observation = replace(
            original, revision=1, close=float("nan") if kind == "nonfinite" else -1
        )
        verdict = QualityVerdict.INVALID_PRICE
    rig.now = max(at(2), observation.ingestion_time)
    assert feed.assess(observation, now=rig.now).verdict is verdict
    expected = feed.snapshot(now=rig.now)
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    assert recover(rig, request, heads).snapshot(now=rig.now) == expected


def test_receipt_age_and_book_age_remain_distinct_after_recovery(rig):
    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(40)
    feed.process(frame(40, event=1, book=1), now=rig.now)
    assert feed.snapshot(now=rig.now)["quote_ready"]
    result = feed.execute_quote("RELIANCE", now=rig.now)
    assert not result.feed_eligible
    assert result.problems
    assert len(broker.execution_fills()) == 0
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    view = recover(rig, request, heads)
    assert view.snapshot(now=rig.now)["quote_ready"]
    assert not view.snapshot(now=at(46))["quote_ready"]
    assert (
        view.quote_replay_status(
            SyntheticMapper().map_frame(frame(40, book=1)).quotes[0], now=rig.now
        )
        == "INELIGIBLE"
    )


def test_stop_after_partial_fill_preserves_feed_evidence_and_settlement(rig):
    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    feed.execute_quote("RELIANCE", now=rig.now)
    rig.append("STOP", {"reason": "synthetic stop"})
    rig.now = at(2)
    feed.process(frame(2, seq=2, event=2, book=2), now=rig.now)
    assert feed.execute_quote("RELIANCE", now=rig.now).fills == ()
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    view = recover(rig, request, heads)
    assert len(view.accounting.get_fills()) == 1
    pending = view.accounting.pending_reservations(
        {"RELIANCE": ReferenceMark(Decimal(100), rig.now, "synthetic-mark")},
        evaluated_at=rig.now,
        max_price_age=timedelta(seconds=5),
    )
    assert pending.pending_buy_notional == 0
    assert not view.execution_reopen_allowed


@pytest.mark.parametrize("damage", ["fingerprint", "quality", "silence"])
def test_wrong_actual_replay_configuration_is_refused(rig, damage):
    from simulation.paper_feed_journal import FeedRecoveryError

    broker, settlement, feed, request = setup_feed(rig)
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    overrides = {
        "fingerprint": {"mapper_fingerprint": "c" * 64},
        "quality": {
            "quality_policy": replace(quality_policy(), max_staleness=timedelta(seconds=6))
        },
        "silence": {"max_silence": timedelta(seconds=11)},
    }[damage]
    with pytest.raises(FeedRecoveryError):
        recover(rig, request, heads, **overrides)


def test_changed_mapper_outputs_fail_semantic_replay_even_with_same_claimed_hash(rig, monkeypatch):
    from simulation.paper_feed_journal import FeedRecoveryError

    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    original = SyntheticMapper.map_frame

    def changed(self, item):
        result = original(self, item)
        result.quotes[0] = replace(result.quotes[0], ltp=101)
        return result

    monkeypatch.setattr(SyntheticMapper, "map_frame", changed)
    with pytest.raises(FeedRecoveryError, match="state mismatch"):
        recover(rig, request, heads)


@pytest.mark.parametrize(
    "damage",
    [
        "missing",
        "truncated",
        "symlink",
        "fifo",
        "duplicate-json",
        "oversized",
        "result",
        "result-type",
    ],
)
def test_bad_feed_storage_never_yields_joint_recovery(rig, damage, tmp_path):
    import os

    from simulation import paper_feed_journal as journal

    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    path = rig.ledger / journal.FILENAME
    raw = path.read_bytes()
    if damage in ("missing", "symlink", "fifo"):
        path.unlink()
    if damage == "symlink":
        target = tmp_path / "foreign.json"
        target.write_bytes(raw)
        path.symlink_to(target)
    elif damage == "fifo":
        os.mkfifo(path)
    elif damage == "truncated":
        path.write_bytes(raw[:50])
    elif damage == "duplicate-json":
        path.write_text('{"header":{},"header":{},"records":[]}')
    elif damage == "oversized":
        with path.open("wb") as stream:
            stream.truncate(journal.MAX_BYTES + 1)
    elif damage in ("result", "result-type"):
        document = json.loads(raw)
        if damage == "result":
            document["records"][-1]["body"]["payload"]["result"] = None
        else:
            document["records"][-1]["body"]["payload"]["result"]["fields"][
                "unknown_field_count"
            ] = False
        document["records"][-1]["digest"] = journal.digest(document["records"][-1]["body"])
        path.write_text(json.dumps(document))
        # Use an older external anchor to exercise semantic comparison, not just the hash receipt.
        heads = heads[0], heads[1], journal.JournalHead(0, journal.digest(document["header"]))
    with pytest.raises(journal.FeedRecoveryError):
        recover(rig, request, heads)


def test_unbound_broker_tick_is_not_adopted_as_feed_evidence(rig):
    from simulation.paper_feed_journal import FeedRecoveryError
    from tests.slice13c.test_internal_paper_broker import lv, tick

    broker, settlement, feed, request = setup_feed(rig)
    anchor = feed.head
    rig.now = at(1)
    settlement.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    heads = broker.journal_head, settlement.head, anchor
    rig.leases[-1].close()
    with pytest.raises(FeedRecoveryError, match="missing feed"):
        recover(rig, request, heads)


@pytest.mark.parametrize("phase", ["intent", "effect"])
@pytest.mark.parametrize("replace_first", [False, True])
def test_append_failure_poisoning_and_uncertain_recovery(rig, monkeypatch, phase, replace_first):
    from simulation import paper_feed_journal as journal

    broker, settlement, feed, request = setup_feed(rig)
    original = journal.sync_write

    def fail(path, document):
        kind = document["records"][-1]["body"]["kind"]
        if kind == phase.upper():
            if replace_first:
                original(path, document)
            raise OSError("synthetic disk failure")
        original(path, document)

    anchor = feed.head
    monkeypatch.setattr(journal, "sync_write", fail)
    rig.now = at(1)
    with pytest.raises(journal.FeedStateError):
        feed.process(frame(), now=rig.now)
    with pytest.raises(journal.FeedStateError, match="poisoned"):
        feed.execute_quote("RELIANCE", now=rig.now)
    heads = broker.journal_head, settlement.head, anchor
    rig.leases[-1].close()
    complete = (phase == "intent" and not replace_first) or (phase == "effect" and replace_first)
    if complete:
        assert not recover(rig, request, heads).execution_reopen_allowed
    else:
        with pytest.raises(journal.FeedRecoveryError, match="unresolved feed intent"):
            recover(rig, request, heads)


def test_capacity_refuses_before_mapping_or_tick(rig, monkeypatch):
    from simulation import paper_feed_journal as journal

    broker, settlement, feed, request = setup_feed(rig)
    monkeypatch.setattr(journal, "MAX_RECORDS", 0)
    rig.now = at(1)
    with pytest.raises(journal.FeedStateError):
        feed.process(frame(), now=rig.now)
    assert broker.execution_fills() == ()
    assert not feed._pipeline.results


def test_read_queries_preserve_source_evidence_and_restart_barrier(rig):
    from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired

    broker, settlement, feed, request = setup_feed(rig)
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    files = {p.name: p.read_bytes() for p in rig.ledger.iterdir() if p.is_file()}
    first = recover(rig, request, heads)
    second = recover(rig, request, heads)
    assert first.snapshot(now=rig.now) == second.snapshot(now=rig.now)
    assert files == {p.name: p.read_bytes() for p in rig.ledger.iterdir() if p.is_file()}
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, rig.leases[-1].identity)


def test_observed_rollback_poisoning_and_external_anchor_refusal(rig):
    from simulation import paper_feed_journal as journal

    broker, settlement, feed, request = setup_feed(rig)
    path = rig.ledger / journal.FILENAME
    original = path.read_bytes()
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    heads = broker.journal_head, settlement.head, feed.head
    path.write_bytes(original)
    with pytest.raises(journal.FeedStateError, match="rolled back"):
        _ = feed.head
    rig.leases[-1].close()
    with pytest.raises(journal.FeedRecoveryError, match="required head"):
        recover(rig, request, heads)


def test_directory_fsync_failure_never_allows_an_acknowledged_tick(rig, monkeypatch):
    from simulation import paper_feed_journal as journal

    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    anchor = feed.head

    def fail(_):
        raise OSError("synthetic directory fsync failure")

    monkeypatch.setattr(journal, "sync_directory", fail)
    with pytest.raises(journal.FeedStateError):
        feed.execute_quote("RELIANCE", now=rig.now)
    assert broker.execution_fills() == ()
    heads = broker.journal_head, settlement.head, anchor
    rig.leases[-1].close()
    with pytest.raises(journal.FeedRecoveryError, match="unresolved feed intent"):
        recover(rig, request, heads)


@pytest.mark.parametrize("kind", ["regression", "future"])
def test_bad_processing_clock_poisoning_never_releases_risk(rig, kind):
    from simulation.paper_feed_journal import FeedStateError

    broker, _, feed, _ = setup_feed(rig)
    feed.process(frame(), now=at(1))
    with pytest.raises(FeedStateError):
        feed.process(frame(2, seq=2), now=at(0) if kind == "regression" else at(1))
    assert broker.execution_fills() == ()
    with pytest.raises(FeedStateError, match="poisoned"):
        feed.execute_quote("RELIANCE", now=at(2))


def test_feed_initialization_marks_even_an_unused_broker_as_recovery_required(rig):
    from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired

    broker, _ = rig.broker()
    settlement = PaperSettlementCoordinator(broker, RRV, clock=lambda: rig.now)
    PaperFeedCoordinator(
        settlement,
        SyntheticMapper(),
        mapper_fingerprint=MAPPER_HASH,
        quality_policy=quality_policy(),
        max_silence=timedelta(seconds=10),
    )
    assert broker.journal_head.sequence == 0
    rig.leases[-1].close()
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, rig.leases[-1].identity)


def test_directory_fsync_failure_blocks_mapping_and_acknowledgement(rig, monkeypatch):
    from simulation import paper_feed_journal as journal

    broker, settlement, feed, request = setup_feed(rig)
    anchor = feed.head
    monkeypatch.setattr(
        journal, "sync_directory", lambda root: (_ for _ in ()).throw(OSError("test fsync"))
    )
    rig.now = at(1)
    with pytest.raises(journal.FeedStateError):
        feed.process(frame(), now=rig.now)
    assert not feed._pipeline.results
    assert broker.execution_fills() == ()
    heads = broker.journal_head, settlement.head, anchor
    rig.leases[-1].close()
    with pytest.raises(journal.FeedRecoveryError, match="unresolved feed intent"):
        recover(rig, request, heads)


def test_conflicting_packet_alias_is_preserved_after_recovery(rig):
    broker, settlement, feed, request = setup_feed(rig)
    rig.now = at(1)
    feed.process(frame(), now=rig.now)
    feed.execute_quote("RELIANCE", now=rig.now)
    rig.now = at(2)
    conflict = frame(2, price=101)
    feed.process(conflict, now=rig.now)
    assert feed.execute_quote("RELIANCE", now=rig.now).fills == ()
    heads = broker.journal_head, settlement.head, feed.head
    rig.leases[-1].close()
    view = recover(rig, request, heads)
    assert (
        view.quote_replay_status(SyntheticMapper().map_frame(conflict).quotes[0], now=rig.now)
        == "CONFLICT"
    )
    assert len(view.accounting.get_fills()) == 1


def test_mapper_must_bind_quotes_to_the_exact_raw_frame(rig, monkeypatch):
    from simulation.paper_feed_journal import FeedStateError

    broker, settlement, feed, request = setup_feed(rig)
    original = SyntheticMapper.map_frame

    def foreign(self, item):
        result = original(self, item)
        result.quotes[0] = replace(result.quotes[0], frame_sha256="d" * 64)
        return result

    monkeypatch.setattr(SyntheticMapper, "map_frame", foreign)
    rig.now = at(1)
    with pytest.raises(FeedStateError, match="captured frame"):
        feed.process(frame(), now=rig.now)
    with pytest.raises(FeedStateError, match="poisoned"):
        feed.execute_quote("RELIANCE", now=rig.now)
    assert broker.execution_fills() == ()


CHILD = r"""
import json, sys
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from governance.config.paper_authority import (
    ControlHead,
    OperatorControlStore,
    PaperSessionAuthority,
)
from governance.config.paper_session import (
    PaperSessionIdentity,
    PaperSessionLease,
    SessionRecoveryRequired,
)
from domain.models.enums import RiskVerdict
from domain.models.risk_decision import RiskDecision, RiskCheckResult
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig
from risk_execution.broker.paper_journal import JournalHead, read_execution_journal, unpack_input
from shared.costs.neutral import IndiaNeutralCostModel
from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2
from simulation import paper_feed_journal as journal
from simulation import paper_settlement as settlement_module
from simulation.paper_feed_recovery import PaperFeedCoordinator, inspect_feed_recovery
from simulation.paper_reservations import ReferenceMark
from tests.remediation.test_paper_feed_recovery import (
    SyntheticMapper,
    MAPPER_HASH,
    quality_policy,
    frame,
)
from tests.slice13.helpers import obs
from markets.lane import MarketLane
from tests.slice13c.test_internal_paper_broker import A0, TEST_QUOTE_POLICY, at
from datetime import timedelta

spec = json.loads(Path(sys.argv[1]).read_text())
mode, root = sys.argv[2], Path(spec["root"])
identity = PaperSessionIdentity(**spec["identity"])
request = unpack_input(spec["request"])
config = InternalPaperConfig(
    "synthetic-governed", Decimal(1000000), A0, quote_policy=TEST_QUOTE_POLICY
)
model, rrv = IndiaNeutralCostModel(V2.version_id), spec["risk_version"]
if mode == "inspect":
    common = dict(
        broker_minimum_head=JournalHead(**spec["broker_head"]),
        settlement_minimum_head=JournalHead(**spec["settlement_head"]),
        requests={request.idempotency_key: request},
        expected_risk_rule_version_id=rrv,
        clock=lambda: at(10),
    )
    try:
        view = inspect_feed_recovery(
            root,
            identity,
            config,
            model,
            **common,
            feed_minimum_head=JournalHead(**spec["feed_head"]),
            mapper=SyntheticMapper(),
            mapper_fingerprint=MAPPER_HASH,
            quality_policy=quality_policy(),
            max_silence=timedelta(seconds=10),
        )
    except journal.FeedRecoveryError:
        accounting = settlement_module.inspect_settlement_recovery(
            root, identity, config, model, **common
        )
        result = {"feed_recovered": False, "reopen": accounting.execution_reopen_allowed}
    else:
        accounting = view.accounting
        result = {
            "feed_recovered": True,
            "reopen": view.execution_reopen_allowed,
            "snapshot": view.snapshot(now=at(10)),
            "replay": view.quote_replay_status(
                SyntheticMapper().map_frame(frame(2, seq=2)).quotes[0], now=at(10)
            ),
        }
    pending = accounting.pending_reservations(
        {"RELIANCE": ReferenceMark(Decimal(100), at(10), "synthetic-mark")},
        evaluated_at=at(10),
        max_price_age=timedelta(seconds=5),
    )
    result.update(
        fills=len(accounting.get_fills()),
        pending=str(pending.pending_buy_notional),
        approvals=accounting.approval_bindings(),
    )
    try:
        lease = PaperSessionLease.acquire(root, identity)
    except SessionRecoveryRequired:
        result["restart_blocked"] = True
    else:
        lease.close()
        result["restart_blocked"] = False
    print(json.dumps(result), flush=True)
    sys.exit(0)
store = OperatorControlStore(
    Path(spec["controls"]), Path(spec["public_key"]).read_bytes(), "test-operator"
)
authority = PaperSessionAuthority(
    store, "grant-1", "session-1", spec["hashes"], minimum_head=ControlHead(**spec["control_head"])
)
lease = PaperSessionLease.acquire(root, identity)
now = {"at": at(0)}
broker = DurablePaperBroker(
    config, model, authority=authority, clock=lambda: now["at"], lease=lease
)
settlement = settlement_module.PaperSettlementCoordinator(broker, rrv, clock=lambda: now["at"])
feed = PaperFeedCoordinator(
    settlement,
    SyntheticMapper(),
    mapper_fingerprint=MAPPER_HASH,
    quality_policy=quality_policy(),
    max_silence=timedelta(seconds=10),
)
approval = RiskDecision(
    "candidate_synthetic",
    (RiskCheckResult("RR-1", True, "test-only"),),
    RiskVerdict.APPROVE,
    rrv,
    approved_qty=10,
    risk_decision_id=request.risk_decision_id,
)


def ready():
    _, bh = read_execution_journal(root, identity)
    _, sh = settlement_module._read(root, identity, rrv)
    _, fh = journal.read_feed_journal(root, feed._journal.document["header"])
    print(
        json.dumps(
            {"broker_head": asdict(bh), "settlement_head": asdict(sh), "feed_head": asdict(fh)}
        ),
        flush=True,
    )
    sys.stdin.readline()
    raise RuntimeError("child must be killed")


original_write = journal.sync_write


def pause_write(path, document):
    original_write(path, document)
    record = document["records"][-1]["body"]
    if record["kind"] == "INTENT":
        if mode == "after-execute-intent" and record["payload"]["operation"] == "EXECUTE":
            ready()
    else:
        operation = document["records"][-2]["body"]["payload"]["operation"]
        if (mode, operation) in [
            ("after-quality", "ASSESS"),
            ("after-frame", "PROCESS"),
            ("after-execute-effect", "EXECUTE"),
        ]:
            ready()


original_step = broker._execution_step


def pause_step(kind, payload, operation, permit=None):
    result = original_step(kind, payload, operation, permit)
    if mode == "after-broker-fill" and kind == "TICK":
        ready()
    return result


journal.sync_write = pause_write
broker._execution_step = pause_step
settlement.submit(request, approval)
feed.assess(obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0)), now=at(0))
now["at"] = at(1)
feed.process(frame(), now=at(1))
feed.execute_quote("RELIANCE", now=at(1))
raise RuntimeError("crash boundary was not reached")
"""


@pytest.mark.parametrize(
    "boundary",
    [
        "after-quality",
        "after-frame",
        "after-execute-intent",
        "after-broker-fill",
        "after-execute-effect",
    ],
)
def test_sigkill_and_two_fresh_inspectors_preserve_feed_or_refuse_uncertainty(rig, boundary):
    import select
    import subprocess
    import sys
    from dataclasses import asdict

    from governance.config.paper_session import PaperSessionLease
    from risk_execution.broker.adapters.durable_paper import DurablePaperBroker
    from risk_execution.broker.paper_journal import PaperExecutionJournal, pack

    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), rig.authority())
    PaperSessionLease.initialize(rig.ledger, identity)
    PaperExecutionJournal.initialize(rig.ledger, identity)
    approval = decision(10)
    request = request_for(approval, 10, key="fresh-feed-recovery", inst="RELIANCE")
    public = rig.ledger.parent / "child-test.pub"
    public.write_bytes(rig.public)
    spec = {
        "root": str(rig.ledger),
        "identity": asdict(identity),
        "controls": str(rig.store.root),
        "public_key": str(public),
        "control_head": asdict(rig.head),
        "hashes": rig.hashes,
        "risk_version": RRV,
        "request": pack(request),
    }
    payload = rig.ledger.parent / "synthetic-feed-recovery.json"
    payload.write_text(json.dumps(spec))
    process = subprocess.Popen(
        [sys.executable, "-c", CHILD, str(payload), boundary],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        readable, _, _ = select.select([process.stdout], [], [], 15)
        assert readable, "child did not reach feed crash boundary"
        line = process.stdout.readline()
        if not line:
            _, error = process.communicate(timeout=5)
            pytest.fail("child exited before feed crash boundary: " + error)
        spec.update(json.loads(line))
        process.kill()
        process.communicate(timeout=5)
        assert process.returncode < 0
        payload.write_text(json.dumps(spec))
        results = []
        for _ in range(2):
            child = subprocess.run(
                [sys.executable, "-c", CHILD, str(payload), "inspect"],
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            result = json.loads(child.stdout)
            complete = boundary not in ("after-execute-intent", "after-broker-fill")
            fills = int(boundary in ("after-broker-fill", "after-execute-effect"))
            assert result["feed_recovered"] is complete
            assert result["fills"] == fills
            assert result["pending"] == str(1000 - 400 * fills)
            assert result["restart_blocked"] and not result["reopen"]
            assert result["approvals"] == {approval.risk_decision_id: request.idempotency_key}
            if complete:
                assert result["replay"] == ("DUPLICATE" if fills else "UNSEEN")
            results.append(result)
        assert results[0] == results[1]
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=5)
