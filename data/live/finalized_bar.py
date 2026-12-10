"""Explicit finalized as-traded minute; metadata is a declaration, not source attestation."""

from dataclasses import asdict, dataclass
from datetime import timedelta

from data.live.observation import LiveObservation


@dataclass(frozen=True, kw_only=True)
class FinalizedMinuteBar(LiveObservation):
    interval_seconds: int
    timestamp_semantics: str
    finalized: bool
    adjusted: bool

    def __post_init__(self):
        super().__post_init__()
        if (
            type(self.interval_seconds) is not int
            or self.interval_seconds != 60
            or self.timestamp_semantics != "BAR_START"
            or self.finalized is not True
            or self.adjusted is not False
            or self.event_time.second
            or self.event_time.microsecond
            or self.publication_time is None
            or self.publication_time < self.event_time + timedelta(minutes=1)
            or self.available_time < self.publication_time
            or self.ingestion_time < self.available_time
            or not self.source_ref.strip()
        ):
            raise ValueError("explicit finalized as-traded BAR_START minute and capture required")

    @staticmethod
    def from_dict(value):
        base = LiveObservation.from_dict(value)
        return FinalizedMinuteBar(
            **asdict(base),
            **{
                k: value[k]
                for k in ("interval_seconds", "timestamp_semantics", "finalized", "adjusted")
            },
        )
