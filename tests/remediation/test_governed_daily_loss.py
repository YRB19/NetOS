"""Manufactured loss observations and governed execution; no market qualification."""

import hashlib
import json
import pickle
import subprocess
import sys
from dataclasses import replace
from decimal import Decimal as D
from types import SimpleNamespace

import pytest

from simulation.fresh_paper_session import PaperSessionBlocked
from simulation.paper_daily_loss import initial_daily_loss, observe_daily_loss
from simulation.paper_dispatcher import DispatchBlocked
from simulation.paper_feed_journal import FeedStateError
from simulation.paper_risk_journal import RiskMemoryError
from simulation.paper_startup import bind_paper_configuration
from tests.remediation.test_governed_orb15 import as_value, feature_policy, feed_prefix
from tests.remediation.test_governed_orb15 import governed as governed
from tests.remediation.test_governed_orb_execution import OrbBookMapper, fill, quote
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_feed_recovery import frame
from tests.remediation.test_paper_risk_memory import arguments, genesis, journal, recover, rewrite
from tests.slice13c.test_internal_paper_broker import at


def start(governed, *, capital="1000000", budget="10000", **options):
    p = feature_policy(execution=True, daily_loss_limit=D("200"))
    p = replace(
        p,
        spec=replace(
            p.spec, plan=replace(p.spec.plan, capital=D(capital), modelled_loss_budget=D(budget))
        ),
    )
    mapper = options.pop("mapper", OrbBookMapper())
    v = governed(features=p, capital=capital, mapper=mapper, **options)
    feed_prefix(v)
    buy = v.driver.decide_captured()[0]
    assert buy.submission is not None
    return v, buy


def loss(v):
    return v.driver.status()["daily_loss_state"]


@pytest.mark.parametrize(
    "limit", [D(0), D(-1), D("NaN"), D("Infinity"), D("1000001"), True, "200", 200]
)
def test_limit_is_explicit_positive_decimal_and_execution_only(limit):
    with pytest.raises(ValueError, match="daily loss"):
        feature_policy(execution=True, daily_loss_limit=limit)


def test_signal_only_cannot_claim_daily_execution_guard():
    with pytest.raises(ValueError, match="daily loss"):
        feature_policy(daily_loss_limit=D(200))


@pytest.mark.parametrize("amount,expected", [("199.99", False), ("200", True), ("200.01", True)])
def test_exact_200_threshold_from_flat_fee_inclusive_cash(amount, expected):
    p = feature_policy(execution=True, daily_loss_limit=D(200))
    config = SimpleNamespace(initial_cash_inr=D(10000))
    # A pure observation boundary: cash is already net of all recorded effects/fees.
    paper = SimpleNamespace(ledger_snapshot=lambda: {"cash": D(10000) - D(amount), "positions": {}})
    initial = initial_daily_loss(p, config)
    state = observe_daily_loss(p, config, None, paper, None, at(962), initial)
    assert state["latched"] is expected
    assert D(state["latest"]["loss_INR"]) == D(amount)
    assert initial["latest"] is None  # no mutation or reset of prior evidence


def test_fees_cross_limit_cancel_remainder_and_exit_only_on_later_book(governed):
    v, _ = start(governed)
    assert fill(v, 962, ask_qty=80).fills[0].fill.quantity == 80
    assert not loss(v)["latched"]
    before_cash = v.driver._session._broker.ledger_snapshot()["cash"]
    quote(v, 963, bid=99.5)
    state = loss(v)
    # Gross price loss is exactly 200; actual entry and hypothetical exit fees cross it.
    assert D(state["latest"]["loss_INR"]) > 200
    assert D(state["latest"]["estimated_exit_fee_INR"]) > 0
    assert state["latched"]
    assert v.driver.status()["orb_execution_state"]["trigger"]["kind"] == "DAILY_LOSS"
    rows = v.driver.snapshot()["lifecycle"]["body"]["records"]
    assert rows[0]["history"][-1]["to"] == "CANCELLED"
    assert rows[-1]["request"]["side"] == "SELL"
    assert rows[-1]["request"]["quantity"] == 80
    assert v.driver._session._broker.ledger_snapshot()["cash"] == before_cash
    assert v.driver.dispatch("execute_quote", "RELIANCE").fills == ()
    assert fill(v, 964, bid=99, bid_qty=40).fills[0].fill.quantity == 40
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 40


def test_latch_survives_rebound_duplicate_book_and_flattening_without_reentry(governed):
    v, _ = start(governed)
    fill(v, 962, ask_qty=80)
    quote(v, 963, bid=99.5)
    breach = loss(v)["first_breach"]
    same = frame(963, seq=963, event=963, book=963, bid=99.5)
    v.source.set(964)
    v.driver.dispatch("process", same)
    assert v.driver.dispatch("execute_quote", "RELIANCE").fills == ()
    fill(v, 965, bid=110, ask=111, bid_qty=80)
    assert loss(v)["latched"] and loss(v)["first_breach"] == breach
    assert D(loss(v)["latest"]["loss_INR"]) < 0
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"] == {}
    assert v.driver.decide_captured() == ()
    assert (
        sum(
            r["request"]["side"] == "BUY"
            for r in v.driver.snapshot()["lifecycle"]["body"]["records"]
        )
        == 1
    )


def test_actual_selected_capital_and_gap_loss_do_not_fabricate_200_exit(governed):
    v, _ = start(governed, capital="10000", budget="100")
    entry = fill(v, 962, ask_qty=100).fills[0].fill
    assert D(str(entry.quantity)) * D(str(entry.price)) <= 5000
    quote(v, 963, bid=90)
    assert loss(v)["latched"]
    assert fill(v, 964, bid=80, bid_qty=100).fills[0].fill.price == 80
    state = loss(v)
    assert state["baseline_INR"] == "10000"
    assert D(state["latest"]["loss_INR"]) > 200
    assert state["latest"]["estimated_exit_fee_INR"] == "0"
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"] == {}


class UnknownBookMapper(OrbBookMapper):
    def map_frame(self, item):
        result = super().map_frame(item)
        if json.loads(item.payload).get("unknown_book"):
            result.quotes[0] = replace(result.quotes[0], book_time=None, book_time_basis="UNKNOWN")
        return result


@pytest.mark.parametrize("bad", ["no_bid", "old_book", "unknown_book"])
def test_unusable_held_book_fences_preserves_position_and_cancels_entry(governed, bad):
    v, _ = start(governed, mapper=UnknownBookMapper())
    fill(v, 962, ask_qty=80)
    v.source.set(963)
    values = {"bid_qty": 0} if bad == "no_bid" else {}
    if bad == "unknown_book":
        values["unknown_book"] = True
    book = 961 if bad == "old_book" else 963
    with pytest.raises((RiskMemoryError, FeedStateError, PaperSessionBlocked)):
        v.driver.dispatch("process", frame(963, seq=963, event=963, book=book, **values))
    assert v.driver.status()["fenced"]
    assert v.driver.status()["cancellation_confirmed"]
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 80


def test_stop_authority_remains_above_daily_exit(governed):
    v, _ = start(governed)
    fill(v, 962, ask_qty=80)
    quote(v, 963, bid=99.5)
    v.rig.append("STOP", {"reason": "TEST-ONLY daily-loss stop precedence"})
    v.driver.pulse()
    with pytest.raises(DispatchBlocked):
        fill(v, 964, bid=99)
    assert v.driver.status()["cancellation_confirmed"]
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 80


def test_limit_change_or_omission_changes_signed_component_hashes(governed):
    v, _ = start(governed)
    original = bind_paper_configuration(v.rig.config, v.rig.model(), **v.components)
    for limit in (None, D(201)):
        p = replace(v.components["feature_policy"], daily_loss_limit=limit)
        from simulation.paper_orb15 import CapturedOrb15Strategy

        components = v.components | {"feature_policy": p, "strategy": CapturedOrb15Strategy(p)}
        assert bind_paper_configuration(v.rig.config, v.rig.model(), **components) != original


@pytest.mark.parametrize("limit", [None, D(201)])
def test_runtime_cannot_reuse_grant_after_removing_or_relaxing_stop(governed, limit):
    from simulation.paper_orb15 import CapturedOrb15Strategy

    v, _ = start(governed)
    changed = replace(v.components["feature_policy"], daily_loss_limit=limit)
    v.driver._session._components.update(
        feature_policy=changed, strategy=CapturedOrb15Strategy(changed)
    )
    before = v.driver._session._broker.ledger_snapshot()
    with pytest.raises((PaperSessionBlocked, DispatchBlocked)):
        fill(v, 962)
    assert v.driver.status()["fenced"]
    assert v.driver._session._broker.ledger_snapshot() == before


def test_loss_commit_failure_keeps_effects_and_refuses_complete_recovery(governed, monkeypatch):
    from simulation import paper_risk_journal

    v, _ = start(governed)
    fill(v, 962, ask_qty=80)
    write = paper_risk_journal.sync_write

    def fail_loss_effect(path, document):
        row = document["records"][-1]["body"]
        if row["kind"] == "EFFECT" and row["payload"]["memory"]["daily_loss"]["latched"]:
            raise OSError("TEST-ONLY daily loss evidence write failure")
        return write(path, document)

    monkeypatch.setattr(paper_risk_journal, "sync_write", fail_loss_effect)
    with pytest.raises(OSError, match="TEST-ONLY"):
        quote(v, 963, bid=99.5)
    assert v.driver.status()["fenced"]
    assert v.driver.status()["cancellation_confirmed"]
    assert not v.driver.status()["risk_evidence_complete"]
    assert v.driver._session._broker.ledger_snapshot()["positions"] == {"RELIANCE": 80}
    receipt = v.driver.snapshot()
    requests = list(v.driver._session._broker.request_bindings().values())
    assert v.driver.close()
    with pytest.raises(RiskMemoryError):
        recover(as_value(v), receipt, requests)


def test_fresh_process_reconstructs_latch_partial_exit_and_preserves_bytes(governed, tmp_path):
    v, _ = start(governed)
    fill(v, 962, ask_qty=80)
    quote(v, 963, bid=99.5)
    fill(v, 964, bid=101, bid_qty=2)
    expected = loss(v)
    receipt = v.driver.snapshot()
    requests = list(v.driver._session._broker.request_bindings().values())
    assert v.driver.close()
    args = arguments(as_value(v), receipt, requests)
    before = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in v.rig.ledger.rglob("*")
        if p.is_file()
    }
    payload = tmp_path / "TEST-ONLY-daily-loss.pkl"
    payload.write_bytes(
        pickle.dumps((v.rig.ledger, v.driver._identity, v.rig.config, v.rig.model(), args))
    )
    script = """
import json,pickle,sys
from simulation.paper_risk_memory import inspect_risk_memory
root,identity,config,model,args=pickle.load(open(sys.argv[1],'rb'))
r=inspect_risk_memory(root,identity,config,model,**args)
print(json.dumps({'daily':json.loads(r.daily_loss),'orb':json.loads(r.orb_execution),
                  'reopen':r.execution_reopen_allowed,'hash':r.evidence_hash}))
"""
    child = subprocess.run(
        [sys.executable, "-c", script, str(payload)], capture_output=True, text=True, timeout=30
    )
    assert child.returncode == 0, child.stderr
    view = recover(as_value(v), receipt, requests)
    assert json.loads(view.daily_loss) == expected
    result = json.loads(child.stdout)
    assert result["daily"] == expected and result["reopen"] is False
    assert result["orb"]["trigger"]["kind"] == "DAILY_LOSS"
    assert result["hash"] == view.evidence_hash
    assert before == {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in v.rig.ledger.rglob("*")
        if p.is_file()
    }


@pytest.mark.parametrize("mutation", ["loss", "baseline", "unlatch", "omit"])
def test_rechained_daily_observation_cannot_override_replay(governed, mutation):
    v, _ = start(governed)
    fill(v, 962, ask_qty=80)
    quote(v, 963, bid=99.5)
    receipt = v.driver.snapshot()
    requests = list(v.driver._session._broker.request_bindings().values())
    assert v.driver.close()
    path, doc = journal(as_value(v))
    event = next(
        e
        for r in doc["records"][1::2]
        for e in r["body"]["payload"]["events"]
        if e["kind"] == "VALUATION" and e["payload"]["daily_loss"]["latched"]
    )
    state = event["payload"]["daily_loss"]
    if mutation == "loss":
        state["latest"]["loss_INR"] = "0"
    elif mutation == "baseline":
        state["baseline_INR"] = "9999999"
    elif mutation == "unlatch":
        state["latched"] = False
    else:
        del event["payload"]["daily_loss"]
    rewrite(path, doc)
    with pytest.raises(RiskMemoryError, match="daily loss|valuation schema"):
        recover(as_value(v), genesis(receipt, doc), requests)
