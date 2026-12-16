"""Holdout identity and exposure history (Slice 9, ADR-15).

The holdout id is derived ONLY from the underlying dataset identity, universe identity and
test window — never from the protocol — so registering a new protocol cannot make an
already-exposed holdout 'untouched' again. Exposure history is append-only.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from enum import Enum
from pathlib import Path

from markets.lane import MarketLane
from research.protocol.protocol import HoldoutReusePolicy
from research.trials.holdout_store import HoldoutReuseError as HoldoutReuseError
from research.trials.holdout_store import HoldoutStore
from shared.time.clock import ensure_utc, utc_now
from shared.versioning.content_hash import hash_json_stable


class HoldoutStatus(str, Enum):  # noqa: UP042
    UNTOUCHED = "UNTOUCHED"
    REUSED_NON_CONFIRMATORY = "REUSED_NON_CONFIRMATORY"


def holdout_id_for(
    *,
    dataset_id: str,
    dataset_hash: str,
    universe_versions: tuple[str, ...],
    test_start: datetime,
    test_end: datetime,
) -> str:
    return (
        "holdout_"
        + hash_json_stable(
            {
                "dataset_id": dataset_id,
                "dataset_hash": dataset_hash,
                "universe_versions": sorted(universe_versions),
                "test_start": ensure_utc(test_start).isoformat(),
                "test_end": ensure_utc(test_end).isoformat(),
            }
        )[:32]
    )


class HoldoutRegistry:
    def __init__(self, root: Path | str, clock: Callable[[], datetime] = utc_now) -> None:
        self._store = HoldoutStore(root)
        self.path = self._store.path
        self._clock = clock

    def exposures(self, holdout_id: str) -> list[dict]:
        return self._store.exposures(holdout_id)

    def status(self, holdout_id: str) -> HoldoutStatus:
        """Known exposure for this ID; scoped reuse is decided atomically by expose()."""
        return (
            HoldoutStatus.REUSED_NON_CONFIRMATORY
            if self._store.is_exposed(holdout_id)
            else HoldoutStatus.UNTOUCHED
        )

    def expose(
        self,
        *,
        holdout_id: str,
        protocol_id: str,
        protocol_hash: str | None,
        run_id: str | None,
        mode: str,
        policy: HoldoutReusePolicy,
        lane: MarketLane | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> HoldoutStatus:
        """Record an exposure. Any prior exposure (exploratory or confirmatory) means the
        holdout is no longer untouched: REJECT refuses, otherwise the new use is recorded as
        REUSED_NON_CONFIRMATORY. History is never erased. Supply lane/start/end for
        scoped overlap checks; omitted scope remains unresolved and blocks all markets.
        """
        if not isinstance(policy, HoldoutReusePolicy):
            raise ValueError("holdout reuse policy must be explicit")
        rec = {
            "holdout_id": holdout_id,
            "protocol_id": protocol_id,
            "protocol_hash": protocol_hash,
            "run_id": run_id,
            "mode": mode,
            "recorded_at": ensure_utc(self._clock()).isoformat(),
        }
        return HoldoutStatus(
            self._store.expose(
                rec,
                reject=policy is HoldoutReusePolicy.REJECT,
                lane=lane,
                start=start,
                end=end,
            )
        )
