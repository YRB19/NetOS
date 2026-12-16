"""Read-only discovery cannot manufacture execution inputs or operator authority."""

import base64
import json
from pathlib import Path

import pytest

from data.live.capture import FrameCaptureWriter
from tests.remediation.test_paper_feed_recovery import frame
from tools.paper_rehearsal_readiness import inspect_capture, main, prepare_report, write_report

KEY = "NSE_EQ|INE002A01018"


def inspect(path):
    return inspect_capture(path, instrument_key=KEY, instrument_id="RELIANCE")


def planning(tmp_path):
    root = Path(__file__).resolve().parents[2]
    (tmp_path / "docs").mkdir()
    for name in (
        "operator-paper-session-proposal.json",
        "operator-paper-session-inputs.example.json",
    ):
        (tmp_path / "docs" / name).write_bytes((root / "docs" / name).read_bytes())
    return tmp_path


def test_missing_capture_is_blocked_and_never_created(tmp_path):
    path = tmp_path / "missing.ndjson"
    result = inspect(path)
    assert not path.exists()
    assert not result["capture_qualified"] and not result["execution_allowed"]
    assert result["blocking_reasons"] == ["CAPTURE_INSPECTION_FAILED", "FileNotFoundError"]


def test_verified_chain_does_not_imply_mapper_or_source_qualification(tmp_path):
    path = tmp_path / "captured.ndjson"
    FrameCaptureWriter(path).write_frame(frame())  # JSON is not valid Upstox protobuf.
    before = path.read_bytes()
    result = inspect(path)
    assert result["raw_chain_verified"]
    assert result["frames"] == 1 and result["quotes"] == 0
    assert not result["capture_qualified"] and not result["execution_allowed"]
    assert "MAPPING_REJECTIONS_PRESENT" in result["blocking_reasons"]
    assert path.read_bytes() == before


def test_broken_chain_does_not_reach_mapping(tmp_path):
    path = tmp_path / "tampered.ndjson"
    FrameCaptureWriter(path).write_frame(frame())
    row = json.loads(path.read_text())
    row["hash"] = "0" * 64
    path.write_text(json.dumps(row) + "\n")
    result = inspect(path)
    assert result["blocking_reasons"] == ["CAPTURE_INSPECTION_FAILED", "ValueError"]
    assert "quotes" not in result


@pytest.mark.parametrize("bad", ["raw_hex", "duplicate_sequence", "backward_time"])
def test_legacy_raw_mismatch_and_reordered_records_deny(tmp_path, bad):
    path = tmp_path / "legacy.ndjson"
    row = {
        "received_at": "2026-12-04T09:50:00+00:00",
        "frame_number": 1,
        "raw_payload_base64": base64.b64encode(b"frame").decode(),
        "raw_payload_hex": b"frame".hex(),
        "decoded": {},
    }
    rows = [row]
    if bad == "raw_hex":
        row["raw_payload_hex"] = "00"
    elif bad == "duplicate_sequence":
        rows.append(dict(row))
    else:
        rows.append(row | {"frame_number": 2, "received_at": "2026-12-04T09:49:00+00:00"})
    path.write_text("\n".join(json.dumps(r) for r in rows))
    result = inspect(path)
    assert result["blocking_reasons"][0] == "CAPTURE_INSPECTION_FAILED"
    if bad != "raw_hex":
        assert result["inspection_error_code"] == "PROBE_SEQUENCE_OR_TIME_REGRESSION"


def test_legacy_decoded_summary_is_ignored_not_an_executable_quote(tmp_path):
    path = tmp_path / "legacy.ndjson"
    row = {
        "received_at": "2026-12-04T09:50:00+00:00",
        "frame_number": 1,
        "raw_payload_base64": base64.b64encode(b"frame").decode(),
        "raw_payload_hex": b"frame".hex(),
        "decoded": {"session": "REGULAR", "book_time": "invented"},
    }
    path.write_text(json.dumps(row) + "\n")
    result = inspect(path)
    assert not result["raw_chain_verified"]
    assert result["quotes"] == 0
    assert "UNCHAINED_LEGACY_RECORDING" in result["blocking_reasons"]


def test_symlink_capture_and_large_file_are_refused(tmp_path, monkeypatch):
    from tools import paper_rehearsal_readiness as tool

    actual = tmp_path / "actual"
    actual.write_text("do not read me")
    link = tmp_path / "alias"
    link.symlink_to(actual)
    assert inspect(link)["blocking_reasons"] == ["CAPTURE_INSPECTION_FAILED", "ValueError"]
    monkeypatch.setattr(tool, "MAX_BYTES", 2)
    assert inspect(actual)["blocking_reasons"] == ["CAPTURE_INSPECTION_FAILED", "ValueError"]


@pytest.mark.parametrize("worksheet_capital", [None, "10000"])
def test_report_preserves_known_capital_without_approving_proposed_settings(
    tmp_path, worksheet_capital
):
    root = planning(tmp_path)
    worksheet = root / "docs/operator-paper-session-inputs.example.json"
    inputs = json.loads(worksheet.read_text())
    inputs["approved_inputs"]["initial_virtual_cash_INR"] = worksheet_capital
    # This regression isolates capital selection with risk still unknown. The
    # live planning worksheet can later contain separately approved components.
    inputs["approved_inputs"]["risk_configuration"] = None
    worksheet.write_text(json.dumps(inputs))
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    report = prepare_report(root, instrument_key=KEY, instrument_id="RELIANCE", capture_paths=[])
    assert report["confirmed_owner_choices"]["initial_virtual_cash_INR"] == "10000"
    selected = report["confirmed_owner_choices"]["paper_settings"]
    assert selected["maximum_position_notional_INR"] == "5000"
    assert set(selected).isdisjoint(report["proposed_NOT_APPROVED"])
    assert "approved_inputs.initial_virtual_cash_INR" not in report["missing_operator_inputs"]
    assert "approved_inputs.risk_configuration" in report["missing_operator_inputs"]
    assert not report["actual_operator_preflight_performed"] and not report["actual_feed_qualified"]
    assert not report["execution_allowed"] and not report["actual_session_started"]
    assert before == {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_cli_writes_blocked_report_exclusively_without_provisioning(tmp_path):
    root = planning(tmp_path)
    out = tmp_path / "report.json"
    args = [
        "--project-root",
        str(root),
        "--instrument-key",
        KEY,
        "--instrument-id",
        "RELIANCE",
        "--output",
        str(out),
    ]
    assert main(args) == 2
    report = json.loads(out.read_text())
    assert report["credentials_read"] is False and report["network_requests"] == 0
    assert all(not r["provisioned_by_diagnostic"] for r in report["candidate_roots"].values())
    with pytest.raises(FileExistsError):
        main(args)
    with pytest.raises(ValueError):
        write_report(report | {"execution_allowed": True}, tmp_path / "false-pass.json")
    assert not (tmp_path / "false-pass.json").exists()


def confirmation(root):
    source = Path(__file__).resolve().parents[2] / "docs/private-data-use-confirmation.json"
    target = root / "docs/private-data-use-confirmation.json"
    target.write_bytes(source.read_bytes())
    return target


def test_owner_permission_clears_only_its_status_and_never_qualifies_a_capture(tmp_path):
    root = planning(tmp_path)
    record = confirmation(root)
    path = root / "capture.ndjson"
    FrameCaptureWriter(path).write_frame(frame())
    before = {p: p.read_bytes() for p in (record, path)}
    r = prepare_report(root, instrument_key=KEY, instrument_id="RELIANCE", capture_paths=[path])
    assert r["provider_data_permission"]["status"] == "OWNER_CONFIRMED"
    assert r["provider_data_permission"]["document_reviewed"] is False
    reasons = r["captures"][0]["blocking_reasons"]
    assert "PROVIDER_PERMISSION_UNVERIFIED" not in reasons
    assert "SOURCE_BOOK_TIME_UNQUALIFIED" in reasons
    assert "FINALIZED_MINUTE_CAPTURE_UNQUALIFIED" in reasons
    assert not r["actual_feed_qualified"] and not r["execution_allowed"]
    assert not r["captures"][0]["capture_qualified"] and not r["actual_session_started"]
    assert all(p.read_bytes() == data for p, data in before.items())


def test_absent_owner_confirmation_remains_unknown(tmp_path):
    root = planning(tmp_path)
    r = prepare_report(root, instrument_key=KEY, instrument_id="RELIANCE", capture_paths=[])
    assert r["provider_data_permission"]["status"] == "UNKNOWN"


@pytest.mark.parametrize(
    "over",
    [
        {"execution_allowed": True},
        {"document_reviewed": True},
        {"provider": "OTHER"},
        {"scope": ["LIVE_TRADING"]},
        {"confirmed_on": "not-a-date"},
        {"basis": "TOKEN_WORKED"},
    ],
)
def test_malformed_or_expanded_owner_confirmation_is_refused(tmp_path, over):
    root = planning(tmp_path)
    path = confirmation(root)
    path.write_text(json.dumps(json.loads(path.read_text()) | over))
    with pytest.raises(ValueError):
        prepare_report(root, instrument_key=KEY, instrument_id="RELIANCE", capture_paths=[])


def test_owner_confirmation_symlink_is_refused(tmp_path):
    root = planning(tmp_path)
    path = confirmation(root)
    actual = path.rename(root / "real-confirmation.json")
    path.symlink_to(actual)
    with pytest.raises(ValueError):
        prepare_report(root, instrument_key=KEY, instrument_id="RELIANCE", capture_paths=[])


def test_owner_confirmation_changed_during_capture_inspection_is_refused(tmp_path, monkeypatch):
    from tools import paper_rehearsal_readiness as tool

    root = planning(tmp_path)
    path = confirmation(root)
    original = tool.inspect_capture

    def changed(*args, **kwargs):
        value = json.loads(path.read_text())
        path.write_text(json.dumps(value | {"execution_allowed": True}))
        return original(*args, **kwargs)

    monkeypatch.setattr(tool, "inspect_capture", changed)
    with pytest.raises(ValueError, match="confirmation changed"):
        prepare_report(
            root, instrument_key=KEY, instrument_id="RELIANCE", capture_paths=[root / "absent"]
        )
