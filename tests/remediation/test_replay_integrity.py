"""F12: exercise availability through the execution harness, not only replay helpers."""

from dataclasses import replace
from datetime import timedelta

from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    PointInTimeReplay,
    VersionedObservation,
)
from research.harness.failures import FailureCategory
from tests.unit._pipeline_helpers import (
    TEST_START,
    JournaledHarness,
    config,
    pipeline,
    tier2,
    universe,
    weekly_bars,
)


def ledger(data, delay=timedelta(0)):
    return AvailabilityLedger(
        [
            VersionedObservation(
                m, available_at=m.timestamp + delay, basis=AvailabilityBasis.SYNTHETIC_DECLARED
            )
            for m in data
        ]
    )


def execute(data, availability=None):
    strategy, builder = tier2()
    return JournaledHarness(availability=availability).run(
        config(), strategy, data, [universe()], pipeline(builder)
    )


def test_unavailable_observations_cannot_create_orders_marks_or_cycles():
    data = weekly_bars()
    delayed = ledger(data, timedelta(days=2000))
    result = execute(data, delayed)
    assert result.summary["orders_submitted"] == 0
    assert result.broker_fills == ()
    assert result.run.equity_curve == ()
    assert result.run.failure.category is FailureCategory.MISSING_DATA
    assert (
        PointInTimeReplay(delayed).decision_timestamps(TEST_START, TEST_START + timedelta(days=150))
        == []
    )


def test_availability_identity_and_report_reach_public_execution_path():
    data = weekly_bars()
    original = execute(data, ledger(data))
    delayed = execute(data, ledger(data, timedelta(seconds=1)))
    assert original.run.succeeded, original.run.failure
    assert original.run.data_snapshot_version != delayed.run.data_snapshot_version
    assert original.run.run_id != delayed.run.run_id
    assert original.run.comparison_fingerprint != delayed.run.comparison_fingerprint
    report = original.run.contamination_report["point_in_time"]
    assert report["status"] == "SYNTHETIC"
    assert report["fingerprint"] == ledger(data).fingerprint()
    assert not report["clean_point_in_time_claim"]


def test_late_poisoned_revisions_cannot_change_features_fills_or_marks():
    data = weekly_bars()
    poisoned = [
        replace(m, open=m.open * 2, high=m.high * 2, low=m.low * 2, close=m.close * 2) for m in data
    ]
    observations = ledger(data).observations + [
        VersionedObservation(
            m,
            revision=1,
            available_at=TEST_START + timedelta(days=2000),
            basis=AvailabilityBasis.SYNTHETIC_DECLARED,
        )
        for m in poisoned
    ]
    clean = execute(data, ledger(data))
    changed = execute(poisoned, AvailabilityLedger(observations))
    assert changed.run.succeeded, changed.run.failure
    assert changed.run.equity_curve == clean.run.equity_curve
    assert changed.run.final_positions == clean.run.final_positions
    fields = ("instrument_id", "quantity", "fill_price", "fill_timestamp")

    def economics(result):
        return [tuple(t[k] for k in fields) for t in result.run.trades]

    assert economics(changed) == economics(clean)
    assert changed.run.data_snapshot_version != clean.run.data_snapshot_version


def test_no_ledger_retains_legacy_execution_and_discloses_limit():
    result = execute(weekly_bars())
    assert result.run.succeeded, result.run.failure
    report = result.run.contamination_report["point_in_time"]
    assert report["status"] == "UNVERIFIABLE"
    assert not report["clean_point_in_time_claim"]
