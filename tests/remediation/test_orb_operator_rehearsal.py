"""Full ORB composition in isolated TEST-ONLY roots; no actual operator qualification."""

import hashlib
import json
import pickle
import subprocess
import sys
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired
from simulation.paper_feed_journal import decode_input
from simulation.paper_intraday import intraday_policy
from simulation.paper_orb15 import CapturedOrb15Strategy
from tests.remediation.test_governed_orb15 import feature_policy, feed_prefix
from tests.remediation.test_governed_orb_execution import OrbBookMapper, fill, quote
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_feed_recovery import quality_policy
from tests.remediation.test_paper_operator_preflight import assess, start
from tests.remediation.test_paper_operator_preflight import setup as setup
from tests.slice13c.test_internal_paper_broker import at


def prepare(setup, *, daily_loss=False):
    p = feature_policy()
    p = replace(
        p,
        execution=True,
        daily_loss_limit=Decimal(200) if daily_loss else None,
        spec=replace(
            p.spec,
            plan=replace(
                p.spec.plan,
                capital=Decimal(10000),
                cash_reserve=Decimal(200),
                modelled_loss_budget=Decimal(100),
                sizing_slippage_bps=Decimal(10),
                scenario_slippage_bps=(Decimal(0), Decimal(10)),
            ),
        ),
    )
    v = setup(
        initial_cash=Decimal(10000),
        expires_at=at(2000).isoformat(),
        intraday_policy=intraday_policy(
            opens_at=at(0), entry_cutoff=at(1080), liquidate_at=at(1140), flat_by=at(1260)
        ),
        feature_policy=p,
        strategy=CapturedOrb15Strategy(p),
        mapper=OrbBookMapper(),
        quality_policy=replace(
            quality_policy(),
            max_staleness=timedelta(seconds=90),
            max_event_to_available_lag=timedelta(seconds=90),
        ),
        max_silence=timedelta(seconds=90),
        action_timeout=timedelta(seconds=120),
        max_duration=timedelta(seconds=120),
        max_actions=64,
    )
    before = files(v)
    verdict = assess(v)
    assert verdict.local_checks_passed, verdict.blocking_reasons
    assert not verdict.execution_allowed and not verdict.operating_lane_qualified
    assert files(v) == before
    v.driver = start(v)
    feed_prefix(v)
    row = v.driver.decide_captured()[0]
    assert row.submission is not None
    assert fill(v, 962).fills[0].fill.quantity == 4
    assert fill(v, 963, ask=103).fills[0].fill.quantity == 4
    limits = [
        decode_input(r["body"]["payload"]["input"])["fill_limits"]["buy"]
        for r in v.driver._session._feed._journal.document["records"]
        if r["body"]["payload"].get("operation") == "EXECUTE"
    ]
    v.entry_caps = [next(iter(terms.values()))["max_total_quantity"] for terms in limits]
    assert 8 <= v.entry_caps[1] <= v.entry_caps[0] < row.sizing.order_request.quantity
    return v


def files(v):
    return {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in v.rig.store.root.parent.rglob("*")
        if p.is_file()
    }


@pytest.mark.parametrize(
    "scenario", ["target_flat", "stop_partial", "operator_stop", "daily_loss_partial"]
)
def test_supervised_orb_first_start_exit_stop_and_fresh_account_inspection(
    setup, tmp_path, scenario
):
    v = prepare(setup, daily_loss=scenario == "daily_loss_partial")
    quote(v, 964, bid={"target_flat": 110, "daily_loss_partial": 76}.get(scenario, 98), ask=111)
    if scenario == "daily_loss_partial":
        assert v.driver.status()["daily_loss_state"]["latched"]
        assert Decimal(v.driver.status()["daily_loss_state"]["latest"]["loss_INR"]) > 200
    if scenario == "operator_stop":
        v.rig.append("STOP", {"reason": "TEST-ONLY operator rehearsal STOP"})
        v.driver.pulse()
        assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 8
    else:
        assert v.driver.dispatch("execute_quote", "RELIANCE").fills == ()
        assert fill(
            v,
            965,
            bid={"target_flat": 108, "daily_loss_partial": 70}.get(scenario, 90),
            ask=110,
            bid_qty=8 if scenario == "target_flat" else 2,
        ).fills
    for second in (1080, 1140, 1260):
        v.source.set(second)
        v.driver.pulse()
    status = v.driver.status()
    assert status["supervision_bound"] and status["operating_limits_bound"]
    assert status["cancellation_confirmed"] and status["cancellation_within_budget"]
    assert status["risk_evidence_complete"] and status["account_binding_qualified"]
    assert status["operating_actions_started"] == (39 if scenario == "operator_stop" else 42)
    assert status["intraday_outcome"]["flat_confirmed"] is (scenario == "target_flat")
    expected = (
        {} if scenario == "target_flat" else {"RELIANCE": 8 if scenario == "operator_stop" else 6}
    )
    assert status["intraday_outcome"]["positions"] == expected
    requests = v.driver._session._broker.request_bindings()
    assert v.driver.close()
    for monitor in v.monitors:
        monitor.close()
        monitor.process.wait(timeout=3)
    before = files(v)
    args = dict(
        authority=v.rig.authority(),
        account_minimum_head=status["account_head"],
        requests=requests,
        **v.components,
    )
    payload = tmp_path / "TEST-ONLY-account-inspection.pkl"
    payload.write_bytes(pickle.dumps((v.rig.ledger, v.identity, v.rig.config, v.rig.model(), args)))
    script = """
import json,pickle,sys
from simulation.paper_account_recovery import inspect_account_session
root,identity,config,model,args=pickle.load(open(sys.argv[1],'rb'))
v=inspect_account_session(root,identity,config,model,**args)
print(json.dumps({'orb':json.loads(v.risk.orb_execution),
                  'outcome':json.loads(v.risk.intraday_outcome),
                  'reopen':v.execution_reopen_allowed}))
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(payload)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stderr
    recovered = json.loads(result.stdout)
    assert not recovered["reopen"]
    assert recovered["outcome"]["positions"] == expected
    assert recovered["orb"]["trigger"]["kind"] == (
        {"target_flat": "TARGET", "daily_loss_partial": "DAILY_LOSS"}.get(scenario, "STOP")
    )
    assert files(v) == before
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(v.rig.ledger, v.identity)
    (tmp_path / "TEST-ONLY-rehearsal-result.json").write_text(
        json.dumps(
            {
                "evidence_class": "SYNTHETIC_ENGINEERING",
                "actual_operator_session": False,
                "actual_feed_qualified": False,
                "operating_lane_qualified": False,
                "scenario": scenario,
                "initial_virtual_cash_INR": "10000",
                "daily_loss_state": status["daily_loss_state"],
                "entry_fill_quantities": [4, 4],
                "entry_prices_INR": ["102", "103"],
                "entry_total_share_ceilings": v.entry_caps,
                "operating_actions_started": status["operating_actions_started"],
                "supervision_bound": status["supervision_bound"],
                "operating_limits_bound": status["operating_limits_bound"],
                "cancellation_confirmed": status["cancellation_confirmed"],
                "cancellation_within_budget": status["cancellation_within_budget"],
                "local_fence_to_cancel_seconds": status["cancellation_elapsed_seconds"],
                "flat_confirmed": status["intraday_outcome"]["flat_confirmed"],
                "positions": expected,
                "account_head": status["account_head"].__dict__,
                "fresh_python_reconstruction": recovered,
                "inspection_bytes_unchanged": True,
                "used_session_reopen_refused": True,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
