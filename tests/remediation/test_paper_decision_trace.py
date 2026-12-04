"""Captured-observation feature provenance and complete synthetic decision traces."""

import json
from dataclasses import replace
from datetime import timedelta

import pytest

from data.features.momentum import MomentumConfig
from data.features.universe import make_permitted_universe
from domain.models.enums import Action, RiskVerdict
from intelligence.baseline.tier1_equal_weight import Tier1EqualWeightBuyHold
from intelligence.baseline.tier2_momentum import Tier2Momentum12_1, Tier2MomentumConfig
from markets.lane import MarketLane
from simulation.fresh_paper_session import PaperSessionBlocked
from simulation.paper_dispatcher import DispatchBlocked
from simulation.paper_features import CapturedFeaturePolicy
from simulation.paper_feed_journal import decode_input, encode
from simulation.paper_risk_journal import RiskMemoryError
from tests.remediation.test_fresh_paper_session import snapshots
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_dispatcher import dispatch as dispatch
from tests.remediation.test_paper_dispatcher import ready
from tests.remediation.test_paper_feed_recovery import frame, quality_policy
from tests.remediation.test_paper_risk_memory import (
    arguments,
    completed,
    genesis,
    journal,
    recover,
    rewrite,
)
from tests.remediation.test_paper_risk_memory import (
    test_inspection_in_new_python_process_matches_observed_memory as process_inspection,
)
from tests.remediation.test_paper_risk_memory import (
    test_sigkill_between_action_effect_and_risk_commit_preserves_uncertainty as crash_inspection,
)
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13.helpers import obs
from tests.slice13c.test_internal_paper_broker import at


class RepeatingStrategy(Tier1EqualWeightBuyHold):
    def generate_candidate_trades(self, snapshots, universe, previous_universe):
        return super().generate_candidate_trades(snapshots, universe, None)


class EmptyStrategy(Tier1EqualWeightBuyHold):
    def generate_candidate_trades(self, snapshots, universe, previous_universe):
        return []


class DualMapper(BoundMapper):
    def map_frame(self, item):
        result = super().map_frame(item)
        result.quotes.append(
            replace(result.quotes[0], instrument_id="TCS", provider_instrument_key="SYNTH:TCS")
        )
        return result


def observation(second, *, event=None, price=100, revision=0):
    return replace(
        obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(second)),
        event_time=at(second if event is None else event),
        open=price,
        high=price,
        low=price,
        close=price,
        revision=revision,
    )


def finish(value, requests=()):
    receipt = value[1].snapshot()
    assert value[1].close()
    return receipt, recover(value, receipt, requests)


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_captured_cycle_reconstructs_features_candidates_risk_sizing_and_no_trade(dispatch):
    _, driver, _, components = dispatch
    assert isinstance(components["feature_policy"], CapturedFeaturePolicy)
    ready(dispatch)
    buy = driver.decide_captured()[0]
    hold = driver.decide_captured()[0]
    assert buy.submission is not None
    assert hold.submission is None
    receipt = driver.snapshot()
    assert driver.close()
    view = recover(dispatch, receipt, [buy.sizing.order_request])
    assert view.feature_provenance_qualified
    assert len(view.decision_traces) == 2
    assert not view.execution_reopen_allowed


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_later_correction_changes_only_later_feature_trace(dispatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    buy = driver.decide_captured()[0]
    source.set(2)
    driver.dispatch("assess", observation(2, event=0, price=200, revision=1))
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    driver.decide_captured()
    _, view = finish(dispatch, [buy.sizing.order_request])
    traces = [json.loads(raw) for raw in view.decision_traces]
    prices = [t["features"]["snapshots"]["tuple"][0]["fields"]["reference_price"] for t in traces]
    assert [decode_input(p) for p in prices] == [100, 200]
    assert len(traces[0]["features"]["sources"]) == 1
    assert len(traces[1]["features"]["sources"]) == 2


@pytest.mark.parametrize(
    "dispatch",
    [
        {
            "features": True,
            "quality_policy": replace(
                quality_policy(), max_event_to_available_lag=timedelta(seconds=3)
            ),
        }
    ],
    indirect=True,
)
def test_late_revision_is_recorded_but_excluded_from_features(dispatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    buy = driver.decide_captured()[0]
    for second in range(2, 7):
        source.set(second)
        assert driver.pulse()
    result = driver.dispatch("assess", observation(6, event=0, price=999, revision=1))
    assert result.verdict.value == "LATE"
    driver.dispatch("assess", observation(6))
    driver.dispatch("process", frame(6, seq=2, event=6, book=6))
    driver.decide_captured()
    _, view = finish(dispatch, [buy.sizing.order_request])
    trace = json.loads(view.decision_traces[-1])
    assert all(s["verdict"] != "LATE" for s in trace["features"]["sources"])
    assert trace["features"]["snapshots"]["tuple"][0]["fields"]["reference_price"] == 100


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
@pytest.mark.parametrize("method", ["snapshots", "factory"])
def test_strict_entry_rejects_caller_features_before_strategy(dispatch, method):
    _, driver, _, _ = dispatch
    ready(dispatch)
    called = []

    def factory(now):
        called.append(now)
        return snapshots(now)

    with pytest.raises((DispatchBlocked, PaperSessionBlocked), match="CALLER_FEATURES_FORBIDDEN"):
        if method == "snapshots":
            driver.dispatch("decide", snapshots(at(1)))
        else:
            driver.decide(factory)
    assert not called
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []


@pytest.mark.parametrize(
    "dispatch",
    [{"features": True, "strategy": RepeatingStrategy(), "risk": {"max_orders_per_window": 1}}],
    indirect=True,
)
def test_risk_veto_and_every_check_survive_reconstruction(dispatch):
    ready(dispatch)
    buy = dispatch[1].decide_captured()[0]
    veto = dispatch[1].decide_captured()[0]
    assert veto.candidate.action is Action.BUY
    assert veto.risk.final_verdict is RiskVerdict.REJECT
    assert veto.sizing is None
    _, view = finish(dispatch, [buy.sizing.order_request])
    row = json.loads(view.decision_traces[-1])["decisions"]["tuple"][0]
    assert row["risk"]["fields"]["final_verdict"]["value"] == "REJECT"
    assert row["risk"]["fields"]["checks_evaluated"]["tuple"]
    assert row["sizing"] is row["submission"] is None


@pytest.mark.parametrize(
    "dispatch", [{"features": True, "sizing": {"min_trade_notional": "1000000000"}}], indirect=True
)
def test_sizing_no_trade_reason_is_preserved(dispatch):
    ready(dispatch)
    row = dispatch[1].decide_captured()[0]
    assert row.risk.final_verdict is RiskVerdict.APPROVE
    assert row.sizing.order_request is None
    _, view = finish(dispatch)
    trace = json.loads(view.decision_traces[0])
    sizing = trace["decisions"]["tuple"][0]["sizing"]["fields"]
    assert sizing["reason"] and sizing["order_request"] is None


@pytest.mark.parametrize(
    "dispatch", [{"features": True, "strategy": EmptyStrategy()}], indirect=True
)
def test_zero_candidates_still_commits_source_and_no_trade_trace(dispatch):
    ready(dispatch)
    assert dispatch[1].decide_captured() == ()
    _, view = finish(dispatch)
    assert json.loads(view.decision_traces[0])["decisions"] == {"tuple": []}


@pytest.mark.parametrize(
    "dispatch",
    [
        {
            "features": CapturedFeaturePolicy(
                "momentum", timedelta(seconds=5), 128, MomentumConfig()
            ),
            "strategy": Tier2Momentum12_1(Tier2MomentumConfig(0.3)),
        }
    ],
    indirect=True,
)
def test_missing_momentum_history_produces_attributable_no_trade(dispatch):
    ready(dispatch)
    row = dispatch[1].decide_captured()[0]
    assert row.candidate.action is Action.HOLD
    _, view = finish(dispatch)
    assert view.feature_provenance_qualified
    assert json.loads(view.decision_traces[0])["decisions"]["tuple"][0]["candidate"]


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_partial_fill_duplicate_quotes_and_full_portfolio_context_reconstruct(dispatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    buy = driver.decide_captured()[0]
    source.set(2)
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    assert driver.dispatch("execute_quote", "RELIANCE").fills
    assert driver.dispatch("execute_quote", "RELIANCE").fills == ()
    driver.decide_captured()
    _, view = finish(dispatch, [buy.sizing.order_request])
    assert len(view.decision_traces) == 2


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
@pytest.mark.parametrize(
    "mutation",
    [
        "FEATURES",
        "CANDIDATES",
        "EVALUATION",
        "DECISIONS",
        "source",
        "snapshot",
        "candidate",
        "context",
        "risk",
        "sizing",
        "final_veto",
    ],
)
def test_semantic_trace_tampering_refuses_even_with_genesis_minimum(dispatch, mutation):
    receipt, requests = completed(dispatch)
    path, document = journal(dispatch)
    effect = next(
        r["body"]["payload"]
        for r in document["records"][1::2]
        if any(e["kind"] == "FEATURES" for e in r["body"]["payload"]["events"])
    )
    events = effect["events"]
    by_kind = {e["kind"]: e["payload"] for e in events}
    if mutation in {"FEATURES", "CANDIDATES", "EVALUATION", "DECISIONS"}:
        events[:] = [e for e in events if e["kind"] != mutation]
    elif mutation == "source":
        by_kind["FEATURES"]["sources"][0]["input_digest"] = "a" * 64
    elif mutation == "snapshot":
        by_kind["FEATURES"]["snapshots"]["tuple"][0]["fields"]["reference_price"] = 999
    elif mutation == "candidate":
        by_kind["CANDIDATES"]["tuple"] = []
    elif mutation == "context":
        by_kind["EVALUATION"]["context"]["fields"]["peak_equity"] = {"decimal": "1"}
    elif mutation == "risk":
        by_kind["EVALUATION"]["risk"]["fields"]["checks_evaluated"] = {"tuple": []}
    elif mutation == "sizing":
        by_kind["EVALUATION"]["sizing"]["fields"]["quantity"] += 1
    else:
        by_kind["DECISIONS"]["tuple"][0]["risk"]["fields"]["reasons"] = {"tuple": ["fabricated"]}
    rewrite(path, document)
    with pytest.raises(RiskMemoryError):
        recover(dispatch, genesis(receipt, document), requests)


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
@pytest.mark.parametrize("stage", ["FEATURES", "CANDIDATES", "EVALUATION", "DECISIONS"])
def test_trace_failure_fences_admission_and_keeps_uncertain_evidence(dispatch, monkeypatch, stage):
    _, driver, _, _ = dispatch
    ready(dispatch)
    original = driver._risk.event

    def fail(kind, payload):
        if kind == stage:
            raise OSError("synthetic decision evidence failure")
        return original(kind, payload)

    monkeypatch.setattr(driver._risk, "event", fail)
    driver._session._risk_observer = fail
    with pytest.raises(OSError):
        driver.decide_captured()
    assert driver.status()["fenced"]
    assert driver.status()["cancellation_confirmed"]
    receipt = driver.snapshot()
    requests = [r.request for r in driver._session._settlement._manager.records()]
    assert bool(requests) == (stage == "DECISIONS")
    assert driver.close()
    with pytest.raises(RiskMemoryError):
        recover(dispatch, receipt, requests)


@pytest.mark.parametrize(
    "dispatch",
    [{"features": CapturedFeaturePolicy("context", timedelta(seconds=5), 1)}],
    indirect=True,
)
def test_feature_capacity_does_not_prune_history_or_authorize_an_order(dispatch):
    _, driver, source, _ = dispatch
    ready(dispatch)
    source.set(2)
    driver.dispatch("assess", observation(2))
    driver.dispatch("process", frame(2, seq=2, event=2, book=2))
    with pytest.raises(RiskMemoryError, match="capacity"):
        driver.decide_captured()
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_qualified_inspection_in_new_python_process(dispatch, tmp_path):
    process_inspection(dispatch, tmp_path)


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_sigkill_after_decision_effects_does_not_fabricate_complete_trace(dispatch, tmp_path):
    crash_inspection(dispatch, tmp_path)


@pytest.mark.parametrize(
    "dispatch",
    [
        {
            "features": True,
            "mapper": DualMapper(),
            "instruments": ["RELIANCE", "TCS"],
            "quality_policy": replace(
                quality_policy(),
                supported_instruments=frozenset({"RELIANCE", "TCS"}),
                required_instruments=frozenset({"RELIANCE", "TCS"}),
            ),
        }
    ],
    indirect=True,
)
def test_multiple_candidates_preserve_first_order_reservations_in_second_risk_context(dispatch):
    _, driver, _, _ = dispatch
    driver.dispatch("assess", replace(observation(0), instrument_id="TCS"))
    ready(dispatch)
    rows = driver.decide_captured()
    assert len(rows) == 2 and all(r.submission is not None for r in rows)
    _, view = finish(dispatch, [r.sizing.order_request for r in rows])
    evaluations = json.loads(view.decision_traces[0])["evaluations"]
    assert evaluations[0]["context"]["fields"]["pending_intents"] == {"tuple": []}
    assert evaluations[1]["context"]["fields"]["pending_intents"]["tuple"]


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
@pytest.mark.parametrize(
    "field", ["event_time", "available_time", "ingestion_time", "publication_time", "processed"]
)
def test_feature_builder_independently_refuses_unavailable_source_fields(dispatch, field):
    _, driver, _, components = dispatch
    ready(dispatch)
    document = json.loads(json.dumps(driver._session._feed._journal.document))
    first = document["records"][0]["body"]["payload"]
    if field == "processed":
        first["now"] = encode(at(2))
    else:
        first["input"]["fields"][field] = encode(at(2))
    with pytest.raises(RiskMemoryError, match="unavailable"):
        components["feature_policy"].build(
            document, make_permitted_universe(["RELIANCE"], at(1)), at(1)
        )


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_ambiguous_same_event_from_two_providers_cannot_silently_replace_feature_source(dispatch):
    _, driver, _, _ = dispatch
    ready(dispatch)
    driver.dispatch("assess", replace(observation(0), provider_id="SYNTH_B"))
    with pytest.raises(RiskMemoryError, match="ambiguous"):
        driver.decide_captured()
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []


@pytest.mark.parametrize(
    "dispatch",
    [{"features": CapturedFeaturePolicy("context", timedelta(microseconds=1), 128)}],
    indirect=True,
)
def test_stale_feature_input_remains_an_attributable_no_trade(dispatch):
    ready(dispatch)
    row = dispatch[1].decide_captured()[0]
    assert row.candidate.action is Action.HOLD and row.submission is None
    _, view = finish(dispatch)
    fields = json.loads(view.decision_traces[0])["features"]["snapshots"]["tuple"][0]["fields"]
    assert fields["incomplete"] and fields["missing_fields"]["tuple"]


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_deleting_an_actual_veto_leaves_an_incomplete_candidate_trace(dispatch):
    _, driver, _, _ = dispatch
    ready(dispatch)
    buy = driver.decide_captured()[0]
    assert driver.decide_captured()[0].risk.final_verdict is RiskVerdict.REJECT
    receipt, _ = finish(dispatch, [buy.sizing.order_request])
    path, document = journal(dispatch)
    effects = [
        r["body"]["payload"]
        for r in document["records"][1::2]
        if any(e["kind"] == "FEATURES" for e in r["body"]["payload"]["events"])
    ]
    effects[-1]["events"] = [e for e in effects[-1]["events"] if e["kind"] != "EVALUATION"]
    rewrite(path, document)
    with pytest.raises(RiskMemoryError):
        recover(dispatch, genesis(receipt, document), [buy.sizing.order_request])


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_qualified_inspection_after_stop_is_read_only(dispatch):
    rig, driver, _, _ = dispatch
    ready(dispatch)
    buy = driver.decide_captured()[0]
    receipt, original = finish(dispatch, [buy.sizing.order_request])
    rig.append("STOP", {"reason": "synthetic inspection-only stop"})
    before = {p.name: p.read_bytes() for p in rig.ledger.iterdir() if p.is_file()}
    after = recover(dispatch, receipt, [buy.sizing.order_request])
    assert after == original
    assert before == {p.name: p.read_bytes() for p in rig.ledger.iterdir() if p.is_file()}


def test_legacy_snapshot_cycle_does_not_claim_captured_feature_qualification(dispatch):
    with pytest.raises(DispatchBlocked, match="CAPTURED_FEATURE_POLICY_REQUIRED"):
        dispatch[1].decide_captured()
    receipt, requests = completed(dispatch)
    view = recover(dispatch, receipt, requests)
    assert not view.feature_provenance_qualified and not view.decision_traces


@pytest.mark.parametrize(
    "kind,staleness,maximum,momentum",
    [
        ("unknown", timedelta(seconds=1), 1, None),
        ("context", timedelta(0), 1, None),
        ("context", timedelta(seconds=1), True, None),
        ("context", timedelta(seconds=1), 257, None),
        ("context", timedelta(seconds=1), 1, MomentumConfig()),
        ("momentum", timedelta(seconds=1), 1, None),
        ("momentum", timedelta(seconds=1), 1, MomentumConfig(lookback_months=0)),
    ],
)
def test_feature_policy_requires_explicit_valid_bounds(kind, staleness, maximum, momentum):
    with pytest.raises(ValueError):
        CapturedFeaturePolicy(kind, staleness, maximum, momentum)


@pytest.mark.parametrize(
    "dispatch", [{"features": True, "strategy": RepeatingStrategy()}], indirect=True
)
def test_duplicate_submission_trace_matches_no_resend_and_conservative_rate_memory(dispatch):
    ready(dispatch)
    first = dispatch[1].decide_captured()[0]
    again = dispatch[1].decide_captured()[0]
    assert again.submission.outcome.value == "DUPLICATE_NOT_RESENT"
    _, view = finish(dispatch, [first.sizing.order_request])
    last = json.loads(view.decision_traces[-1])["decisions"]["tuple"][0]
    assert last["submission"]["outcome"] == "DUPLICATE_NOT_RESENT"
    assert view.recent_order_timestamps == (at(1), at(1))


@pytest.mark.parametrize(
    "dispatch",
    [
        {
            "features": CapturedFeaturePolicy(
                "momentum",
                timedelta(seconds=5),
                128,
                MomentumConfig(lookback_months=1, skip_months=0),
            ),
            "strategy": Tier2Momentum12_1(
                Tier2MomentumConfig(0.3, features=MomentumConfig(lookback_months=1, skip_months=0))
            ),
        }
    ],
    indirect=True,
)
def test_momentum_features_reconstruct_from_two_recorded_observation_periods(dispatch):
    driver = dispatch[1]
    old = obs(MarketLane.IN_EQUITIES, "RELIANCE", t=at(0).replace(month=10), close=50)
    driver.dispatch("assess", old)
    ready(dispatch)
    driver.decide_captured()
    _, view = finish(dispatch)
    features = json.loads(view.decision_traces[0])["features"]
    values = decode_input(features["snapshots"]["tuple"][0]["fields"]["feature_values"])
    assert values["momentum"] == 1.0 and len(features["sources"]) == 2


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_changed_feature_configuration_cannot_use_the_existing_signed_grant(dispatch):
    _, driver, _, components = dispatch
    ready(dispatch)
    driver._components["feature_policy"] = replace(
        components["feature_policy"], max_observations=127
    )
    with pytest.raises(DispatchBlocked, match="CONFIGURATION_CHANGED"):
        driver.decide_captured()
    assert driver.snapshot()["lifecycle"]["body"]["records"] == []


@pytest.mark.parametrize("dispatch", [{"features": True}], indirect=True)
def test_current_startup_verdict_accepts_actual_signed_dispatch_and_feature_policy(dispatch):
    from simulation.paper_startup import assess_paper_startup

    rig, driver, _, _ = dispatch
    receipt, requests = completed(dispatch)
    kwargs = arguments(dispatch, receipt, requests)
    kwargs.pop("risk_minimum_head")
    verdict = assess_paper_startup(
        rig.ledger, driver._identity, rig.config, rig.model(), **kwargs, clock=lambda: at(1)
    )
    assert verdict.reconciled, verdict.blocking_reasons
    assert not verdict.execution_reopen_allowed
