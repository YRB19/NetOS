"""Independent time gates, using an explicitly TEST-ONLY local TSA for crypto tests."""

import hashlib
import json
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta

import pytest

from observability.prediction_ledger.ledger import PredictionLedger
from prediction_ledger.reader import LedgerReader
from research.confirmatory.protocol import (
    ConfirmatoryProtocolError,
    ConfirmatoryProtocolRegistry,
    confirmatory_verdict,
)
from research.protocol.registry import protocol_commitment
from shared.time.attestation import (
    AttestationError,
    Commitment,
    RFC3161Verifier,
    TimestampEvidence,
    verify_commit_time,
)
from tests.remediation._timestamp_authority import TestTimestampAuthority
from tests.slice13 import test_ledger_eval as ledger_fixtures
from tests.slice13.helpers import pred
from tests.slice13.test_confirmatory_external import proto
from tests.unit.test_slice9_closure import Ctx


@pytest.fixture(scope="module")
def authority(tmp_path_factory):
    return TestTimestampAuthority(tmp_path_factory.mktemp("TEST_ONLY_tsa"))


@pytest.fixture
def verifier(authority):
    return RFC3161Verifier(
        authority.ca,
        hashlib.sha256(authority.ca.read_bytes()).hexdigest(),
        frozenset({"1.2.3.4.1"}),
    )


def commitment():
    return Commitment("test-only", "US_EQUITIES", "subject", "a" * 64)


def deadline():
    return datetime.now(UTC) + timedelta(days=1)


def test_valid_signed_receipt_and_accuracy_bound(authority, verifier):
    c = commitment()
    response = authority.respond(verifier.query(c))
    proof = verifier.verify(c, response, deadline())
    assert proof.verified, proof.reason
    assert proof.latest - proof.timestamp == timedelta(
        seconds=1, milliseconds=500, microseconds=100
    )
    assert not verifier.verify(c, response, proof.latest).verified
    assert verifier.verify(c, response, proof.latest + timedelta(microseconds=1)).verified
    assert proof.trust_hash == hashlib.sha256(authority.ca.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "field,value",
    [
        ("content_hash", "b" * 64),
        ("lane", "IN_EQUITIES"),
        ("subject", "other"),
        ("kind", "different-protocol-kind"),
    ],
)
def test_receipt_cannot_be_replayed_for_different_commitment(authority, verifier, field, value):
    c = commitment()
    response = authority.respond(verifier.query(c))
    assert not verifier.verify(replace(c, **{field: value}), response, deadline()).verified


def test_corruption_wrong_pin_and_disallowed_policy_fail(authority, verifier):
    c = commitment()
    response = authority.respond(verifier.query(c))
    assert not verifier.verify(c, response[:-50], deadline()).verified
    wrong_pin = RFC3161Verifier(authority.ca, "0" * 64, frozenset({"1.2.3.4.1"}))
    assert not wrong_pin.verify(c, response, deadline()).verified
    wrong_policy = RFC3161Verifier(authority.ca, verifier.ca_sha256, frozenset({"1.2.3.4.99"}))
    assert not wrong_policy.verify(c, response, deadline()).verified


def test_untrusted_signing_chain_is_rejected(tmp_path, authority, verifier):
    other = TestTimestampAuthority(tmp_path / "other-TEST-ONLY")
    response = other.respond(verifier.query(commitment()))
    assert not verifier.verify(commitment(), response, deadline()).verified


def test_missing_accuracy_fails_closed(authority, verifier):
    original = authority.config.read_text()
    try:
        authority.config.write_text(
            "\n".join(line for line in original.splitlines() if not line.startswith("accuracy="))
        )
        response = authority.respond(verifier.query(commitment()))
    finally:
        authority.config.write_text(original)
    proof = verifier.verify(commitment(), response, deadline())
    assert not proof.verified
    assert "accuracy" in proof.reason


def test_no_verifier_missing_receipt_and_missing_openssl_never_verify(tmp_path, verifier):
    c = commitment()
    assert not verify_commit_time(None, c, deadline()).verified
    evidence = TimestampEvidence(tmp_path, verifier)
    assert not evidence.verify(c, deadline()).verified
    missing = RFC3161Verifier(
        verifier.ca_file,
        verifier.ca_sha256,
        verifier.policy_oids,
        executable="/does-not-exist/openssl",
    )
    assert not missing.verify(c, b"not-a-receipt", deadline()).verified


def test_receipt_reopens_read_only_and_metadata_cannot_forge_proof(tmp_path, authority, verifier):
    c = commitment()
    evidence = TimestampEvidence(tmp_path, verifier)
    response = authority.respond(verifier.query(c))
    evidence.attach(c, response, deadline())
    path = evidence.path_for(c)
    before = path.read_bytes(), path.stat().st_mtime_ns
    assert TimestampEvidence(tmp_path, verifier).verify(c, deadline()).verified
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    doc = json.loads(path.read_text())
    doc["verified"] = True
    doc["timestamp"] = "2000-01-01T00:00:00+00:00"
    doc["response_base64"] = "ZmFrZQ=="
    path.write_text(json.dumps(doc))
    assert not evidence.verify(c, deadline()).verified


def test_invalid_receipt_is_not_attached(tmp_path, verifier):
    evidence = TimestampEvidence(tmp_path, verifier)
    with pytest.raises(AttestationError):
        evidence.attach(commitment(), b"fake", deadline())
    assert not evidence.root.exists()


def test_local_protocol_timestamp_cannot_grant_confirmation(tmp_path):
    ctx = Ctx(tmp_path, historical=True)
    ctx.register()
    outcome = ctx.run()
    assert outcome.status == "COMPLETED"
    assert not outcome.evidence.effective_confirmatory
    assert outcome.report["research_validity_verdict"] != "CONFIRMATORY_CHECKS_PASSED"
    assert not outcome.report["protocol_commit_time"]["verified"]


def test_shadow_confirmation_requires_receipt_even_when_local_freeze_is_early(tmp_path):
    p = proto(start=deadline())
    registry = ConfirmatoryProtocolRegistry(tmp_path, p.lane)
    registry.freeze(p, p.window_start - timedelta(days=10))
    with pytest.raises(ConfirmatoryProtocolError, match="timestamp"):
        registry.check_no_drift(p, p.config_hash)
    assert (
        confirmatory_verdict(p, elapsed_days=100, coverage_ratio=1, scored_n=1000)["verdict"]
        == "UNVERIFIED_COMMIT_TIME"
    )


def test_shadow_receipt_rechecks_after_restart_and_rejects_changed_config(
    tmp_path,
    authority,
    verifier,
):
    evidence = TimestampEvidence(tmp_path, verifier)
    p = proto(start=deadline())
    registry = ConfirmatoryProtocolRegistry(tmp_path, p.lane, time_evidence=evidence)
    registry.freeze(p, p.window_start - timedelta(days=1))
    c = registry.commitment(p)
    evidence.attach(c, authority.respond(verifier.query(c)), p.window_start)
    restored = ConfirmatoryProtocolRegistry(tmp_path, p.lane, time_evidence=evidence)
    restored.check_no_drift(p, p.config_hash)
    assert (
        confirmatory_verdict(
            p,
            elapsed_days=100,
            coverage_ratio=1,
            scored_n=1000,
            registry=restored,
        )["verdict"]
        == "EVALUABLE_AGAINST_PREDECLARED_CRITERIA"
    )
    with pytest.raises(ConfirmatoryProtocolError):
        restored.check_no_drift(replace(p, config_hash="changed"), "changed")


def test_prediction_correction_cannot_borrow_original_receipt(tmp_path, authority, verifier):
    now = datetime.now(UTC)
    r = pred(created=now, valid_from=now + timedelta(hours=1))
    writer = PredictionLedger(tmp_path, r.lane)
    writer.record(r, now)
    reader = LedgerReader(tmp_path, r.lane)
    original = reader.views()[0]
    evidence = TimestampEvidence(tmp_path, verifier)
    c = original.commitment()
    evidence.attach(c, authority.respond(verifier.query(c)), r.valid_from)
    assert evidence.verify(original.commitment(), r.valid_from).verified
    writer.correct(replace(r, direction=type(r.direction).DOWN), now, "pre-window correction")
    corrected = LedgerReader(tmp_path, r.lane).views()[0]
    assert corrected.commitment().digest() != c.digest()
    assert not evidence.verify(corrected.commitment(), r.valid_from).verified
    assert corrected.original_commitment() == c


def test_live_prices_do_not_establish_prediction_commit_time(tmp_path):
    from markets.lane import DataProvenance
    from research.prediction_eval.evaluator import evidence_class
    from tests.slice13.helpers import T0

    evaluator = ledger_fixtures.EvaluatorTests().mk(
        tmp_path, ledger_fixtures.EvaluatorTests.rows(), prov=DataProvenance.LIVE
    )
    outcomes = evaluator.evaluate(T0 + timedelta(hours=2))
    assert outcomes[0].scored
    assert not outcomes[0].commit_time_verified
    assert evidence_class(outcomes, True) == "COMMIT_TIME_UNVERIFIED"


def future_context(root):
    """SYNTHETIC bars relabelled to future dates, never actual future market data."""
    from research.contamination.point_in_time import (
        AvailabilityBasis,
        AvailabilityLedger,
        VersionedObservation,
    )
    from research.trials.holdout import holdout_id_for
    from research.validity.service import compute_dataset_hash

    ctx = Ctx(root, historical=True)
    shift = deadline() - ctx.cfg.split.test_start
    ctx.data = [
        replace(m, timestamp=m.timestamp + shift, ingestion_time=m.ingestion_time + shift)
        for m in ctx.data
    ]
    ctx.uni = [replace(u, effective_from=u.effective_from + shift) for u in ctx.uni]
    split = replace(
        ctx.cfg.split,
        **{
            name: value + shift if value is not None else None
            for name, value in asdict(ctx.cfg.split).items()
        },
    )
    cutoff = ctx.cfg.strategy_configured_through + shift
    ctx.cfg = replace(ctx.cfg, split=split, strategy_configured_through=cutoff)
    ctx.avail = AvailabilityLedger(
        [
            VersionedObservation(m, 0, m.timestamp, AvailabilityBasis.SOURCE_PUBLISHED)
            for m in ctx.data
        ]
    )
    ctx.dhash = compute_dataset_hash(ctx.data, ctx.avail)
    ctx.hid = holdout_id_for(
        dataset_id=ctx.protocol.dataset_id,
        dataset_hash=ctx.dhash,
        universe_versions=ctx.protocol.universe_versions,
        test_start=split.test_start,
        test_end=split.test_end,
    )
    ctx.protocol = replace(
        ctx.protocol,
        split=split,
        strategy_configured_through=cutoff,
        data_start=ctx.protocol.data_start + shift,
        data_end=ctx.protocol.data_end + shift,
        dataset_version=ctx.dhash,
        holdout_id=ctx.hid,
    )
    ctx.register(at=datetime.now(UTC) - timedelta(days=2))
    return ctx


def test_public_evaluation_reverifies_real_signed_protocol_receipt(
    tmp_path,
    authority,
    verifier,
):
    from research.validity.evaluation import build_verified_report

    ctx = future_context(tmp_path)
    evidence = TimestampEvidence(tmp_path, verifier)
    c = protocol_commitment(ctx.protocol)
    proof = evidence.attach(c, authority.respond(verifier.query(c)), ctx.cfg.split.test_start)
    out = ctx.run(svc=ctx.service(at=proof.latest + timedelta(seconds=1), time_evidence=evidence))
    assert out.status == "COMPLETED", out.reasons
    assert out.evidence.effective_confirmatory
    assert out.report["research_validity_verdict"] == "CONFIRMATORY_CHECKS_PASSED"
    assert out.report["protocol_commit_time"]["verified"]
    assert out.report["evidence_verification"] == "VERIFIED"
    before = evidence.path_for(c).read_bytes()
    rebuilt = build_verified_report(
        evidence=out.evidence,
        protocol=ctx.protocol,
        result=out.result,
        extended_metrics=out.report["metrics"],
        quality=out.report["dataset_quality"],
        time_evidence=TimestampEvidence(tmp_path, verifier),
    )
    assert rebuilt["protocol_commit_time"]["verified"]
    assert evidence.path_for(c).read_bytes() == before
    # A forged boolean on the pointer cannot replace a missing receipt/trust policy.
    untrusted = build_verified_report(
        evidence=replace(out.evidence, effective_confirmatory=True),
        protocol=ctx.protocol,
        result=out.result,
        extended_metrics=out.report["metrics"],
        quality=out.report["dataset_quality"],
    )
    assert untrusted["research_validity_verdict"] == "EXPLORATORY_ONLY"


def test_backdated_evaluation_cannot_use_receipt_obtained_after_its_claimed_start(
    tmp_path,
    authority,
    verifier,
):
    ctx = future_context(tmp_path)
    evidence = TimestampEvidence(tmp_path, verifier)
    c = protocol_commitment(ctx.protocol)
    proof = evidence.attach(c, authority.respond(verifier.query(c)), ctx.cfg.split.test_start)
    out = ctx.run(svc=ctx.service(at=proof.timestamp - timedelta(days=1), time_evidence=evidence))
    assert out.status == "COMPLETED"
    assert not out.evidence.effective_confirmatory
    assert not out.report["protocol_commit_time"]["verified"]


def test_original_forecast_remains_auditable_after_correction_and_invalidation(
    tmp_path,
    authority,
    verifier,
):
    from data.live.reader import ObservationReader
    from research.prediction_eval.evaluator import OutcomeEvaluator

    now = datetime.now(UTC)
    r = pred(created=now, valid_from=now + timedelta(hours=1))
    writer = PredictionLedger(tmp_path, r.lane)
    writer.record(r, now)
    original = LedgerReader(tmp_path, r.lane).views()[0]
    evidence = TimestampEvidence(tmp_path, verifier)
    c = original.commitment()
    evidence.attach(c, authority.respond(verifier.query(c)), r.valid_from)
    writer.correct(replace(r, direction=type(r.direction).DOWN), now, "changed forecast")
    writer.invalidate(r.prediction_id, r.valid_from + timedelta(minutes=1), "later invalidation")
    ledger_fixtures.feed(
        tmp_path,
        [
            ("AAA", r.valid_from, 100.0),
            ("AAA", r.valid_until, 103.0),
            ("SPY", r.valid_from, 100.0),
            ("SPY", r.valid_until, 100.0),
        ],
    )
    evaluator = OutcomeEvaluator(
        r.lane,
        LedgerReader(tmp_path, r.lane),
        ObservationReader(tmp_path, r.lane),
        time_evidence=evidence,
    )
    assert not evaluator.evaluate(r.valid_until)[0].scored
    audit = evaluator.evaluate_originals(r.valid_until)[0]
    assert audit.scored and audit.hit
    assert audit.commit_time_verified
    assert audit.commitment_digest == c.digest()


def test_reader_uses_one_verified_snapshot(tmp_path, monkeypatch):
    from pathlib import Path

    now = datetime.now(UTC)
    r = pred(created=now)
    writer = PredictionLedger(tmp_path, r.lane)
    writer.record(r, now)
    real_read = Path.read_text
    calls = []

    def racing_read(path, *args, **kwargs):
        if path == writer.path:
            calls.append(path)
            if len(calls) > 1:
                return real_read(path, *args, **kwargs).replace('"UP"', '"DOWN"')
        return real_read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", racing_read)
    reader = LedgerReader(tmp_path, r.lane)
    assert len(calls) == 1
    assert reader.views()[0].record.direction == r.direction


def test_returned_view_cannot_mutate_the_verified_reader_snapshot(tmp_path):
    now = datetime.now(UTC)
    r = pred(created=now)
    PredictionLedger(tmp_path, r.lane).record(r, now)
    reader = LedgerReader(tmp_path, r.lane)
    view = reader.views()[0]
    view.record.outcome_definition["flat_band_bps"] = 999999
    view.original.outcome_definition["flat_band_bps"] = 999999
    restored = reader.views()[0]
    assert restored.record.outcome_definition["flat_band_bps"] == 10
    assert restored.original.outcome_definition["flat_band_bps"] == 10


def test_ai_spec_also_requires_independent_time(tmp_path, authority, verifier):
    from research.ai_eval.spec import FrozenSpecRegistry
    from tools.ai_vs_baseline_synthetic import build_scenario, build_spec

    scenario, _ = build_scenario()
    spec = build_spec(scenario)
    start = datetime.now(UTC)
    # Keep the rest of the specification fixture unchanged; this tests its gate,
    # not future market outcomes or economic validity.
    spec = replace(spec, confirmatory_window=(deadline(), deadline() + timedelta(days=60)))
    registry = FrozenSpecRegistry(tmp_path)
    registry.freeze(spec, start - timedelta(days=1))
    assert not registry.verify_time(spec, start).verified
    evidence = TimestampEvidence(tmp_path, verifier)
    c = registry.commitment(spec)
    proof = evidence.attach(c, authority.respond(verifier.query(c)), spec.confirmatory_window[0])
    assert registry.verify_time(spec, proof.latest + timedelta(seconds=1), evidence).verified
    assert not registry.verify_time(spec, proof.timestamp - timedelta(seconds=1), evidence).verified


def test_ai_signal_receipt_binds_both_forecast_and_frozen_spec(tmp_path, authority, verifier):
    from research.ai_eval.spec import signal_commitment
    from tools.ai_vs_baseline_synthetic import build_scenario, build_spec

    scenario, _ = build_scenario()
    spec = build_spec(scenario)
    payload = {"instrument_id": "AAA", "decision_timestamp": deadline(), "forecast": "UP"}
    c = signal_commitment(spec, payload)
    evidence = TimestampEvidence(tmp_path, verifier)
    evidence.attach(c, authority.respond(verifier.query(c)), payload["decision_timestamp"])
    assert evidence.verify(c, payload["decision_timestamp"]).verified
    assert not evidence.verify(
        signal_commitment(spec, {**payload, "forecast": "DOWN"}), payload["decision_timestamp"]
    ).verified
    assert not evidence.verify(
        signal_commitment(replace(spec, min_economic_effect="999"), payload),
        payload["decision_timestamp"],
    ).verified
