"""F06: transport traffic is distinct from valid per-instrument quote readiness."""

from dataclasses import replace
from datetime import timedelta

import pytest

from data.live.feed_contract import (
    FeedFrame,
    FeedSupervisor,
    MapRejection,
    MapResult,
    SessionStatusEvent,
    TransportEvent,
    TransportEventKind,
)
from data.live.feed_pipeline import FeedPipeline
from data.live.quality import QualityEngine
from data.live.quote import QuoteObservation
from data.live.upstox_v3 import UpstoxV3Mapper
from markets.lane import DataProvenance, MarketLane, SessionPhase
from tests.slice13.helpers import T0, policy


class Mapper:
    provider_id = "SYNTH_A"

    def __init__(self):
        self.result = MapResult()

    def map_frame(self, frame):
        return self.result


def quote(inst="AAA", at=T0, **overrides):
    result = QuoteObservation(
        lane=MarketLane.US_EQUITIES,
        provider_id="SYNTH_A",
        instrument_id=inst,
        provider_instrument_key=inst,
        venue="XTST",
        event_time=at,
        available_time=at,
        ingestion_time=at,
        ltp=100,
        currency="USD",
        provenance=DataProvenance.SYNTHETIC,
        session=SessionPhase.REGULAR,
    )
    return replace(result, **overrides)


def setup_pipeline():
    mapper = Mapper()
    eng = QualityEngine(replace(policy(), max_staleness=timedelta(seconds=5)))
    pipe = FeedPipeline(mapper, FeedSupervisor(timedelta(seconds=30)), quality=eng)
    return mapper, pipe


def deliver(mapper, pipe, quotes=(), events=(), at=T0):
    mapper.result = MapResult(quotes=list(quotes), session_events=list(events))
    pipe.process(FeedFrame(at, b"synthetic frame", "regression", 1))


def test_bad_bytes_cannot_establish_price_readiness():
    pipe = FeedPipeline(
        UpstoxV3Mapper({}, DataProvenance.REPLAY, clock=lambda: T0),
        FeedSupervisor(timedelta(seconds=30)),
    )
    result = pipe.process(FeedFrame(T0, b"\xff", "regression", 1))
    assert result.rejections
    assert pipe.supervisor.usable(T0)  # traffic only
    assert not pipe.usable(T0)


def test_no_quality_policy_never_claims_market_readiness():
    mapper = Mapper()
    pipe = FeedPipeline(mapper, FeedSupervisor(timedelta(seconds=30)))
    deliver(mapper, pipe, [quote()])
    assert not pipe.usable(T0)


def test_all_required_instruments_need_valid_fresh_quotes():
    mapper, pipe = setup_pipeline()
    deliver(mapper, pipe, [quote()])
    assert not pipe.usable(T0)
    deliver(mapper, pipe, [quote("BBB")])
    assert pipe.usable(T0)
    later = T0 + timedelta(seconds=6)
    deliver(mapper, pipe, [quote(at=later)], at=later)
    assert pipe.supervisor.usable(later)
    assert not pipe.usable(later)  # AAA traffic cannot hide stale BBB


@pytest.mark.parametrize(
    "overrides",
    [
        {"ltp": float("nan")},
        {"ltp": -1},
        {"currency": "INR"},
        {"session": SessionPhase.UNKNOWN},
        {"session": SessionPhase.CLOSED},
        {"lane": MarketLane.IN_EQUITIES},
    ],
)
def test_invalid_quote_cannot_refresh_readiness(overrides):
    mapper, pipe = setup_pipeline()
    deliver(mapper, pipe, [quote(), quote("BBB")])
    assert pipe.usable(T0)
    deliver(mapper, pipe, [quote(**overrides)])
    assert not pipe.usable(T0)


def test_session_only_packet_cannot_establish_or_preserve_readiness():
    mapper, pipe = setup_pipeline()
    closed = SessionStatusEvent(MarketLane.US_EQUITIES, "SYNTH_A", "TEST", "CLOSED", "CLOSED", T0)
    deliver(mapper, pipe, events=[closed])
    assert not pipe.usable(T0)
    deliver(mapper, pipe, [quote(), quote("BBB")])
    assert pipe.usable(T0)
    deliver(mapper, pipe, events=[closed])
    assert not pipe.usable(T0)


def test_reconnect_requires_new_quotes_for_every_required_instrument():
    mapper, pipe = setup_pipeline()
    deliver(mapper, pipe, [quote(), quote("BBB")])
    for kind in (
        TransportEventKind.DISCONNECTED,
        TransportEventKind.CONNECTED,
        TransportEventKind.SUBSCRIBED,
    ):
        pipe.process(TransportEvent(kind, T0, "regression"))
    deliver(mapper, pipe, [quote()])
    assert not pipe.usable(T0)
    deliver(mapper, pipe, [quote("BBB")])
    assert pipe.usable(T0)


def test_fresh_receipt_does_not_claim_last_trade_is_book_timestamp():
    mapper, pipe = setup_pipeline()
    old_trade = T0 - timedelta(days=1)
    deliver(mapper, pipe, [quote(event_time=old_trade), quote("BBB", event_time=old_trade)])
    assert pipe.usable(T0)  # quote readiness, not proof of executable-book age
    assert not pipe.usable(T0 + timedelta(seconds=6))


def test_readiness_rejects_future_receipt_relative_to_decision_clock():
    mapper, pipe = setup_pipeline()
    later = T0 + timedelta(seconds=1)
    deliver(mapper, pipe, [quote(at=later), quote("BBB", at=later)], at=later)
    assert not pipe.usable(T0)


def test_malformed_traffic_does_not_refresh_previously_valid_price_coverage():
    mapper, pipe = setup_pipeline()
    deliver(mapper, pipe, [quote(), quote("BBB")])
    mapper.result = MapResult(rejections=[MapRejection("DECODE_ERROR", "invalid bytes", "r:2")])
    later = T0 + timedelta(seconds=6)
    pipe.process(FeedFrame(later, b"\xff", "regression", 2))
    assert pipe.supervisor.usable(later)
    assert not pipe.usable(later)


def test_mapper_exception_clears_cached_readiness():
    mapper, pipe = setup_pipeline()
    deliver(mapper, pipe, [quote(), quote("BBB")])

    def fail(frame):
        raise ValueError("mapper failure")

    mapper.map_frame = fail
    with pytest.raises(ValueError, match="mapper failure"):
        pipe.process(FeedFrame(T0, b"bad", "regression", 2))
    assert not pipe.usable(T0)
