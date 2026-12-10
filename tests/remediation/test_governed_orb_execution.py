"""Manufactured governed ORB entry budgets and ordered book exits."""

from dataclasses import replace
from decimal import Decimal as D

import pytest

from data.live.quote import DepthLevel
from tests.remediation.test_governed_orb15 import as_value, feature_policy, feed_prefix
from tests.remediation.test_governed_orb15 import governed as governed
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.remediation.test_paper_feed_recovery import frame
from tests.remediation.test_paper_startup import BoundMapper
from tests.slice13c.test_internal_paper_broker import at


class OrbBookMapper(BoundMapper):
    def map_frame(self, item):
        import json

        result = super().map_frame(item)
        v = json.loads(item.payload)
        result.quotes[0] = replace(
            result.quotes[0],
            depth=(
                DepthLevel(
                    v.get("bid_qty", 4), v.get("bid", 101), v.get("ask_qty", 4), v.get("ask", 102)
                ),
            ),
        )
        return result


def start(governed, *, budget="20", reserve="100", fraction=".5", **options):
    p = feature_policy()
    p = replace(
        p,
        execution=True,
        spec=replace(
            p.spec,
            plan=replace(
                p.spec.plan,
                modelled_loss_budget=D(budget),
                cash_reserve=D(reserve),
                position_fraction=D(fraction),
            ),
        ),
    )
    v = governed(features=p, mapper=OrbBookMapper(), **options)
    feed_prefix(v)
    row = v.driver.decide_captured()[0]
    assert row.submission is not None
    return v, row


def quote(v, second, **values):
    v.source.set(second)
    v.driver.dispatch("process", frame(second, seq=second, event=second, book=second, **values))


def fill(v, second, **values):
    quote(v, second, **values)
    return v.driver.dispatch("execute_quote", "RELIANCE")


def test_adverse_actual_entry_caps_partial_fill_and_ceiling_never_grows(governed):
    v, row = start(governed)
    assert fill(v, 962).fills[0].fill.quantity == 4
    assert fill(v, 963, ask=103, bid=101, ask_qty=100).fills[0].fill.quantity <= 2
    before = v.driver.snapshot()["portfolio"]
    assert fill(v, 964, ask=100, bid=100, ask_qty=100).fills == ()
    assert v.driver.snapshot()["portfolio"] == before
    assert row.sizing.order_request.quantity == 100


def test_cheaper_book_cannot_expand_the_unfilled_original_ceiling(governed):
    v, _ = start(governed)
    assert fill(v, 962).fills[0].fill.quantity == 4
    assert fill(v, 963, ask=100, bid=100, ask_qty=100).fills[0].fill.quantity == 2
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 6
    assert (
        v.driver.snapshot()["lifecycle"]["body"]["records"][0]["history"][-1]["to"] == "CANCELLED"
    )


def test_trigger_exit_retains_risk_rate_veto_and_idle_pulses_are_noops(governed):
    v, _ = start(governed, risk={"max_orders_per_window": 1})
    fill(v, 962)
    quote(v, 963, bid=98)
    snapshot = v.driver.snapshot()
    assert snapshot["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 4
    assert len(snapshot["lifecycle"]["body"]["records"]) == 1
    assert snapshot["lifecycle"]["body"]["records"][0]["history"][-1]["to"] == "CANCELLED"
    for _ in range(3):
        assert v.driver.pulse()
    assert v.driver.snapshot()["risk_head"] == snapshot["risk_head"]


@pytest.mark.parametrize("trigger,bid", [("STOP", 98), ("TARGET", 109)])
def test_trigger_cancels_entry_and_exits_only_on_later_book(governed, trigger, bid):
    v, _ = start(governed, budget="10000")
    fill(v, 962)
    quote(v, 963, bid=bid, ask=max(102, bid), ask_qty=100)
    rows = v.driver.snapshot()["lifecycle"]["body"]["records"]
    assert rows[0]["history"][-1]["to"] == "CANCELLED"
    assert rows[-1]["request"]["side"] == "SELL"
    assert v.driver.dispatch("execute_quote", "RELIANCE").fills == ()
    result = fill(v, 964, bid=90 if trigger == "STOP" else 108, ask=110)
    assert result.fills[0].fill.quantity == 4
    assert result.fills[0].fill.price == (90 if trigger == "STOP" else 108)
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"] == {}


def test_no_feasible_share_rejects_entry_without_fabricating_fill(governed):
    v, _ = start(governed)
    assert fill(v, 962, ask=200).fills == ()
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"] == {}
    assert v.driver.snapshot()["lifecycle"]["body"]["records"][0]["history"][-1]["to"] == "REJECTED"


@pytest.mark.parametrize(
    "options", [{"budget": "20"}, {"reserve": "999500"}, {"fraction": ".0005"}]
)
def test_each_actual_entry_budget_is_enforced_with_real_fees(governed, options):
    from shared.costs import TradeType, TransactionSide

    v, _ = start(governed, **options)
    fill(v, 962, ask_qty=100)
    broker = v.driver._session._broker
    entries = broker.paper_fills
    assert len(entries) == 1 and 0 < entries[0].quantity < 100
    f = entries[0]
    p = v.components["feature_policy"].spec.plan
    buy_fee = f.cost.total_cost
    sell_fee = v.rig.model().estimate(TransactionSide.SELL, TradeType.INTRADAY, f.quantity, D(99))
    assert (
        f.quantity * (f.fill_price - 99) + buy_fee + sell_fee.total_cost <= p.modelled_loss_budget
    )
    assert broker._cash >= p.cash_reserve
    assert f.quantity * f.fill_price <= p.capital * p.position_fraction
    assert broker.verify_ledger() == []


def test_fees_are_cumulative_and_hypothetical_stop_is_not_booked(governed):
    from shared.costs import TradeType, TransactionSide

    v, _ = start(governed, budget="10000")
    fill(v, 962)
    fill(v, 963)
    broker = v.driver._session._broker
    actual = sum(f.cost.total_cost for f in broker.paper_fills)
    fee = v.rig.model().estimate(TransactionSide.BUY, TradeType.INTRADAY, 8, D(102)).total_cost
    assert actual == fee
    assert broker._cash == D(1000000) - 8 * D(102) - fee
    assert broker.verify_ledger() == []


def test_prices_round_to_plan_tick_and_target_tracks_actual_weighted_entry(governed):
    v, _ = start(governed, budget="10000")
    assert fill(v, 962, ask=102.011).fills[0].fill.price == 102.05
    assert fill(v, 963, ask=103.011).fills[0].fill.price == 103.05
    quote(v, 964, bid=109, ask=110)
    state = v.driver.status()["orb_execution_state"]
    assert D(state["bracket"]["average_entry"]) == D("102.55")
    assert D(state["bracket"]["stop"]) == 99
    assert D(state["bracket"]["target"]) == D("109.65")
    assert state["trigger"] is None
    quote(v, 965, bid=109.65, ask=110)
    assert v.driver.status()["orb_execution_state"]["trigger"]["kind"] == "TARGET"
    assert fill(v, 966, bid=109.639, ask=110).fills[0].fill.price == 109.6


def test_trigger_requires_executable_bid_and_latches_across_rebound(governed):
    v, _ = start(governed, budget="10000")
    fill(v, 962)
    quote(v, 963, bid=90, bid_qty=0)
    assert v.driver.status()["orb_execution_state"]["trigger"] is None
    quote(v, 964, bid=98)
    trigger = v.driver.status()["orb_execution_state"]["trigger"]
    assert trigger["kind"] == "STOP"
    assert fill(v, 965, bid=102, ask=103, bid_qty=2).fills[0].fill.quantity == 2
    assert v.driver.status()["orb_execution_state"]["trigger"] == trigger
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 2
    assert fill(v, 966, bid=102, ask=103).fills[0].fill.quantity == 2
    v.driver.decide_captured()
    assert len(v.driver.snapshot()["lifecycle"]["body"]["records"]) == 2


def test_duplicate_book_cannot_refill_and_regressing_book_cannot_trigger(governed):
    v, _ = start(governed, budget="10000")
    fill(v, 962)
    assert v.driver.dispatch("execute_quote", "RELIANCE").fills == ()
    v.source.set(963)
    v.driver.dispatch("process", frame(963, seq=963, event=963, book=961, bid=90))
    assert v.driver.status()["orb_execution_state"]["trigger"] is None
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 4


def test_stop_authority_denies_trigger_exit_and_keeps_actual_position(governed):
    from simulation.paper_dispatcher import DispatchBlocked

    v, _ = start(governed, budget="10000")
    fill(v, 962)
    quote(v, 963, bid=98)
    v.rig.append("STOP", {"reason": "TEST-ONLY stop before bracket fill"})
    v.driver.pulse()
    with pytest.raises(DispatchBlocked):
        fill(v, 964, bid=98)
    assert v.driver.status()["cancellation_confirmed"]
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"]["RELIANCE"]["quantity"] == 4


@pytest.mark.parametrize("exit_quantity", [0, 2])
def test_missing_or_partial_exit_is_truthfully_nonflat_at_deadline(governed, exit_quantity):
    v, _ = start(governed, budget="10000")
    fill(v, 962)
    quote(v, 963, bid=98)
    fill(v, 964, bid=90, bid_qty=exit_quantity)
    for second in (1080, 1140, 1260):
        v.source.set(second)
        v.driver.pulse()
    outcome = v.driver.status()["intraday_outcome"]
    assert outcome["flat_confirmed"] is False
    assert outcome["positions"] == {"RELIANCE": 4 - exit_quantity}


def test_gap_exit_can_exceed_modelled_budget_without_fabricating_stop_price(governed):
    v, _ = start(governed)
    fill(v, 962)
    quote(v, 963, bid=90)
    result = fill(v, 964, bid=80)
    assert result.fills[0].fill.price == 80
    assert D(1000000) - v.driver._session._broker._cash > 20
    assert v.driver.snapshot()["portfolio"]["body"]["holdings"] == {}


def test_slow_cap_calculation_crossing_cutoff_cannot_book_entry(governed, monkeypatch):
    from simulation.fresh_paper_session import PaperSessionBlocked
    from simulation.paper_dispatcher import DispatchBlocked

    v, _ = start(governed, budget="10000")
    quote(v, 962)
    broker = v.driver._session._broker
    original = broker._neutral.legacy_estimate

    def slow(*args, **kwargs):
        value = original(*args, **kwargs)
        v.source.set(1080)
        return value

    monkeypatch.setattr(broker._neutral, "legacy_estimate", slow)
    with pytest.raises((DispatchBlocked, PaperSessionBlocked)):
        v.driver.dispatch("execute_quote", "RELIANCE")
    assert broker.paper_fills == []
    assert broker._cash == D(1000000)


def test_governed_broker_refuses_missing_limits_before_tick_intent(governed):
    from simulation.paper_feed_recovery import _eligible

    v, _ = start(governed)
    quote(v, 962)
    broker = v.driver._session._broker
    tick, _ = _eligible(
        v.driver._session._feed._pipeline, "RELIANCE", at(962), v.rig.config.quote_policy
    )
    before = broker._journal.head
    with pytest.raises(ValueError, match="fill limits"):
        broker.on_tick(tick, now=at(962))
    assert broker._journal.head == before
    assert not broker.paper_fills


@pytest.mark.parametrize("change", [{"provider_id": "OTHER"}, {"venue": "OTHER"}])
def test_book_must_match_frozen_plan_source_and_venue(governed, change):
    from simulation.paper_feed_recovery import _eligible
    from simulation.paper_orb_execution import entry_limits
    from simulation.paper_risk_journal import RiskMemoryError

    v, _ = start(governed)
    quote(v, 962)
    session = v.driver._session
    tick, _ = _eligible(session._feed._pipeline, "RELIANCE", at(962), v.rig.config.quote_policy)
    with pytest.raises(RiskMemoryError, match="pinned source/venue"):
        entry_limits(
            v.components["feature_policy"],
            session._broker,
            session._feed._journal.document,
            replace(tick, **change),
            at(962),
        )


@pytest.mark.parametrize("mutation", ["relax", "omit"])
def test_recovery_rederives_caps_instead_of_trusting_declaration(governed, mutation):
    from copy import deepcopy

    from simulation.paper_feed_journal import decode_input, encode
    from simulation.paper_orb_execution import verify_execution_history
    from simulation.paper_risk_journal import RiskMemoryError

    v, row = start(governed)
    fill(v, 962)
    session = v.driver._session
    doc = deepcopy(session._feed._journal.document)
    intent = next(
        r["body"]["payload"]
        for r in doc["records"]
        if r["body"]["payload"].get("operation") == "EXECUTE"
    )
    value = decode_input(intent["input"])
    if mutation == "relax":
        value["fill_limits"]["buy"][row.sizing.order_request.idempotency_key][
            "max_total_quantity"
        ] = 100
    else:
        value = "RELIANCE"
    intent["input"] = encode(value)
    with pytest.raises(RiskMemoryError, match="fill limits"):
        verify_execution_history(
            v.components["feature_policy"],
            v.rig.config,
            v.rig.model(),
            session._broker._journal._document,
            doc,
        )


@pytest.mark.parametrize("bid", [98, 109])
def test_fresh_python_recovers_latched_bracket_and_partial_exit_without_writes(
    governed, tmp_path, bid
):
    import hashlib
    import json
    import pickle
    import subprocess
    import sys

    from tests.remediation.test_paper_risk_memory import arguments, recover

    v, _ = start(governed, budget="10000")
    fill(v, 962)
    quote(v, 963, bid=bid, ask=110)
    fill(v, 964, bid=102, ask=110, bid_qty=2)
    receipt = v.driver.snapshot()
    requests = list(v.driver._session._broker.request_bindings().values())
    assert v.driver.close()
    args = arguments(as_value(v), receipt, requests)
    checkpoint = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in v.rig.ledger.rglob("*")
        if p.is_file()
    }
    payload = tmp_path / "TEST-ONLY-orb-execution.pkl"
    payload.write_bytes(
        pickle.dumps((v.rig.ledger, v.driver._identity, v.rig.config, v.rig.model(), args))
    )
    script = """
import json, pickle, sys
from simulation.paper_risk_memory import inspect_risk_memory
root, identity, config, model, args = pickle.load(open(sys.argv[1], 'rb'))
v = inspect_risk_memory(root, identity, config, model, **args)
print(json.dumps({'hash': v.evidence_hash, 'orb': json.loads(v.orb_execution),
                  'reopen': v.execution_reopen_allowed}))
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(payload)], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    recovered = recover(as_value(v), receipt, requests)
    state = json.loads(recovered.orb_execution)
    assert state["trigger"]["kind"] == ("STOP" if bid == 98 else "TARGET")
    assert json.loads(result.stdout) == {
        "hash": recovered.evidence_hash,
        "orb": state,
        "reopen": False,
    }
    assert checkpoint == {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in v.rig.ledger.rglob("*")
        if p.is_file()
    }


@pytest.mark.parametrize("change", ["fallback", "slippage", "tick"])
def test_execution_binding_refuses_incompatible_fill_assumptions(governed, change):
    from simulation.paper_startup import bind_paper_configuration

    v, _ = start(governed)
    config, components = v.rig.config, v.components
    if change == "tick":
        from simulation.paper_orb15 import CapturedOrb15Strategy

        p = components["feature_policy"]
        p = replace(p, spec=replace(p.spec, plan=replace(p.spec.plan, tick_size=D(".001"))))
        components = components | {"feature_policy": p, "strategy": CapturedOrb15Strategy(p)}
    else:
        assumptions = (
            {"allow_ltp_fallback": True} if change == "fallback" else {"extra_slippage_bps": D(1)}
        )
        config = replace(config, assumptions=replace(config.assumptions, **assumptions))
    with pytest.raises(ValueError, match="compatible tick, depth and slippage"):
        bind_paper_configuration(config, v.rig.model(), **components)
