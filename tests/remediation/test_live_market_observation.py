"""Display isolation and a session defect reproduced by the real closing-auction capture."""

from datetime import timedelta

import pytest

from console_api.errors import ApiError
from console_api.server import route
from console_api.store import ArtifactStore
from markets.lane import SessionPhase
from tests.slice13b import pb
from tests.slice13b.test_upstox_mapper import FULL, frame, mapper
from tools.live_market_observer import describe_candles, write_snapshot


def auction_info():
    # Official V3 MarketInfo field 2 = map<string,StatusInfo> casMarketStatus.
    status = pb.b(1, "CAS_LM_START") + pb.v(2, 1796377800041)
    entry = pb.b(1, "NSE_EQ") + pb.b(2, status)
    info = pb.b(1, pb.b(1, "NSE_EQ") + pb.v(2, 2)) + pb.b(2, entry)
    return pb.b(4, info)


def test_decoded_closing_auction_never_becomes_regular():
    m = mapper()
    result = m.map_frame(frame(auction_info()))
    assert result.unknown_field_count == 0
    assert result.session_events[-1].status_kind == "CLOSING_AUCTION"
    assert result.session_events[-1].provider_status == "CAS_LM_START"
    assert result.session_events[-1].session == "UNKNOWN"
    assert m.map_frame(frame(FULL, seq=2)).quotes[0].session is SessionPhase.UNKNOWN


def test_later_segment_open_cannot_clear_unknown_session_extension():
    m = mapper()
    m.map_frame(frame(auction_info()))
    m.map_frame(frame(pb.response(info={"NSE_EQ": 2}), seq=2))
    assert m.map_frame(frame(FULL, seq=3)).quotes[0].session is SessionPhase.UNKNOWN


def test_unknown_session_extension_without_segment_status_fences_prior_regular():
    m = mapper()
    m.map_frame(frame(pb.response(info={"NSE_EQ": 2})))
    m.map_frame(frame(pb.b(4, pb.b(3, b"unknown preopen status")), seq=2))
    assert m.map_frame(frame(FULL, seq=3)).quotes[0].session is SessionPhase.UNKNOWN


def test_market_api_refuses_missing_or_wrong_schema(tmp_path):
    store = ArtifactStore(tmp_path)
    with pytest.raises(ApiError):
        route(store, "/api/market-observation", {})
    (tmp_path / "market-observation.json").write_text('{"schema":"wrong"}')
    with pytest.raises(ApiError):
        route(store, "/api/market-observation", {})


def test_snapshot_read_has_no_write_or_execution_authority(tmp_path):
    write_snapshot(
        tmp_path, {"schema": "netos-market-observation-v1", "execution_authorized": True}
    )
    before = (tmp_path / "market-observation.json").read_bytes()
    kind, result = route(ArtifactStore(tmp_path), "/api/market-observation", {})
    assert kind == "json" and result["execution_authorized"] is False
    assert (tmp_path / "market-observation.json").read_bytes() == before
    assert not (tmp_path / "market-observation.pending").exists()


def test_descriptive_candles_never_claim_historical_availability():
    from datetime import UTC, datetime

    start = datetime(2026, 12, 4, 3, 45, tzinfo=UTC)
    rows = [
        [(start + timedelta(minutes=i)).isoformat(), 100, 101, 99, 100, 10, 0] for i in range(16)
    ]
    # The unfinished sixteenth minute must be excluded even from the descriptive plot.
    result = describe_candles(rows, start + timedelta(minutes=15, seconds=30))
    assert result["bar_count"] == 15
    assert result["historical_availability"] == "UNKNOWN"
    assert result["backtest_performed"] is False
    assert result["first_breakout"] is None
    assert result["opening_range_complete"] is True


def test_missing_opening_minute_blocks_descriptive_range():
    from datetime import UTC, datetime

    result = describe_candles([], datetime(2026, 12, 4, 10, tzinfo=UTC))
    assert result["opening_range_complete"] is False
    assert result["range_high"] is None
