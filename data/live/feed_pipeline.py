"""FeedPipeline — capture raw first, then supervise and map (Slice 13B). Provider-neutral, no network."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime

from data.live.capture import FrameCaptureWriter
from data.live.feed_contract import (
    FeedFrame, FeedSupervisor, FrameMapper, MapResult, TransportEvent, to_quality_feed_event,
)  # fmt: skip
from data.live.quality import QualityEngine


@dataclass
class FeedPipeline:
    mapper: FrameMapper
    supervisor: FeedSupervisor
    capture: FrameCaptureWriter | None = None
    quality: QualityEngine | None = None
    results: list[MapResult] = field(default_factory=list)

    def process(self, item: FeedFrame | TransportEvent) -> MapResult | None:
        if isinstance(item, TransportEvent):
            if self.capture:
                self.capture.write_event(item)
            self.supervisor.on_event(item)
            if self.quality:
                fe = to_quality_feed_event(item, self.quality.policy.lane, self.mapper.provider_id)
                if fe:
                    self.quality.record_feed_event(fe)
            return None
        if self.capture:  # raw bytes are persisted BEFORE mapping, always
            self.capture.write_frame(item)
        self.supervisor.on_frame(item.receive_time)
        res = self.mapper.map_frame(item)
        self.results.append(res)
        return res

    def run(self, items: Iterable[FeedFrame | TransportEvent], *, stop: Callable[[], bool] = lambda: False) -> None:
        for it in items:
            self.process(it)
            if stop():
                return

    def usable(self, now: datetime) -> bool:
        return self.supervisor.usable(now)
