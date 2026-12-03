"""Upstox Market Data Feed V3 — pure Protobuf decoder and canonical mapper (Slice 13B).

PURE: no network, no credentials, no clock reads (the clock is injected). Provider vocabulary stops here:
everything leaving `UpstoxV3Mapper.map_frame` is a provider-neutral `QuoteObservation` /
`SessionStatusEvent` / `MapRejection`. Field numbers are taken from the Slice 13A operator probe
(`indian_market_api_probe/provider_probe.py`) and the retrieved official V3 documentation; they were
exercised on after-hours frames only. Unknown fields are preserved and counted, never dropped.

Unverified (kept as explicit source limitations on every quote): timestamp unit of `ltt`/`ts` (assumed
epoch milliseconds, configurable), candle `ts` start-vs-end semantics, depth quality in an active session.
"""

from __future__ import annotations

import hashlib
import json
import struct
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from data.live.feed_contract import FeedFrame, MapRejection, MapResult, SessionStatusEvent
from data.live.quote import CandleObservation, DepthLevel, QuoteObservation
from markets.lane import DataProvenance, MarketLane, SessionPhase

PROVIDER_ID = "UPSTOX_V3"
FEED_URL_AUTHORIZE = "https://api.upstox.com/v3/feed/market-data-feed/authorize"

ENUMS: dict[str, dict[int, str]] = {
    "type": {0: "initial_feed", 1: "live_feed", 2: "market_info"},
    "requestMode": {0: "ltpc", 1: "full_d5", 2: "option_greeks", 3: "full_d30"},
    "value": {0: "PRE_OPEN_START", 1: "PRE_OPEN_END", 2: "NORMAL_OPEN", 3: "NORMAL_CLOSE", 4: "CLOSING_START", 5: "CLOSING_END"},
}
SCHEMA: dict[str, dict[int, tuple[str, str]]] = {
    "LTPC": {1: ("ltp", "double"), 2: ("ltt", "int64"), 3: ("ltq", "int64"), 4: ("cp", "double")},
    "Quote": {1: ("bidQ", "int64"), 2: ("bidP", "double"), 3: ("askQ", "int64"), 4: ("askP", "double")},
    "MarketLevel": {1: ("bidAskQuote", "Quote[]")},
    "OHLC": {1: ("interval", "string"), 2: ("open", "double"), 3: ("high", "double"), 4: ("low", "double"),
             5: ("close", "double"), 6: ("vol", "int64"), 7: ("ts", "int64")},
    "MarketOHLC": {1: ("ohlc", "OHLC[]")},
    "OptionGreeks": {1: ("delta", "double"), 2: ("theta", "double"), 3: ("gamma", "double"), 4: ("vega", "double"), 5: ("rho", "double")},
    "MarketFullFeed": {1: ("ltpc", "LTPC"), 2: ("marketLevel", "MarketLevel"), 3: ("optionGreeks", "OptionGreeks"),
                       4: ("marketOHLC", "MarketOHLC"), 5: ("atp", "double"), 6: ("vtt", "int64"), 7: ("oi", "double"),
                       8: ("iv", "double"), 9: ("tbq", "double"), 10: ("tsq", "double")},
    "IndexFullFeed": {1: ("ltpc", "LTPC"), 2: ("marketOHLC", "MarketOHLC")},
    "FullFeed": {1: ("marketFF", "MarketFullFeed"), 2: ("indexFF", "IndexFullFeed")},
    "FirstLevelWithGreeks": {1: ("ltpc", "LTPC"), 2: ("firstDepth", "Quote"), 3: ("optionGreeks", "OptionGreeks"),
                             4: ("vtt", "int64"), 5: ("oi", "double"), 6: ("iv", "double")},
    "Feed": {1: ("ltpc", "LTPC"), 2: ("fullFeed", "FullFeed"), 3: ("firstLevelWithGreeks", "FirstLevelWithGreeks"), 4: ("requestMode", "enum")},
    "MarketInfo": {1: ("segmentStatus", "map<string,enum>")},
    "FeedResponse": {1: ("type", "enum"), 2: ("feeds", "map<string,Feed>"), 3: ("currentTs", "int64"), 4: ("marketInfo", "MarketInfo")},
}  # fmt: skip

_MAX_DEPTH = 8  # protobuf nesting guard for malformed input


def _varint(data: bytes, off: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        if off >= len(data) or shift >= 70:
            raise ValueError("invalid/truncated varint")
        b = data[off]
        off += 1
        value |= (b & 0x7F) << shift
        if not b & 0x80:
            return value, off
        shift += 7


def _fields(data: bytes):
    off = 0
    while off < len(data):
        start = off
        key, off = _varint(data, off)
        number, wire = key >> 3, key & 7
        if number == 0:
            raise ValueError("invalid field number 0")
        if wire == 0:
            value, off = _varint(data, off)
        elif wire == 1:
            if off + 8 > len(data):
                raise ValueError("truncated fixed64")
            value = struct.unpack_from("<d", data, off)[0]
            off += 8
        elif wire == 2:
            length, off = _varint(data, off)
            if off + length > len(data):
                raise ValueError("truncated length-delimited field")
            value = data[off:off + length]
            off += length
        elif wire == 5:
            if off + 4 > len(data):
                raise ValueError("truncated fixed32")
            value = struct.unpack_from("<f", data, off)[0]
            off += 4
        else:
            raise ValueError(f"unsupported wire type {wire}")
        yield number, wire, value, data[start:off]


def _i64(v: int) -> int:
    return v - (1 << 64) if v >= (1 << 63) else v


def decode_message(data: bytes, name: str, _depth: int = 0) -> dict[str, Any]:
    if _depth > _MAX_DEPTH:
        raise ValueError("protobuf nesting too deep")
    schema, out, unknown = SCHEMA[name], {}, []
    for number, wire, value, raw in _fields(data):
        spec = schema.get(number)
        if not spec:
            unknown.append({"field_number": number, "wire_type": wire, "raw_hex": raw.hex()})
            continue
        fname, kind = spec
        if kind in ("map<string,Feed>", "map<string,enum>"):
            out.setdefault(fname, {}).update(_map_entry(value, kind, _depth))
            continue
        repeated = kind.endswith("[]")
        inner = kind[:-2] if repeated else kind
        if inner in SCHEMA:
            dec: Any = decode_message(value, inner, _depth + 1)
        elif inner == "string":
            dec = value.decode("utf-8", errors="replace")
        elif inner == "int64":
            dec = _i64(value)
        elif inner == "enum":
            dec = ENUMS.get(fname, {}).get(int(value), int(value))
        else:
            dec = value
        if repeated:
            out.setdefault(fname, []).append(dec)
        else:
            out[fname] = dec
    if unknown:
        out["_unknown_fields"] = unknown
    return out


def _map_entry(data: bytes, kind: str, depth: int) -> dict[str, Any]:
    key, val = "", None
    for number, wire, raw, _ in _fields(data):
        if number == 1 and wire == 2:
            key = raw.decode("utf-8", errors="replace")
        elif number == 2:
            val = decode_message(raw, "Feed", depth + 1) if kind == "map<string,Feed>" else ENUMS["value"].get(int(raw), int(raw))
    return {key: val} if key else {}


def decode_frame(payload: bytes) -> dict[str, Any]:
    return decode_message(payload, "FeedResponse")


def count_unknown(node: Any) -> int:
    if isinstance(node, dict):
        return sum(len(v) if k == "_unknown_fields" else count_unknown(v) for k, v in node.items())
    if isinstance(node, list):
        return sum(count_unknown(x) for x in node)
    return 0


def build_subscribe_message(instrument_keys: list[str], mode: str = "full", guid: str | None = None) -> bytes:
    """V3 subscribe request. Must be sent as a BINARY frame."""
    if not instrument_keys:
        raise ValueError("instrument_keys must be non-empty")
    return json.dumps({"guid": guid or str(uuid.uuid4()), "method": "sub",
                       "data": {"mode": mode, "instrumentKeys": list(instrument_keys)}}).encode("utf-8")


# provider status -> provider-neutral SessionPhase. CLOSING_START (closing auction) is NOT mapped to a phase
# because its regular/post-market classification is unverified.
_SESSION = {"PRE_OPEN_START": SessionPhase.PRE_MARKET, "PRE_OPEN_END": SessionPhase.PRE_MARKET,
            "NORMAL_OPEN": SessionPhase.REGULAR, "CLOSING_START": SessionPhase.UNKNOWN,
            "NORMAL_CLOSE": SessionPhase.CLOSED, "CLOSING_END": SessionPhase.CLOSED}  # fmt: skip

LIMITATIONS = (
    "ltt/ts epoch unit assumed (configurable), unverified",
    "candle ts start-vs-end semantics unverified",
    "active-session depth/tick quality unverified (Slice 13A: after-hours evidence only)",
)


@dataclass(frozen=True)
class InstrumentRef:
    canonical_id: str  # NetOS instrument id (e.g. ISIN or symbol) chosen by the instrument master
    venue: str = "NSE"


def _ts(value: Any, unit: str) -> datetime | None:
    if not isinstance(value, int) or value <= 0:
        return None
    try:
        return datetime.fromtimestamp(value / (1000 if unit == "ms" else 1), tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None


class UpstoxV3Mapper:
    def __init__(
        self,
        instruments: Mapping[str, InstrumentRef],  # provider key (e.g. NSE_EQ|INE...) -> InstrumentRef
        provenance: DataProvenance,
        *,
        lane: MarketLane = MarketLane.IN_EQUITIES,
        currency: str = "INR",
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        timestamp_unit: str = "ms",
        feed_entitlement: str = "UPSTOX_FEED_V3_FULL",
        earliest_plausible: datetime = datetime(2015, 1, 1, tzinfo=UTC),
        max_future_skew: timedelta = timedelta(minutes=5),
    ):
        if timestamp_unit not in ("ms", "s"):
            raise ValueError("timestamp_unit must be 'ms' or 's'")
        self.provider_id = PROVIDER_ID
        self._inst, self._prov, self._lane, self._cur = dict(instruments), provenance, lane, currency
        self._clock, self._unit, self._ent = clock, timestamp_unit, feed_entitlement
        self._earliest, self._skew = earliest_plausible, max_future_skew
        self._session = SessionPhase.UNKNOWN  # last NSE_EQ status seen on THIS mapper instance (stateful by design)

    def configuration_payload(self) -> dict:
        """Constructor configuration only; clocks and evolving session state are separate."""
        return {
            "schema": "upstox-v3-mapper-configuration-v1",
            "provider_id": self.provider_id,
            "instruments": {
                key: {"canonical_id": value.canonical_id, "venue": value.venue}
                for key, value in sorted(self._inst.items())
            },
            "provenance": self._prov.value,
            "lane": self._lane.value,
            "currency": self._cur,
            "timestamp_unit": self._unit,
            "feed_entitlement": self._ent,
            "earliest_plausible": self._earliest.isoformat(),
            "max_future_skew_microseconds": (self._skew.days * 86400 + self._skew.seconds) * 1000000
            + self._skew.microseconds,
        }

    def map_frame(self, frame: FeedFrame) -> MapResult:
        res = MapResult()
        sha = hashlib.sha256(frame.payload).hexdigest()
        ref = f"{frame.run_id}:{frame.seq}"
        try:
            dec = decode_frame(bytes(frame.payload))
        except (ValueError, KeyError, struct.error) as exc:
            res.rejections.append(MapRejection("DECODE_ERROR", str(exc)[:120], ref))
            return res
        res.unknown_field_count = count_unknown(dec)
        info = (dec.get("marketInfo") or {}).get("segmentStatus") or {}
        for seg, status in sorted(info.items()):
            res.session_events.append(SessionStatusEvent(
                self._lane, self.provider_id, str(seg), str(status),
                _SESSION.get(str(status), SessionPhase.UNKNOWN).value, frame.receive_time, ref))
        if info.get("NSE_EQ"):
            self._session = _SESSION.get(str(info["NSE_EQ"]), SessionPhase.UNKNOWN)
        session = self._session
        for key, feed in sorted((dec.get("feeds") or {}).items()):
            self._map_feed(key, feed or {}, frame, ref, sha, session, res)
        return res

    def _map_feed(self, key, feed, frame, ref, sha, session, res) -> None:
        inst = self._inst.get(key)
        if inst is None:
            res.rejections.append(MapRejection("UNKNOWN_INSTRUMENT", "no instrument-map entry", ref, key))
            return
        ff = (feed.get("fullFeed") or {}).get("marketFF") or {}
        ltpc = ff.get("ltpc") or feed.get("ltpc") or {}
        if not ltpc or not isinstance(ltpc.get("ltp"), (int, float)):
            res.rejections.append(MapRejection("NO_LTPC", "frame carries no LTPC block", ref, key))
            return
        event = _ts(ltpc.get("ltt"), self._unit)
        if event is None:
            res.rejections.append(MapRejection("NO_LAST_TRADE_TIME", "ltt missing/zero/unparseable", ref, key))
            return
        if event < self._earliest or event > frame.receive_time + self._skew:
            res.rejections.append(MapRejection("EVENT_TIME_IMPLAUSIBLE", event.isoformat(), ref, key))
            return
        depth = tuple(DepthLevel(int(q.get("bidQ", 0)), float(q.get("bidP", 0.0)), int(q.get("askQ", 0)), float(q.get("askP", 0.0)))
                      for q in (ff.get("marketLevel") or {}).get("bidAskQuote", []) or [])  # fmt: skip
        candles = tuple(
            CandleObservation(str(c.get("interval", "")), float(c.get("open", 0.0)), float(c.get("high", 0.0)),
                              float(c.get("low", 0.0)), float(c.get("close", 0.0)), int(c.get("vol", 0)),
                              _ts(c.get("ts"), self._unit))
            for c in (ff.get("marketOHLC") or {}).get("ohlc", []) or []
        )  # fmt: skip
        res.quotes.append(QuoteObservation(
            lane=self._lane, provider_id=self.provider_id, instrument_id=inst.canonical_id,
            provider_instrument_key=key, venue=inst.venue, event_time=event, available_time=frame.receive_time,
            ingestion_time=max(self._clock(), frame.receive_time), ltp=float(ltpc["ltp"]), currency=self._cur,
            provenance=self._prov, ltq=ltpc.get("ltq"), prev_close=ltpc.get("cp"), avg_traded_price=ff.get("atp"),
            volume=ff.get("vtt"), total_buy_qty=ff.get("tbq"), total_sell_qty=ff.get("tsq"), depth=depth,
            candles=candles, session=session, source_ref=ref, frame_sha256=sha, feed_entitlement=self._ent,
            source_limitations=LIMITATIONS,
        ))  # fmt: skip
