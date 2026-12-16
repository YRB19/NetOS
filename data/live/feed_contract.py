"""Provider-neutral feed contracts: frames, transport events, reconnect policy, supervisor (Slice\
 13B).

No provider names, no network code. A transport yields raw `FeedFrame`s and `TransportEvent`s; a\
 mapper
(provider specific) turns frames into canonical observations. The supervisor decides - fail\
 closed - whether
the feed is usable right now.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Protocol

from data.live.observation import FeedEvent, FeedEventKind, _utc
from data.live.quote import QuoteObservation
from markets.lane import MarketLane


class TransportEventKind(str, Enum):  # noqa: UP042
    CONNECTED = "CONNECTED"
    SUBSCRIBED = "SUBSCRIBED"
    DISCONNECTED = "DISCONNECTED"
    RECONNECTING = "RECONNECTING"
    AUTH_FAILED = "AUTH_FAILED"
    FAILED = "FAILED"  # retry budget exhausted or unrecoverable


@dataclass(frozen=True)
class FeedFrame:
    receive_time: datetime  # UTC, taken when the frame arrived at NetOS
    payload: bytes
    run_id: str
    seq: int

    def __post_init__(self) -> None:
        _utc("receive_time", self.receive_time)
        if not isinstance(self.payload, (bytes, bytearray)):
            raise ValueError("payload must be bytes")


@dataclass(frozen=True)
class TransportEvent:
    kind: TransportEventKind
    at: datetime
    run_id: str
    detail: str = ""  # must be credential-free; the capture writer re-checks

    def __post_init__(self) -> None:
        _utc("at", self.at)


@dataclass(frozen=True)
class SessionStatusEvent:
    """Provider-neutral segment status change (e.g. NSE_EQ NORMAL_OPEN) with the raw provider\
 label kept."""

    lane: MarketLane
    provider_id: str
    segment: str
    provider_status: str
    session: str  # SessionPhase value
    at: datetime
    source_ref: str = ""
    status_kind: str = "SEGMENT"  # SEGMENT, CLOSING_AUCTION or PRE_OPEN; no order authority
    provider_updated_at: datetime | None = None  # source transition time, distinct from receipt


@dataclass(frozen=True)
class MapRejection:
    reason: str  # controlled code, e.g. DECODE_ERROR, UNKNOWN_INSTRUMENT, NO_LAST_TRADE_TIME
    detail: str
    source_ref: str
    instrument_key: str = ""


@dataclass
class MapResult:
    quotes: list[QuoteObservation] = field(default_factory=list)
    session_events: list[SessionStatusEvent] = field(default_factory=list)
    rejections: list[MapRejection] = field(default_factory=list)
    unknown_field_count: int = 0


class FrameMapper(Protocol):
    provider_id: str

    def map_frame(self, frame: FeedFrame) -> MapResult: ...


class FeedTransport(Protocol):
    def items(self) -> Iterable[FeedFrame | TransportEvent]: ...


# --------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class ReconnectPolicy:
    """Explicit and bounded. No default: the operator must choose the retry budget."""

    max_attempts: int
    backoff_seconds: tuple[float, ...]

    def __post_init__(self) -> None:
        if self.max_attempts < 0:
            raise ValueError("max_attempts must be >= 0")
        if self.max_attempts and not self.backoff_seconds:
            raise ValueError("backoff_seconds required when max_attempts > 0")
        if any(b < 0 for b in self.backoff_seconds):
            raise ValueError("backoff must be non-negative")

    def delay(self, attempt: int) -> float:  # attempt is 1-based
        return self.backoff_seconds[min(attempt, len(self.backoff_seconds)) - 1]


class Unrecoverable(Exception):  # noqa: N818
    """Raised by a connection to say retrying is pointless (e.g. authentication rejected)."""


def reconnecting_items(
    connect: Callable[[], Iterator[FeedFrame | TransportEvent]],
    policy: ReconnectPolicy,
    run_id: str,
    *,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Iterator[FeedFrame | TransportEvent]:
    """Drive `connect()` with bounded reconnects. The retry counter resets after a frame is\
 delivered.

    `connect()` must itself yield items and either return (clean end), raise `Unrecoverable`, or\
 raise
    any other exception (treated as a disconnect). Reconnection is never silent: every outage\
 emits
    DISCONNECTED and RECONNECTING events, and exhaustion emits FAILED and stops.
\x20\x20\x20\x20"""
    attempts = 0
    while True:
        try:
            for item in connect():
                if isinstance(item, FeedFrame):
                    attempts = 0
                yield item
            return  # clean end (e.g. stop requested)
        except Unrecoverable as exc:
            yield TransportEvent(
                TransportEventKind.AUTH_FAILED, clock(), run_id, type(exc).__name__
            )
            return
        except Exception as exc:  # noqa: BLE001 - any transport failure is a disconnect
            yield TransportEvent(
                TransportEventKind.DISCONNECTED, clock(), run_id, type(exc).__name__
            )
            attempts += 1
            if attempts > policy.max_attempts:
                yield TransportEvent(
                    TransportEventKind.FAILED, clock(), run_id, "retry budget exhausted"
                )
                return
            yield TransportEvent(
                TransportEventKind.RECONNECTING, clock(), run_id, f"attempt {attempts}"
            )
            sleep(policy.delay(attempts))


# --------------------------------------------------------------------------------------------------
class FeedState(str, Enum):  # noqa: UP042
    NOT_STARTED = "NOT_STARTED"
    CONNECTED_AWAITING_DATA = "CONNECTED_AWAITING_DATA"
    LIVE = "LIVE"
    STALE = "STALE"
    DISCONNECTED = "DISCONNECTED"
    FAILED_CLOSED = "FAILED_CLOSED"


class FeedSupervisor:
    """Fail-closed feed state. Only LIVE is usable.

    * No frame within `max_silence` -> STALE (threshold is REQUIRED, no default; validate it from an
      active-session capture before relying on it).
    * Disconnect -> DISCONNECTED; after reconnect the feed stays CONNECTED_AWAITING_DATA until a NEW
      frame arrives. A reconnect alone never makes it usable.
    * AUTH_FAILED / FAILED -> FAILED_CLOSED, sticky until `reset()` (an explicit operator action).
    """

    def __init__(self, max_silence: timedelta):
        if max_silence <= timedelta(0):
            raise ValueError("max_silence must be positive")
        self.max_silence = max_silence
        self._state = FeedState.NOT_STARTED
        self._last_frame: datetime | None = None
        self.events: list[TransportEvent] = []

    def on_event(self, e: TransportEvent) -> list[FeedEvent]:
        self.events.append(e)
        k = e.kind
        if k in (TransportEventKind.AUTH_FAILED, TransportEventKind.FAILED):
            self._state = FeedState.FAILED_CLOSED
        elif self._state is FeedState.FAILED_CLOSED:
            pass
        elif k is TransportEventKind.DISCONNECTED:
            self._state = FeedState.DISCONNECTED
        elif k in (TransportEventKind.CONNECTED, TransportEventKind.SUBSCRIBED):
            self._state = FeedState.CONNECTED_AWAITING_DATA
            self._last_frame = None  # old frames do not count after a (re)connect
        return []

    def on_frame(self, receive_time: datetime) -> None:
        if self._state in (FeedState.FAILED_CLOSED, FeedState.DISCONNECTED):
            return
        self._last_frame = receive_time
        self._state = FeedState.LIVE

    def state(self, now: datetime) -> FeedState:
        if self._state is FeedState.LIVE and (
            self._last_frame is None or now - self._last_frame > self.max_silence
        ):
            return FeedState.STALE
        return self._state

    def usable(self, now: datetime) -> bool:
        return self.state(now) is FeedState.LIVE

    def reset(self) -> None:
        self._state, self._last_frame = FeedState.NOT_STARTED, None


def to_quality_feed_event(
    e: TransportEvent, lane: MarketLane, provider_id: str
) -> FeedEvent | None:
    """Bridge transport events to the existing QualityEngine feed-gap mechanism."""
    if e.kind is TransportEventKind.DISCONNECTED:
        return FeedEvent(lane, provider_id, FeedEventKind.DISCONNECT, e.at)
    if e.kind is TransportEventKind.SUBSCRIBED:
        return FeedEvent(lane, provider_id, FeedEventKind.RECONNECT, e.at)
    return None
