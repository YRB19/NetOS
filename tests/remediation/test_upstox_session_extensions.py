"""Session extensions must remain visible and deny continuous-market admission."""

from dataclasses import replace
from datetime import timedelta

import pytest

from data.live.feed_contract import FeedSupervisor, TransportEvent, TransportEventKind
from data.live.feed_pipeline import FeedPipeline
from data.live.quality import QualityEngine
from data.live.upstox_v3 import count_unknown, decode_frame
from markets.lane import MarketLane, SessionPhase
from tests.slice13.helpers import policy
from tests.slice13b import pb
from tests.slice13b.test_upstox_mapper import FULL, KEY, LTT_MS, RECV, frame, mapper

UPDATED_MS = int(RECV.timestamp() * 1000) - 1000


def status_frame(kind=2, status="CAS_LM_START", *, updated=UPDATED_MS, extra=b"", wrapper=b""):
    value = pb.b(1, status) + pb.v(2, updated) + extra
    entry = pb.b(1, "NSE_EQ") + pb.b(2, value) + wrapper
    return pb.b(4, pb.b(kind, entry))


@pytest.mark.parametrize("kind,name", [(2, "casMarketStatus"), (3, "preOpenSessionStatus")])
def test_status_info_decodes_raw_label_and_provider_time(kind, name):
    decoded = decode_frame(status_frame(kind))
    assert decoded["marketInfo"][name]["NSE_EQ"] == {
        "status": "CAS_LM_START",
        "updatedTime": UPDATED_MS,
    }
    assert count_unknown(decoded) == 0


@pytest.mark.parametrize("kind,scope", [(2, "CLOSING_AUCTION"), (3, "PRE_OPEN")])
@pytest.mark.parametrize(
    "label",
    [
        "CTS_CLOSE",
        "CAS_LM_START",
        "CAS_M_STOP",
        "CAS_STOP",
        "PRE_OPEN_START",
        "PRE_OPEN_M_END",
        "PRE_OPEN_END",
        "NORMAL_OPEN",
        "NEW_PROVIDER_STATUS",
    ],
)
def test_extension_events_retain_scope_time_and_raw_label_without_authority(kind, scope, label):
    m = mapper()
    result = m.map_frame(frame(status_frame(kind, label)))
    event = next(e for e in result.session_events if e.status_kind == scope)
    assert event.provider_status == label
    assert event.provider_updated_at == RECV - timedelta(seconds=1)
    assert event.at == RECV  # receipt and provider transition time remain separate
    assert event.session == "UNKNOWN"
    assert event.source_ref == "run1:1"
    m.map_frame(frame(pb.response(info={"NSE_EQ": 2}), seq=2))
    assert m.map_frame(frame(FULL, seq=3)).quotes[0].session is SessionPhase.UNKNOWN


def test_nested_and_map_wrapper_unknown_fields_are_retained_and_fence():
    decoded = decode_frame(status_frame(extra=pb.v(99, 7), wrapper=pb.v(98, 8)))
    assert count_unknown(decoded) == 2
    assert (
        decoded["marketInfo"]["casMarketStatus"]["NSE_EQ"]["_unknown_fields"][0]["raw_hex"]
        == pb.v(99, 7).hex()
    )
    assert decoded["marketInfo"]["_unknown_fields"][0]["raw_hex"] == pb.v(98, 8).hex()
    m = mapper()
    m.map_frame(frame(status_frame(extra=pb.v(99, 7))))
    assert m.map_frame(frame(FULL, seq=2)).quotes[0].session is SessionPhase.UNKNOWN


@pytest.mark.parametrize(
    "bad",
    [
        pb.v(4, 1),  # MarketInfo must be a message
        pb.b(4, pb.v(2, 1)),  # status map entry must be a message
        pb.b(4, pb.b(2, pb.b(1, "NSE_EQ") + pb.v(2, 1))),  # StatusInfo must be a message
        pb.b(4, pb.b(2, pb.b(1, "NSE_EQ") + pb.b(2, pb.v(1, 2)))),  # string, not enum
        pb.b(4, pb.b(2, pb.b(1, "NSE_EQ") + pb.b(2, pb.b(2, "bad")))),
    ],
)
def test_wrong_wire_types_are_recorded_rejections_and_invalidate_prior_session(bad):
    m = mapper()
    m.map_frame(frame(pb.response(info={"NSE_EQ": 2})))
    result = m.map_frame(frame(bad, seq=2))
    assert [r.reason for r in result.rejections] == ["DECODE_ERROR"]
    assert result.session_events[-1].session == "UNKNOWN"
    assert m.map_frame(frame(FULL, seq=3)).quotes[0].session is SessionPhase.UNKNOWN


def test_public_pipeline_discards_cached_regular_quote_on_extension_only_update():
    quality = replace(
        policy(),
        lane=MarketLane.IN_EQUITIES,
        currency="INR",
        supported_instruments=("RELIANCE",),
        required_instruments=("RELIANCE",),
    )
    pipe = FeedPipeline(
        mapper(), FeedSupervisor(timedelta(seconds=30)), quality=QualityEngine(quality)
    )
    pipe.process(frame(pb.response(info={"NSE_EQ": 2})))
    pipe.process(frame(FULL, seq=2))
    assert pipe.usable(RECV)
    pipe.process(frame(status_frame(), seq=3))
    assert not pipe.usable(RECV)
    pipe.process(frame(FULL, seq=4))
    assert not pipe.usable(RECV)


def test_reconnect_requires_new_segment_status_even_if_quotes_arrive_first():
    m = mapper()
    pipe = FeedPipeline(m, FeedSupervisor(timedelta(seconds=30)))
    pipe.process(frame(pb.response(info={"NSE_EQ": 2})))
    pipe.process(TransportEvent(TransportEventKind.DISCONNECTED, RECV, "run1"))
    pipe.process(TransportEvent(TransportEventKind.CONNECTED, RECV, "run1"))
    result = pipe.process(frame(FULL, seq=2))
    assert result.quotes[0].session is SessionPhase.UNKNOWN
    pipe.process(frame(pb.response(info={"NSE_EQ": 2}), seq=3))
    assert pipe.process(frame(FULL, seq=4)).quotes[0].session is SessionPhase.REGULAR


def test_reconnect_does_not_clear_lifetime_auction_fence():
    pipe = FeedPipeline(mapper(), FeedSupervisor(timedelta(seconds=30)))
    pipe.process(frame(status_frame()))
    pipe.process(TransportEvent(TransportEventKind.CONNECTED, RECV, "run1"))
    pipe.process(frame(pb.response(info={"NSE_EQ": 2}), seq=2))
    assert pipe.process(frame(FULL, seq=3)).quotes[0].session is SessionPhase.UNKNOWN


def test_auction_price_and_eligibility_decode_without_becoming_last_trade():
    ltpc = pb.ltpc(100.0, LTT_MS) + pb.b(5, pb.d(1, 105.0))
    full = pb.b(1, ltpc) + pb.d(11, 105.0) + pb.d(12, 99.0) + pb.v(13, 20)
    full += pb.v(14, -5) + pb.v(15, -2) + pb.v(16, 1)
    payload = pb.response({KEY: pb.b(2, pb.b(1, full))})
    decoded = decode_frame(payload)["feeds"][KEY]["fullFeed"]["marketFF"]
    assert decoded["casEligible"] is True
    assert decoded["ltpc"]["iep"]["value"] == 105.0
    assert (decoded["iiqTotal"], decoded["iiqM"]) == (-5, -2)
    m = mapper()
    m.map_frame(frame(pb.response(info={"NSE_EQ": 2})))
    q = m.map_frame(frame(payload, seq=2)).quotes[0]
    assert q.ltp == 100.0
    assert q.session is SessionPhase.UNKNOWN  # indicative price alone also denies admission
    assert m.map_frame(frame(FULL, seq=3)).quotes[0].session is SessionPhase.UNKNOWN


def test_missing_proto_bool_is_not_explicit_false():
    # casEligible is a proto3 scalar; omitted false and unknown have no distinct wire presence.
    ff = decode_frame(FULL)["feeds"][KEY]["fullFeed"]["marketFF"]
    assert "casEligible" not in ff


@pytest.mark.parametrize(
    "auction",
    [
        pb.d(12, 99.0),
        pb.v(13, 20),
        pb.v(14, -5),
        pb.v(15, 1),
        None,  # a present but empty wrapped indicative price inside the single LTPC
    ],
)
def test_partial_auction_fields_also_deny_without_market_info(auction):
    trade = pb.ltpc(100.0, LTT_MS) + (pb.b(5, b"") if auction is None else b"")
    full = pb.b(1, trade) + (auction or b"")
    m = mapper()
    m.map_frame(frame(pb.response(info={"NSE_EQ": 2})))
    result = m.map_frame(frame(pb.response({KEY: pb.b(2, pb.b(1, full))}), seq=2))
    assert result.quotes[0].session is SessionPhase.UNKNOWN


@pytest.mark.parametrize("value,expected", [(0, False), (1, True)])
def test_eligibility_alone_does_not_establish_an_auction_or_release_denial(value, expected):
    full = pb.b(1, pb.ltpc(100.0, LTT_MS)) + pb.v(16, value)
    payload = pb.response({KEY: pb.b(2, pb.b(1, full))})
    assert decode_frame(payload)["feeds"][KEY]["fullFeed"]["marketFF"]["casEligible"] is expected
    m = mapper()
    m.map_frame(frame(status_frame()))
    assert m.map_frame(frame(payload, seq=2)).quotes[0].session is SessionPhase.UNKNOWN


@pytest.mark.parametrize("bad", [pb.v(16, 2), pb.d(16, 1.0), pb.v(11, 3)])
def test_wrong_auction_field_types_fail_as_rejections(bad):
    full = pb.b(1, pb.ltpc(100.0, LTT_MS)) + bad
    result = mapper().map_frame(frame(pb.response({KEY: pb.b(2, pb.b(1, full))})))
    assert [r.reason for r in result.rejections] == ["DECODE_ERROR"]
    assert not result.quotes


@pytest.mark.parametrize("updated", [0, -1])
def test_invalid_provider_status_time_never_substitutes_receive_time(updated):
    result = mapper().map_frame(frame(status_frame(updated=updated)))
    event = next(e for e in result.session_events if e.status_kind == "CLOSING_AUCTION")
    assert event.provider_updated_at is None
    assert event.at == RECV
    assert event.session == "UNKNOWN"


def test_duplicate_market_info_cannot_erase_an_auction_in_the_same_frame():
    payload = status_frame() + pb.response(info={"NSE_EQ": 2})
    result = mapper().map_frame(frame(payload))
    assert [r.reason for r in result.rejections] == ["DECODE_ERROR"]
    assert result.session_events[-1].session == "UNKNOWN"


def test_duplicate_nested_trade_cannot_erase_indicative_price():
    with_indicative = pb.ltpc(100.0, LTT_MS) + pb.b(5, pb.d(1, 105.0))
    full = pb.b(1, with_indicative) + pb.b(1, pb.ltpc(100.0, LTT_MS))
    m = mapper()
    m.map_frame(frame(pb.response(info={"NSE_EQ": 2})))
    result = m.map_frame(frame(pb.response({KEY: pb.b(2, pb.b(1, full))}), seq=2))
    assert [r.reason for r in result.rejections] == ["DECODE_ERROR"]
    assert not result.quotes


def test_duplicate_instrument_map_key_cannot_replace_indicative_quote():
    indicative = pb.b(1, pb.ltpc(100.0, LTT_MS) + pb.b(5, pb.d(1, 105.0)))
    payload = pb.response({KEY: indicative}) + pb.b(
        2, pb.b(1, KEY) + pb.b(2, pb.feed(100.0, LTT_MS))
    )
    result = mapper().map_frame(frame(payload))
    assert [r.reason for r in result.rejections] == ["DECODE_ERROR"]
    assert not result.quotes
