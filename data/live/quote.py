"""QuoteObservation — provider-neutral canonical quote/tick observation (Slice 13B).

Carries NO provider vocabulary (no Protobuf names, no provider enums). Event time, availability\
 (receive)
time and ingestion time stay separate; UTC only. Prices are not range-validated in the\
 constructor so
invalid values reach `quote_problems()` and are recorded, never silently dropped or \"fixed\".
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import UTC, datetime

from data.live.observation import LiveObservation, _utc
from markets.lane import DataProvenance, MarketLane, SessionPhase
from shared.versioning.content_hash import hash_json_stable


@dataclass(frozen=True)
class DepthLevel:
    """One price level. Values are exactly as delivered; an all-zero level is EMPTY, not 'zero\
 liquidity'."""

    bid_qty: int
    bid_price: float
    ask_qty: int
    ask_price: float

    @property
    def empty(self) -> bool:
        return not (self.bid_qty or self.bid_price or self.ask_qty or self.ask_price)


@dataclass(frozen=True)
class CandleObservation:
    interval: (
        str  # provider label passed through verbatim (e.g. "1d", "I1"); semantics NOT normalised
    )
    open: float
    high: float
    low: float
    close: float
    volume: int
    ts: datetime | None  # candle timestamp as delivered; start-vs-end semantics UNVERIFIED


@dataclass(frozen=True)
class QuoteObservation:
    lane: MarketLane
    provider_id: str
    instrument_id: str  # canonical NetOS id supplied by the instrument map, never invented here
    provider_instrument_key: str
    venue: str
    event_time: datetime  # last-trade time as delivered by the source
    available_time: datetime  # when NetOS received the frame (UTC)
    ingestion_time: datetime
    ltp: float
    currency: str
    provenance: DataProvenance
    ltq: int | None = None
    prev_close: float | None = None
    avg_traded_price: float | None = None
    volume: int | None = None
    total_buy_qty: float | None = None
    total_sell_qty: float | None = None
    depth: tuple[DepthLevel, ...] = ()
    candles: tuple[CandleObservation, ...] = ()
    session: SessionPhase = SessionPhase.UNKNOWN
    source_ref: str = ""  # run_id:seq of the raw captured frame
    frame_sha256: str = ""
    feed_entitlement: str = "UNSPECIFIED"
    source_limitations: tuple[str, ...] = field(default_factory=tuple)
    book_time: datetime | None = None
    book_time_basis: str = "UNKNOWN"

    def __post_init__(self) -> None:
        for n in ("provider_id", "instrument_id", "provider_instrument_key", "venue", "currency"):
            if not getattr(self, n) or not str(getattr(self, n)).strip():
                raise ValueError(f"{n} must be non-empty")
        for n in ("event_time", "available_time", "ingestion_time"):
            _utc(n, getattr(self, n))
        if self.book_time is not None:
            _utc("book_time", self.book_time)
        if not isinstance(self.provenance, DataProvenance):
            raise ValueError("provenance must be a DataProvenance")
        if not isinstance(self.ltp, (int, float)) or isinstance(self.ltp, bool):
            raise ValueError("ltp must be numeric")

    @property
    def identity(self) -> tuple[str, str, str, str, str]:
        return (
            self.provider_id,
            self.instrument_id,
            self.venue,
            self.event_time.isoformat(),
            self.frame_sha256,
        )

    def to_dict(self) -> dict:
        def dt(x):
            return x.isoformat() if isinstance(x, datetime) else x

        return {
            "lane": self.lane.value,
            "provider_id": self.provider_id,
            "instrument_id": self.instrument_id,
            "provider_instrument_key": self.provider_instrument_key,
            "venue": self.venue,
            "event_time": dt(self.event_time),
            "available_time": dt(self.available_time),
            "ingestion_time": dt(self.ingestion_time),
            "ltp": self.ltp,
            "currency": self.currency,
            "provenance": self.provenance.value,
            "ltq": self.ltq,
            "prev_close": self.prev_close,
            "avg_traded_price": self.avg_traded_price,
            "volume": self.volume,
            "total_buy_qty": self.total_buy_qty,
            "total_sell_qty": self.total_sell_qty,
            "depth": [vars(d).copy() for d in self.depth],
            "candles": [
                {**{k: v for k, v in vars(c).items() if k != "ts"}, "ts": dt(c.ts)}
                for c in self.candles
            ],
            "session": self.session.value,
            "source_ref": self.source_ref,
            "frame_sha256": self.frame_sha256,
            "feed_entitlement": self.feed_entitlement,
            "source_limitations": list(self.source_limitations),
            "book_time": dt(self.book_time),
            "book_time_basis": self.book_time_basis,
        }

    def content_hash(self) -> str:
        return hash_json_stable(self.to_dict())

    def comparable_dict(self) -> dict:
        """Everything except provenance: used to prove live-path and replay-path output parity."""
        d = self.to_dict()
        d.pop("provenance")
        return d


def quote_problems(
    q: QuoteObservation, *, earliest: datetime = datetime(2015, 1, 1, tzinfo=UTC)
) -> list[str]:
    """Deterministic validity findings. Empty list = no problems found (not a quality guarantee)."""
    out: list[str] = []
    if math.isnan(q.ltp) or math.isinf(q.ltp) or q.ltp <= 0:
        out.append("LTP_INVALID")
    if q.ltq is not None and q.ltq < 0:
        out.append("LTQ_NEGATIVE")
    if q.volume is not None and q.volume < 0:
        out.append("VOLUME_NEGATIVE")
    if q.event_time < earliest:
        out.append("EVENT_TIME_IMPLAUSIBLE")
    if q.available_time < q.event_time:
        out.append("AVAILABLE_BEFORE_EVENT")
    if q.ingestion_time < q.available_time:
        out.append("INGESTION_BEFORE_AVAILABLE")
    for lv in q.depth:
        vals = (lv.bid_price, lv.ask_price)
        if (
            any(math.isnan(v) or math.isinf(v) or v < 0 for v in vals)
            or lv.bid_qty < 0
            or lv.ask_qty < 0
        ):
            out.append("DEPTH_INVALID")
            break
    live = [lv for lv in q.depth if not lv.empty]
    if live and any(
        lv.bid_price and lv.ask_price and lv.bid_price > lv.ask_price for lv in live[:1]
    ):
        out.append("CROSSED_TOP_OF_BOOK")
    for c in q.candles:
        vs = (c.open, c.high, c.low, c.close)
        if (
            any(math.isnan(v) or math.isinf(v) or v <= 0 for v in vs)
            or c.volume < 0
            or c.high < max(c.open, c.close, c.low)
            or c.low > min(c.open, c.close, c.high)
        ):
            out.append(f"CANDLE_INVALID:{c.interval}")
    return out


def candle_to_live_observation(
    q: QuoteObservation, interval: str, revision: int = 0
) -> LiveObservation | None:
    """Bridge one candle of a quote into the existing bar pipeline (QualityEngine /\
 ObservationStore).

    The candle timestamp is used as event_time only when present; otherwise None (never\
 fabricated).
\x20\x20\x20\x20"""
    for c in q.candles:
        if c.interval == interval and c.ts is not None:
            return LiveObservation(
                lane=q.lane,
                provider_id=q.provider_id,
                instrument_id=q.instrument_id,
                venue=q.venue,
                event_time=c.ts,
                available_time=q.available_time,
                ingestion_time=q.ingestion_time,
                open=c.open,
                high=c.high,
                low=c.low,
                close=c.close,
                volume=c.volume,
                currency=q.currency,
                provenance=q.provenance,
                session=q.session,
                revision=revision,
                source_ref=q.source_ref,
                feed_entitlement=q.feed_entitlement,
                source_limitations=q.source_limitations
                + ("candle timestamp semantics unverified",),
            )
    return None
