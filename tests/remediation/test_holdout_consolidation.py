"""Both holdout APIs must enforce one durable exposure history at public boundaries."""

import json
import multiprocessing
import threading
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import timedelta

import pytest

from markets.lane import MarketLane
from research.confirmatory.protocol import (
    ConfirmatoryHoldoutRegistry,
    ConfirmatoryProtocolError,
    ConfirmatoryProtocolRegistry,
)
from research.protocol.protocol import HoldoutReusePolicy
from research.trials.holdout import HoldoutRegistry, HoldoutReuseError, HoldoutStatus
from tests.slice13.helpers import T0
from tests.slice13.test_confirmatory_external import proto
from tests.unit.test_slice9_closure import Ctx

IN, US = MarketLane.IN_EQUITIES, MarketLane.US_EQUITIES
END = T0 + timedelta(days=30)


def expose(root, holdout_id="trial", *, lane=IN, start=T0, end=END, reject=False):
    return HoldoutRegistry(root, clock=lambda: T0).expose(
        holdout_id=holdout_id,
        protocol_id="p",
        protocol_hash="hash",
        run_id=holdout_id,
        mode="CONFIRMATORY",
        policy=(
            HoldoutReusePolicy.REJECT
            if reject
            else HoldoutReusePolicy.DOWNGRADE_TO_NON_CONFIRMATORY
        ),
        lane=lane,
        start=start,
        end=end,
    )


def legacy_row(holdout_id="old", number=1):
    return {
        "holdout_id": holdout_id,
        "exposure_number": number,
        "protocol_id": "original",
        "protocol_hash": None,
        "run_id": "old-run",
        "mode": "EXPLORATORY",
        "status_at_exposure": "UNTOUCHED" if number == 1 else "REUSED_NON_CONFIRMATORY",
        "recorded_at": T0.isoformat(),
    }


def write_old_trial(root, rows):
    path = root / "holdouts" / "old.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def write_old_lane(root):
    path = root / IN.value / "holdouts.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "old-window": {
                    "start": T0.isoformat(),
                    "end": END.isoformat(),
                    "exposed": True,
                    "why": "inspected before migration",
                },
            }
        )
    )
    return path


def test_trial_exposure_blocks_lane_freeze_even_without_optional_guard(tmp_path):
    expose(tmp_path)
    with pytest.raises(ConfirmatoryProtocolError, match="[Ee][Xx][Pp][Oo][Ss][Ee][Dd]"):
        ConfirmatoryProtocolRegistry(tmp_path, IN).freeze(
            proto(lane=IN, start=T0), T0 - timedelta(days=1)
        )
    # The same window in a different market is still untouched.
    ConfirmatoryProtocolRegistry(tmp_path, US).freeze(
        proto(lane=US, start=T0), T0 - timedelta(days=1)
    )


def test_lane_exposure_rejects_trial_under_different_id_and_dataset(tmp_path):
    registry = ConfirmatoryHoldoutRegistry(tmp_path, IN)
    registry.declare("inspected-dataset-v1", T0, END)
    registry.mark_exposed("inspected-dataset-v1", "model selection")
    with pytest.raises(HoldoutReuseError):
        expose(tmp_path, "different-dataset-v2", reject=True)
    assert not HoldoutRegistry(tmp_path).exposures("different-dataset-v2")
    assert expose(tmp_path, "different-dataset-v2") is HoldoutStatus.REUSED_NON_CONFIRMATORY
    assert expose(tmp_path, "us-dataset", lane=US, reject=True) is HoldoutStatus.UNTOUCHED


def test_overlap_reuse_includes_closed_endpoints(tmp_path):
    expose(tmp_path)
    with pytest.raises(HoldoutReuseError):
        expose(tmp_path, "touching", start=END, end=END + timedelta(days=1), reject=True)
    assert (
        expose(
            tmp_path,
            "later",
            start=END + timedelta(seconds=1),
            end=END + timedelta(days=1),
            reject=True,
        )
        is HoldoutStatus.UNTOUCHED
    )


def test_scoped_trial_identity_cannot_be_moved_to_fresh_dates_or_lane(tmp_path):
    expose(tmp_path)
    for kw in ({"start": T0 + timedelta(days=1)}, {"lane": US}):
        with pytest.raises(ValueError, match="scope"):
            expose(tmp_path, **kw)
    assert len(HoldoutRegistry(tmp_path).exposures("trial")) == 1


def test_guard_from_another_root_or_lane_cannot_hide_exposure(tmp_path):
    registry = ConfirmatoryProtocolRegistry(tmp_path, IN)
    for guard in (
        ConfirmatoryHoldoutRegistry(tmp_path / "empty", IN),
        ConfirmatoryHoldoutRegistry(tmp_path, US),
    ):
        with pytest.raises(ConfirmatoryProtocolError, match="root|lane"):
            registry.freeze(proto(lane=IN, start=T0), T0 - timedelta(days=1), guard)


def test_both_legacy_formats_migrate_without_rewriting_history(tmp_path):
    old_trial = write_old_trial(tmp_path, [legacy_row()])
    old_lane = write_old_lane(tmp_path)
    originals = {p: p.read_bytes() for p in (old_trial, old_lane)}
    for _ in range(2):
        trials = HoldoutRegistry(tmp_path)
        assert trials.exposures("old") == [legacy_row()]
        restored = ConfirmatoryHoldoutRegistry(tmp_path, IN)
        assert restored.data["old-window"]["why"] == "inspected before migration"
        assert restored.overlaps_exposed(T0, END)
        assert restored.path == trials.path
    assert {p: p.read_bytes() for p in originals} == originals


def test_unknown_legacy_scope_blocks_both_lanes_and_cannot_be_rebound(tmp_path):
    write_old_trial(tmp_path, [legacy_row()])
    for lane in (IN, US):
        assert ConfirmatoryHoldoutRegistry(tmp_path, lane).overlaps_exposed(T0, END)
        with pytest.raises(HoldoutReuseError):
            expose(tmp_path, "fresh-looking", lane=lane, reject=True)
    # Supplying new scope never erases the unresolved old exposure.
    expose(tmp_path, "old")
    far_future = END + timedelta(days=365)
    assert ConfirmatoryHoldoutRegistry(tmp_path, US).overlaps_exposed(
        far_future, far_future + timedelta(days=1)
    )


def test_late_legacy_append_is_seen_by_existing_handle(tmp_path):
    path = write_old_trial(tmp_path, [legacy_row()])
    registry = HoldoutRegistry(tmp_path)
    assert len(registry.exposures("old")) == 1
    with path.open("a") as stream:
        stream.write(json.dumps(legacy_row(number=2)) + "\n")
    assert len(registry.exposures("old")) == 2
    assert len(HoldoutRegistry(tmp_path).exposures("old")) == 2


@pytest.mark.parametrize("kind", ["truncated", "renumbered", "wrong-id", "invalid-json"])
def test_invalid_legacy_history_fails_closed(tmp_path, kind):
    path = write_old_trial(tmp_path, [legacy_row(), legacy_row(number=2)])
    ConfirmatoryHoldoutRegistry(tmp_path, IN).overlaps_exposed(T0, END)
    if kind == "truncated":
        path.write_text(json.dumps(legacy_row()) + "\n")
    elif kind == "invalid-json":
        path.write_text('{"partial":')
    else:
        row = legacy_row()
        row["exposure_number" if kind == "renumbered" else "holdout_id"] = 7
        path.write_text(json.dumps(row) + "\n")
    with pytest.raises(ConfirmatoryProtocolError):
        ConfirmatoryHoldoutRegistry(tmp_path, US).overlaps_exposed(T0, END)


def test_legacy_window_cannot_be_unexposed_after_migration(tmp_path):
    path = write_old_lane(tmp_path)
    registry = ConfirmatoryHoldoutRegistry(tmp_path, IN)
    assert registry.overlaps_exposed(T0, END)
    data = json.loads(path.read_text())
    data["old-window"]["exposed"] = False
    path.write_text(json.dumps(data))
    with pytest.raises(ConfirmatoryProtocolError):
        registry.overlaps_exposed(T0, END)


def test_corrupt_canonical_store_is_not_replaced_with_empty_history(tmp_path):
    registry = ConfirmatoryHoldoutRegistry(tmp_path, IN)
    registry.declare("h", T0, END)
    registry.path.write_text('{"schema":"unrecognized"}')
    with pytest.raises(ConfirmatoryProtocolError):
        ConfirmatoryProtocolRegistry(tmp_path, IN).freeze(
            proto(lane=IN, start=T0), T0 - timedelta(days=1)
        )
    assert registry.path.read_text() == '{"schema":"unrecognized"}'


def test_public_evaluation_rejects_overlap_before_harness_runs(tmp_path):
    ctx = Ctx(tmp_path)
    ctx.register()
    registry = ConfirmatoryHoldoutRegistry(tmp_path, IN)
    registry.declare("other-project-id", ctx.cfg.split.test_start, ctx.cfg.split.test_end)
    registry.mark_exposed("other-project-id", "inspected before evaluation")
    calls = []
    out = ctx.run(svc=ctx.service(harness_factory=lambda av: calls.append(av)))
    assert out.status == "REJECTED_PREFLIGHT"
    assert not calls


def test_public_evaluation_exposure_visible_to_other_api_after_restart(tmp_path):
    ctx = Ctx(tmp_path)
    ctx.register()
    assert ctx.run().status == "COMPLETED"
    assert ConfirmatoryHoldoutRegistry(tmp_path, IN).overlaps_exposed(
        ctx.cfg.split.test_start, ctx.cfg.split.test_end
    )
    assert not ConfirmatoryHoldoutRegistry(tmp_path, US).overlaps_exposed(
        ctx.cfg.split.test_start, ctx.cfg.split.test_end
    )


def competing_exposure(root, name):
    try:
        return expose(root, name, reject=True).value
    except HoldoutReuseError:
        return "REJECTED"


def test_concurrent_processes_cannot_both_claim_untouched(tmp_path):
    with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("spawn")) as pool:
        futures = [pool.submit(competing_exposure, tmp_path, f"trial-{n}") for n in range(2)]
        assert sorted(f.result(timeout=30) for f in futures) == ["REJECTED", "UNTOUCHED"]
    assert sum(len(HoldoutRegistry(tmp_path).exposures(f"trial-{n}")) for n in range(2)) == 1


def test_freeze_holds_exposure_lock_through_protocol_persistence(tmp_path, monkeypatch):
    import research.confirmatory.protocol as protocol_module

    writing, release, exposing = threading.Event(), threading.Event(), threading.Event()
    original = protocol_module.write_json_atomic

    def paused_write(path, value):
        writing.set()
        assert release.wait(5)
        original(path, value)

    def concurrent_expose():
        exposing.set()
        return expose(tmp_path, reject=True)

    monkeypatch.setattr(protocol_module, "write_json_atomic", paused_write)
    with ThreadPoolExecutor(2) as pool:
        frozen = pool.submit(
            ConfirmatoryProtocolRegistry(tmp_path, IN).freeze,
            proto(lane=IN, start=T0),
            T0 - timedelta(days=1),
        )
        assert writing.wait(5)
        exposed = pool.submit(concurrent_expose)
        assert exposing.wait(5)
        try:
            assert not exposed.done()
        finally:
            release.set()
        assert frozen.result(timeout=5)
        assert exposed.result(timeout=5) is HoldoutStatus.UNTOUCHED


def test_read_only_legacy_history_does_not_create_migration_files(tmp_path):
    write_old_trial(tmp_path, [legacy_row()])
    before = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert HoldoutRegistry(tmp_path).exposures("old") == [legacy_row()]
    after = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert after == before


def test_evidence_verifier_reports_corrupt_store_without_writing(tmp_path):
    ctx = Ctx(tmp_path)
    ctx.register()
    outcome = ctx.run()
    path = HoldoutRegistry(tmp_path).path
    path.write_text("broken JSON")
    result = outcome.evidence.verify(ctx.protocol)
    assert not result["ok"]
    assert any("HOLDOUT_STORE_NOT_VERIFIED" in p for p in result["problems"])
    assert path.read_text() == "broken JSON"


def test_failed_migration_leaves_canonical_and_legacy_bytes_unchanged(tmp_path, monkeypatch):
    path = write_old_lane(tmp_path)
    before = path.read_bytes()

    def fail_replace(*args):
        raise OSError("injected replacement failure")

    monkeypatch.setattr("os.replace", fail_replace)
    with pytest.raises(OSError):
        ConfirmatoryHoldoutRegistry(tmp_path, IN)
    assert path.read_bytes() == before
    assert not HoldoutRegistry(tmp_path).path.exists()
    # The original exposure remains visible to a read-only reader after the failed write.
    assert HoldoutRegistry(tmp_path).status("old-window") is HoldoutStatus.REUSED_NON_CONFIRMATORY
