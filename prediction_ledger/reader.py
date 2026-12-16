"""READ-ONLY ledger access and chain verification. Safe for the independent evaluator to import."""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from markets.lane import MarketLane
from prediction_ledger.models import PredictionEventType, PredictionRecord, PredictionStatus
from prediction_ledger.validation import validate_prediction_event
from shared.time.attestation import Commitment
from shared.versioning.content_hash import hash_json_stable

GENESIS = "0" * 64


class LedgerReadError(Exception):
    pass


def line_hash(prev: str, body: dict) -> str:
    return hash_json_stable({"prev": prev, "body": body})


@dataclass(frozen=True)
class LedgerVerification:
    ok: bool
    count: int
    head_hash: str
    errors: tuple[str, ...] = ()


def verify_ledger(path: Path | str) -> LedgerVerification:
    p = Path(path)
    if not p.exists():
        return LedgerVerification(True, 0, GENESIS)
    return _verify_text(p.read_text(encoding="utf-8"))


def _verify_text(text: str) -> LedgerVerification:
    prev, n, errs = GENESIS, 0, []
    known: dict[str, PredictionRecord] = {}
    invalidated: set[str] = set()
    late_rejected: set[str] = set()
    last_recorded_at: datetime | None = None
    for i, raw in enumerate(text.splitlines()):
        try:
            rec = json.loads(raw)
            if rec["prev"] != prev:
                errs.append(f"line {i}: chain break")
            if rec["body"]["seq"] != n:
                errs.append(f"line {i}: sequence gap")
            if line_hash(rec["prev"], rec["body"]) != rec["hash"]:
                errs.append(f"line {i}: hash mismatch")
            body = rec["body"]
            last_recorded_at, prediction = validate_prediction_event(
                body, known, invalidated, late_rejected, last_recorded_at
            )
            if prediction is not None:
                if (
                    prediction.prediction_id in known
                    and prediction.lane is not known[prediction.prediction_id].lane
                ):
                    raise ValueError("prediction lane changed")
                known[prediction.prediction_id] = prediction
                if body["event"] == PredictionEventType.REJECTED_LATE.value:
                    late_rejected.add(prediction.prediction_id)
            else:
                invalidated.add(body["prediction_id"])
            prev = rec["hash"]
        except Exception as e:  # noqa: BLE001
            errs.append(f"line {i}: invalid ({type(e).__name__}: {e})")
            break
        n += 1
    return LedgerVerification(not errs, n, prev, tuple(errs))


@dataclass(frozen=True)
class PredictionView:
    record: PredictionRecord  # effective (latest pre-valid_from correction)
    original: PredictionRecord
    corrections: int
    invalidated: bool
    late_rejected: bool
    invalidation_reason: str = ""
    event_hash: str = ""
    original_event_hash: str = ""

    def commitment(self) -> Commitment:
        return Commitment(
            "prediction-event-v1",
            self.record.lane.value,
            self.record.prediction_id,
            self.event_hash,
        )

    def original_commitment(self) -> Commitment:
        return Commitment(
            "prediction-event-v1",
            self.original.lane.value,
            self.original.prediction_id,
            self.original_event_hash,
        )

    @property
    def scoreable(self) -> bool:
        return (
            self.record.status is PredictionStatus.ISSUED
            and not self.invalidated
            and not self.late_rejected
        )


class LedgerReader:
    def __init__(self, root: Path | str, lane: MarketLane):
        self.lane = lane
        self.path = Path(root) / lane.value / "predictions.jsonl"
        # Verify and expose the same snapshot. Re-reading a file after verification
        # could otherwise attach an anchored hash to an unverified replacement body.
        text = self.path.read_text(encoding="utf-8") if self.path.exists() else ""
        rep = _verify_text(text)
        if not rep.ok:
            raise LedgerReadError(f"ledger failed verification: {rep.errors}")
        self.head_hash, self.event_count = rep.head_hash, rep.count
        self._views: dict[str, dict] = {}
        if text:
            for raw in text.splitlines():
                entry = json.loads(raw)
                b = entry["body"]
                ev = b["event"]
                if ev in (
                    PredictionEventType.RECORDED.value,
                    PredictionEventType.REJECTED_LATE.value,
                ):
                    r = PredictionRecord.from_dict(b["record"])
                    self._views[r.prediction_id] = {
                        "orig": r,
                        "eff": r,
                        "n": 0,
                        "inv": False,
                        "late": ev == PredictionEventType.REJECTED_LATE.value,
                        "why": "",
                        "orig_hash": entry["hash"],
                        "eff_hash": entry["hash"],
                    }
                elif ev == PredictionEventType.CORRECTED.value:
                    r = PredictionRecord.from_dict(b["record"])
                    v = self._views[r.prediction_id]
                    v["eff"], v["n"] = r, v["n"] + 1
                    v["eff_hash"] = entry["hash"]
                elif ev == PredictionEventType.INVALIDATED.value:
                    v = self._views[b["prediction_id"]]
                    v["inv"], v["why"] = True, b["reason"]

    def views(self) -> tuple[PredictionView, ...]:
        return tuple(
            PredictionView(
                PredictionRecord.from_dict(copy.deepcopy(v["eff"].to_dict())),
                PredictionRecord.from_dict(copy.deepcopy(v["orig"].to_dict())),
                v["n"],
                v["inv"],
                v["late"],
                v["why"],
                v["eff_hash"],
                v["orig_hash"],
            )
            for v in self._views.values()
        )
