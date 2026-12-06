"""Capture raw frames, then supervise/map; distinguish quote readiness from traffic."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from data.live.capture import FrameCaptureWriter
from data.live.feed_contract import (
    FeedFrame,
    FeedSupervisor,
    FrameMapper,
    MapResult,
    TransportEvent,
    TransportEventKind,
    to_quality_feed_event,
)  # fmt: skip
from data.live.quality import QualityEngine
from data.live.quote import QuoteObservation, quote_problems
from markets.lane import SessionPhase


@dataclass
class FeedPipeline:
    mapper: FrameMapper
    supervisor: FeedSupervisor
    capture: FrameCaptureWriter | None = None
    quality: QualityEngine | None = None
    results: list[MapResult] = field(default_factory=list)
    _quotes: dict[str, QuoteObservation] = field(default_factory=dict, init=False, repr=False)

    def process(self, item: FeedFrame | TransportEvent) -> MapResult | None:
        if isinstance(item, TransportEvent):
            if self.capture:
                self.capture.write_event(item)
            self.supervisor.on_event(item)
            if item.kind in (
                TransportEventKind.CONNECTED,
                TransportEventKind.SUBSCRIBED,
                TransportEventKind.DISCONNECTED,
                TransportEventKind.RECONNECTING,
                TransportEventKind.AUTH_FAILED,
                TransportEventKind.FAILED,
            ):
                self._quotes.clear()  # every instrument must be observed after reconnect
                # Stateful mappers must also discard the old connection's segment status.
                # Optional for provider-neutral/stateless implementations.
                on_transport = getattr(self.mapper, "on_transport_event", None)
                if on_transport is not None:
                    on_transport(item)
            if self.quality:
                fe = to_quality_feed_event(item, self.quality.policy.lane, self.mapper.provider_id)
                if fe:
                    self.quality.record_feed_event(fe)
            return None
        if self.capture:  # raw bytes are persisted BEFORE mapping, always
            self.capture.write_frame(item)
        self.supervisor.on_frame(item.receive_time)
        try:
            res = self.mapper.map_frame(item)
        except Exception:
            self._quotes.clear()
            raise
        self.results.append(res)
        if self.quality is not None:
            policy = self.quality.policy
            for event in res.session_events:
                if event.lane is policy.lane and event.session != SessionPhase.REGULAR.value:
                    self._quotes.clear()
            for quote in res.quotes:
                if quote.instrument_id not in policy.supported_instruments:
                    continue
                if (
                    quote.lane is policy.lane
                    and quote.currency == policy.currency
                    and quote.session is SessionPhase.REGULAR
                    and quote.available_time == item.receive_time
                    and not quote_problems(quote)
                ):
                    previous = self._quotes.get(quote.instrument_id)
                    if previous is None or quote.available_time >= previous.available_time:
                        self._quotes[quote.instrument_id] = quote
                else:
                    self._quotes.pop(quote.instrument_id, None)
        return res

    def run(
        self,
        items: Iterable[FeedFrame | TransportEvent],
        *,
        stop: Callable[[], bool] = lambda: False,
    ) -> None:
        for it in items:
            self.process(it)
            if stop():
                return

    def usable(self, now: datetime) -> bool:
        """Conservative quote readiness, separate from supervisor transport liveness.

        Requires an explicit quality policy and fresh valid regular-session coverage for
        EVERY required instrument. Receipt age is not proof of order-book age; last-trade
        time is deliberately not repurposed as a book-update timestamp. No candle is
        silently promoted to a finalized/usable bar here.
        """
        if self.quality is None or not self.supervisor.usable(now):
            return False
        policy = self.quality.policy
        if not policy.required_instruments:
            return False
        for instrument in policy.required_instruments:
            quote = self._quotes.get(instrument)
            if (
                quote is None
                or not timedelta(0) <= now - quote.available_time <= policy.max_staleness
            ):
                return False
        return True
