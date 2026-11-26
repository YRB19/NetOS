"""F10: corrections cannot alter frozen evaluation identity or evade chronology."""

import json
from dataclasses import replace
from datetime import timedelta

import pytest

from markets.lane import MarketLane
from observability.prediction_ledger.ledger import LedgerError, PredictionLedger
from prediction_ledger.models import Direction
from prediction_ledger.reader import LedgerReader, line_hash, verify_ledger
from tests.slice13.helpers import T0, pred

LANE = MarketLane.US_EQUITIES
REC = T0 + timedelta(seconds=10)


def test_correction_cannot_contain_future_creation_and_inputs(tmp_path):
    ledger = PredictionLedger(tmp_path, LANE)
    original = pred()
    ledger.record(original, REC)
    bad = replace(
        original, created_at=T0 + timedelta(hours=2), input_available_at=T0 + timedelta(hours=2)
    )
    with pytest.raises(LedgerError):
        ledger.correct(bad, REC + timedelta(seconds=1), "inconsistent correction")
    assert verify_ledger(ledger.path).count == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"valid_from": T0 + timedelta(seconds=30)},
        {"valid_from": T0 + timedelta(minutes=2)},
        {"valid_until": T0 + timedelta(hours=2)},
        {"instrument_id": "BBB"},
        {"benchmark_instrument_id": "BBB"},
        {"forecast_target": "OTHER_TARGET"},
        {"outcome_definition": {"price_field": "open"}},
        {"protocol_id": "other-protocol"},
        {"config_hash": "different-config"},
    ],
)
def test_correction_cannot_redefine_frozen_identity(tmp_path, changes):
    ledger = PredictionLedger(tmp_path, LANE)
    original = pred()
    ledger.record(original, REC)
    with pytest.raises(LedgerError):
        ledger.correct(replace(original, **changes), REC, "redefine forecast")
    assert verify_ledger(ledger.path).count == 1


def test_recording_order_survives_restart_and_rejects_backdating(tmp_path):
    ledger = PredictionLedger(tmp_path, LANE)
    ledger.record(pred(), REC)
    restored = PredictionLedger(tmp_path, LANE)
    with pytest.raises(LedgerError):
        restored.correct(pred(direction=Direction.DOWN), T0, "backdated")
    with pytest.raises(LedgerError):
        restored.record(pred(pid="p2"), T0)
    with pytest.raises(LedgerError):
        restored.invalidate("p1", T0, "backdated")


def test_invalidated_and_late_forecasts_cannot_be_resurrected(tmp_path):
    ledger = PredictionLedger(tmp_path, LANE)
    ledger.record(pred(), REC)
    ledger.invalidate("p1", REC, "withdrawn")
    restored = PredictionLedger(tmp_path, LANE)
    with pytest.raises(LedgerError):
        restored.correct(pred(direction=Direction.DOWN), REC, "resurrect")


def test_legal_pre_window_correction_preserves_original(tmp_path):
    ledger = PredictionLedger(tmp_path, LANE)
    ledger.record(pred(), REC)
    updated = replace(pred(), created_at=REC + timedelta(seconds=1), direction=Direction.DOWN)
    ledger.correct(updated, REC + timedelta(seconds=2), "correct extraction")
    view = LedgerReader(tmp_path, LANE).views()[0]
    assert view.scoreable
    assert view.original.direction is Direction.UP
    assert view.record.direction is Direction.DOWN
    assert view.corrections == 1


def test_reader_rejects_legacy_semantically_invalid_but_hash_valid_correction(tmp_path):
    ledger = PredictionLedger(tmp_path, LANE)
    ledger.record(pred(), REC)
    first = json.loads(ledger.path.read_text())
    bad = replace(
        pred(), created_at=T0 + timedelta(hours=2), input_available_at=T0 + timedelta(hours=2)
    )
    body = {
        "seq": 1,
        "event": "PREDICTION_CORRECTED",
        "recorded_at": REC.isoformat(),
        "record": bad.to_dict(),
        "reason": "legacy inconsistent correction",
    }
    row = {"prev": first["hash"], "hash": line_hash(first["hash"], body), "body": body}
    with ledger.path.open("a") as stream:
        stream.write(json.dumps(row) + "\n")
    assert not verify_ledger(ledger.path).ok
    with pytest.raises(LedgerError):
        PredictionLedger(tmp_path, LANE)


@pytest.mark.parametrize("operation", ["record", "correct", "invalidate"])
def test_public_operations_reject_naive_recording_times_consistently(tmp_path, operation):
    ledger = PredictionLedger(tmp_path, LANE)
    ledger.record(pred(), REC)
    naive = REC.replace(tzinfo=None)
    with pytest.raises(LedgerError):
        if operation == "record":
            ledger.record(pred(pid="p2"), naive)
        elif operation == "correct":
            ledger.correct(pred(direction=Direction.DOWN), naive, "typo")
        else:
            ledger.invalidate("p1", naive, "withdrawn")
    assert verify_ledger(ledger.path).count == 1


def test_mutating_input_dict_after_recording_cannot_change_frozen_contract(tmp_path):
    ledger = PredictionLedger(tmp_path, LANE)
    original = pred()
    ledger.record(original, REC)
    original.outcome_definition["price_field"] = "open"
    with pytest.raises(LedgerError):
        ledger.correct(original, REC, "mutated contract")
    assert (
        LedgerReader(tmp_path, LANE).views()[0].record.outcome_definition["price_field"] == "close"
    )
