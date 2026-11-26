"""Shared semantic checks for prediction writes and read-only historical verification."""

from __future__ import annotations

from datetime import datetime

from prediction_ledger.models import PredictionEventType, PredictionRecord
from shared.time.clock import is_utc

# These are the contents of a pre-window forecast amendment. All other fields define
# its frozen identity, evaluation contract, configuration or evidence classification.
_AMENDABLE = frozenset(
    {
        "created_at",
        "input_available_at",
        "direction",
        "score",
        "confidence",
        "confidence_semantics",
        "status_reason",
        "feature_snapshot_ids",
        "input_hashes",
        "disclosure_ids",
        "evidence_refs",
        "extra",
    }
)


def validate_prediction_event(
    body: dict,
    known: dict[str, PredictionRecord],
    invalidated: set[str],
    late_rejected: set[str],
    last_recorded_at: datetime | None,
) -> tuple[datetime, PredictionRecord | None]:
    """Validate without mutating history. A valid hash alone cannot prove chronology."""
    at = datetime.fromisoformat(body["recorded_at"])
    if not is_utc(at):
        raise ValueError("recording time must be timezone-aware UTC")
    if last_recorded_at is not None and at < last_recorded_at:
        raise ValueError("recording time precedes the previous committed event")
    event = PredictionEventType(body["event"])
    if event is PredictionEventType.INVALIDATED:
        if body["prediction_id"] not in known:
            raise ValueError("cannot invalidate an unknown prediction")
        if not body["reason"].strip():
            raise ValueError("invalidation requires a reason")
        return at, None

    rec = PredictionRecord.from_dict(body["record"])
    if at < rec.created_at or at < rec.input_available_at:
        raise ValueError("recording time precedes creation or input availability")
    if event in (PredictionEventType.RECORDED, PredictionEventType.REJECTED_LATE):
        if rec.prediction_id in known:
            raise ValueError("duplicate prediction id")
        if (event is PredictionEventType.REJECTED_LATE) != (at > rec.valid_from):
            raise ValueError("recording event disagrees with the forecast freeze boundary")
        return at, rec

    old = known.get(rec.prediction_id)
    if old is None:
        raise ValueError("cannot correct an unknown prediction")
    if rec.prediction_id in invalidated or rec.prediction_id in late_rejected:
        raise ValueError("cannot correct an invalidated or late-rejected prediction")
    if at > old.valid_from:
        raise ValueError("correction after the original freeze boundary")
    if not body["reason"].strip():
        raise ValueError("correction requires a reason")
    previous = old.to_dict()
    changed = sorted(
        k for k, v in rec.to_dict().items() if k not in _AMENDABLE and v != previous[k]
    )
    if changed:
        raise ValueError("correction changes frozen fields: " + ", ".join(changed))
    return at, rec
