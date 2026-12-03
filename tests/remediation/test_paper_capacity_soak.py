"""Bounded synthetic operating evidence, never a provider-session approval."""

import json

import pytest

from tools.paper_capacity_soak import SoakPlan, run_soak


def plan(scenario="normal", cycles=3, checks=10000):
    return SoakPlan(
        scenario=scenario,
        cycles=cycles,
        idle_seconds=0.15,
        stop_budget_seconds=2,
        max_wall_seconds=180,
        max_peak_rss_growth_bytes=128 * 1024 * 1024,
        supervision_checks=checks,
    )


def test_captured_soak_conserves_duplicates_and_records_stop_latency(tmp_path):
    report = run_soak(plan(), tmp_path / "normal")
    assert report["status"] == "PASS", report
    assert report["evidence_class"] == "SYNTHETIC_ENGINEERING"
    assert report["completed_cycles"] == 3
    assert report["duplicate_effects"] == 0
    assert report["fills"] > 0
    assert report["idle_journals_unchanged"]
    assert report["stop"]["committed"]
    assert report["stop"]["cancellation_confirmed"]
    assert report["stop"]["request_to_cancellation_seconds"] < 2
    assert report["account_reconstruction"] == "READ_ONLY_COMPLETE"
    assert report["used_account_reopen_refused"]
    assert not report["operating_lane_qualified"]
    saved = json.loads((tmp_path / "normal" / "report.json").read_text())
    assert saved == report
    assert not list((tmp_path / "normal").rglob("*.key"))


def test_monitor_capacity_refuses_without_account_reset(tmp_path):
    report = run_soak(plan("monitor_capacity", cycles=50, checks=40), tmp_path / "monitor")
    assert report["status"] == "PASS", report
    assert report["terminal_reason"] == "CAPACITY"
    assert report["account_reconstruction"] == "REFUSED_INCOMPLETE"
    assert report["used_account_reopen_refused"]
    assert report["financial_state_unchanged"]


def test_actual_risk_record_capacity_is_exercised_without_raising_caps(tmp_path):
    report = run_soak(plan("risk_capacity", cycles=260, checks=100000), tmp_path / "risk")
    assert report["status"] == "PASS", report
    assert report["capacity_refusal"]
    assert report["journals"]["risk"]["records"] == report["journals"]["risk"]["max_records"]
    assert report["account_reconstruction"] == "REFUSED_INCOMPLETE"
    assert report["financial_state_unchanged"]
    assert report["used_account_reopen_refused"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("cycles", True),
        ("cycles", 0),
        ("idle_seconds", float("nan")),
        ("stop_budget_seconds", 0),
        ("max_wall_seconds", -1),
        ("supervision_checks", True),
        ("scenario", "live"),
        ("max_peak_rss_growth_bytes", 0),
    ],
)
def test_invalid_soak_bounds_refuse_before_creating_evidence(tmp_path, field, value):
    from dataclasses import asdict

    args = {**asdict(plan()), field: value}
    with pytest.raises(ValueError):
        run_soak(SoakPlan(**args), tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


def test_existing_output_is_not_reset(tmp_path):
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "report.json"
    sentinel.write_text("preserve")
    with pytest.raises(FileExistsError):
        run_soak(plan(), output)
    assert sentinel.read_text() == "preserve"


def test_stop_budget_failure_cannot_be_reported_as_confirmed_success(tmp_path):
    from dataclasses import replace

    report = run_soak(replace(plan(), stop_budget_seconds=0.000001), tmp_path / "late-stop")
    assert report["status"] == "FAIL"
    assert not report["stop"]["within_budget"]
    assert not report["stop"]["cancellation_confirmed"]
    assert not report["operating_lane_qualified"]


def test_entire_wall_budget_is_enforced_and_failure_report_retained(tmp_path):
    from dataclasses import replace

    report = run_soak(replace(plan(), max_wall_seconds=0.000001), tmp_path / "late-run")
    assert report["status"] == "FAIL"
    assert report["final_budget_failure"]
    assert json.loads((tmp_path / "late-run" / "report.json").read_text())["status"] == "FAIL"


def test_unexpected_inspection_error_is_not_a_successful_capacity_refusal(tmp_path, monkeypatch):
    from tools.paper_capacity_soak import _SyntheticSession

    def broken(*_):
        raise TypeError("synthetic unexpected inspector defect")

    monkeypatch.setattr(_SyntheticSession, "inspect", broken)
    report = run_soak(plan("monitor_capacity", cycles=50, checks=40), tmp_path / "broken")
    assert report["status"] == "FAIL"
    assert report["error"]["type"] == "TypeError"
