"""Bounded point-in-time features from journaled, quality-accepted observations (ADR-50)."""

from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from datetime import timedelta

from data.features.calendar import shift_months
from data.features.context_builder import (
    build_feature_snapshots,
    compute_market_data_snapshot_version,
)
from data.features.momentum import MomentumConfig, MomentumFeatureBuilder
from data.live.observation import _utc
from data.validation.validators import is_stale
from domain.models.feature_snapshot import FeatureSnapshot
from domain.models.market_data import MarketData
from shared.versioning.runtime_artifact import source_fingerprint
from simulation.paper_feed_journal import decode_input, encode
from simulation.paper_risk_journal import RiskMemoryError
from simulation.paper_settlement import canonical_bytes, digest


def trace_encode(value):
    """Exact existing evidence tags, extended to immutable snapshot mappings."""
    if is_dataclass(value) and not isinstance(value, type):
        return {
            "dataclass": type(value).__name__,
            "fields": {f.name: trace_encode(getattr(value, f.name)) for f in fields(value)},
        }
    if isinstance(value, Mapping):
        return {
            "map": sorted(
                [[trace_encode(k), trace_encode(v)] for k, v in value.items()],
                key=lambda pair: canonical_bytes(pair[0]),
            )
        }
    if isinstance(value, (tuple, list)):
        return {"tuple" if isinstance(value, tuple) else "list": [trace_encode(v) for v in value]}
    return encode(value)


@dataclass(frozen=True)
class CapturedFeaturePolicy:
    kind: str
    staleness_threshold: timedelta
    max_observations: int
    momentum: MomentumConfig | None = None

    def __post_init__(self):
        if (
            self.kind not in {"context", "momentum"}
            or not isinstance(self.staleness_threshold, timedelta)
            or self.staleness_threshold <= timedelta(0)
            or type(self.max_observations) is not int
            or not 1 <= self.max_observations <= 256
            or (self.kind == "context" and self.momentum is not None)
            or (
                self.kind == "momentum"
                and (type(self.momentum) is not MomentumConfig or self.momentum.validate())
            )
        ):
            raise ValueError("explicit valid captured-feature policy is required")

    def configuration_payload(self):
        return {
            "policy": "captured-observation-features-v1",
            "kind": self.kind,
            "staleness_us": self.staleness_threshold // timedelta(microseconds=1),
            "max_observations": self.max_observations,
            "momentum": None if self.momentum is None else self.momentum.payload(),
            "implementations": [
                source_fingerprint(c)
                for c in (
                    build_feature_snapshots,
                    compute_market_data_snapshot_version,
                    MomentumFeatureBuilder,
                    shift_months,
                    is_stale,
                    MarketData,
                    FeatureSnapshot,
                )
            ],
        }

    def build(self, document, universe, now):
        """Caller retains the checked feed prefix; never promote quotes/candles to bars."""
        _utc("feature time", now)
        records = document["records"]
        if len(records) % 2:
            raise RiskMemoryError("feature history has an unresolved feed intent")
        selected, sources = {}, []
        for index in range(0, len(records), 2):
            intent = records[index]["body"]["payload"]
            effect = records[index + 1]["body"]["payload"]
            if intent["operation"] != "ASSESS":
                continue
            observed, processed = decode_input(intent["input"]), decode_input(intent["now"])
            verdict = effect["result"]["fields"]["verdict"]["value"]
            if verdict not in {"ACCEPTED", "CORRECTION_ACCEPTED", "OUT_OF_ORDER"}:
                continue
            if (
                max(
                    observed.event_time,
                    observed.available_time,
                    observed.ingestion_time,
                    observed.publication_time or observed.event_time,
                    processed,
                )
                > now
            ):
                raise RiskMemoryError("feature source was unavailable at decision time")
            if observed.instrument_id not in universe.instrument_ids:
                continue
            sources.append(
                {
                    "sequence": index + 1,
                    "input_digest": digest(intent["input"]),
                    "observation_hash": observed.content_hash(),
                    "verdict": verdict,
                }
            )
            if len(sources) > self.max_observations:
                raise RiskMemoryError("captured feature history capacity exceeded; no pruning")
            key = (observed.instrument_id, observed.event_time)
            previous = selected.get(key)
            if previous is not None and previous.identity != observed.identity:
                raise RiskMemoryError("ambiguous feature sources for one instrument/event")
            selected[key] = observed
        observations = [selected[k] for k in sorted(selected)]
        visible = [
            MarketData(
                o.instrument_id,
                o.event_time,
                o.open,
                o.high,
                o.low,
                o.close,
                o.volume,
                o.provider_id,
                o.ingestion_time,
                o.content_hash(),
                raw_ref=o.source_ref,
            )
            for o in observations
        ]
        version = compute_market_data_snapshot_version(visible)
        kwargs = dict(
            market_data_snapshot_version=version, staleness_threshold=self.staleness_threshold
        )
        if self.kind == "momentum":
            snapshots = MomentumFeatureBuilder(self.momentum).build(
                visible, universe, now, **kwargs
            )
        else:
            snapshots = build_feature_snapshots(visible, universe, now, **kwargs)
        return tuple(snapshots), {
            "policy": digest(self.configuration_payload()),
            "sources": sources,
            "selected": [o.content_hash() for o in observations],
            "snapshots": trace_encode(tuple(snapshots)),
        }
