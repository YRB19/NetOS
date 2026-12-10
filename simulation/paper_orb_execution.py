"""Pure captured-book ORB execution derivation; no operator or broker capability returned."""

from dataclasses import fields
from decimal import ROUND_CEILING, Decimal

from data.features.universe import make_permitted_universe
from data.live.quote import CandleObservation, DepthLevel, QuoteObservation
from domain.models.enums import OrderState
from research.orb15 import floor_tick
from risk_execution.broker.adapters.durable_paper import _replay
from risk_execution.broker.adapters.paper_internal import InternalPaperBroker
from risk_execution.broker.fill_limits import entry_cap, validate_limits
from risk_execution.broker.paper_journal import unpack_input
from simulation.multi_market.paper_feed import quote_to_tick
from simulation.paper_feed_journal import decode_input, encode
from simulation.paper_risk_journal import RiskMemoryError
from simulation.paper_settlement import digest


def _decoded_output(value):
    if isinstance(value, dict) and set(value) == {"dataclass", "fields"}:
        cls = {
            "QuoteObservation": QuoteObservation,
            "DepthLevel": DepthLevel,
            "CandleObservation": CandleObservation,
        }[value["dataclass"]]
        if set(value["fields"]) != {f.name for f in fields(cls)}:
            raise RiskMemoryError("invalid captured quote schema")
        return cls(**{k: _decoded_output(v) for k, v in value["fields"].items()})
    if isinstance(value, dict) and set(value) in ({"tuple"}, {"list"}):
        name = next(iter(value))
        items = [_decoded_output(v) for v in value[name]]
        return tuple(items) if name == "tuple" else items
    return decode_input(value)


def frozen_signal(policy, feed, now):
    _, evidence = policy.build(feed, make_permitted_universe({policy.spec.instrument_id}, now), now)
    signal = evidence["screen"]["signal"]
    if signal is None:
        raise RiskMemoryError("execution lacks frozen ORB signal")
    return {"range_low": Decimal(signal["range_low"])}


def execution_state(policy, paper, broker_document, feed_document, now):
    fills = {r.fill_id: r for r in paper.paper_fills}
    if not fills:
        return {"trigger": None, "bracket": None}
    indexed = []
    for i in range(0, len(broker_document["records"]), 2):
        intent = broker_document["records"][i]["body"]["payload"]
        if intent["operation"] != "TICK":
            continue
        result = broker_document["records"][i + 1]["body"]["payload"]["result"]
        for row in result["tuple"]:
            fid = row["fields"]["fill"]["fields"]["fill_id"]
            if fid in fills:
                indexed.append((i + 2, fills[fid]))
    signal = frozen_signal(policy, feed_document, now)
    trigger, bracket, seen, aliases = None, None, set(), {}
    latest = None
    for i in range(0, len(feed_document["records"]), 2):
        intent = feed_document["records"][i]["body"]["payload"]
        effect = feed_document["records"][i + 1]["body"]["payload"]
        if intent["operation"] != "PROCESS" or effect["result"] is None:
            continue
        result = effect["result"]
        if result.get("dataclass") != "MapResult":
            continue
        available_fills = [f for seq, f in indexed if seq <= intent["broker_head"]["sequence"]]
        bought = [f for f in available_fills if f.side == "BUY"]
        held = sum(f.quantity if f.side == "BUY" else -f.quantity for f in available_fills)
        for raw in result["fields"]["quotes"]["list"]:
            quote = _decoded_output(raw)
            if quote.instrument_id != policy.spec.instrument_id:
                continue
            if quote.provider_id != policy.spec.source or quote.venue != policy.venue:
                continue
            try:
                tick = quote_to_tick(
                    quote, policy=paper.paper_config.quote_policy, now=decode_input(intent["now"])
                )
            except ValueError:
                continue
            identity = tick.liquidity_identity()
            for name, value in (("ref", tick.source_ref), ("frame", tick.frame_sha256)):
                key = (name, value)
                if value and key in aliases and aliases[key] != identity:
                    raise RiskMemoryError("conflicting ORB trigger book alias")
                aliases[key] = identity
            if identity in seen or (latest is not None and tick.book_time < latest):
                continue
            seen.add(identity)
            latest = tick.book_time
            if not bought or held <= 0 or tick.available_time <= bought[-1].fill_time:
                continue
            quantity = sum(f.quantity for f in bought)
            average = sum((f.fill_price * f.quantity for f in bought), Decimal(0)) / quantity
            stop, target = policy.spec.bracket(average, signal)
            bracket = {"average_entry": str(average), "stop": str(stop), "target": str(target)}
            bids = [lv.bid_price for lv in tick.levels if lv.bid_qty > 0 and lv.bid_price > 0]
            if not bids:
                continue
            bid = bids[0]
            kind = "STOP" if bid <= stop else "TARGET" if bid >= target else None
            if trigger is None and kind is not None:
                trigger = {
                    "kind": kind,
                    "feed_sequence": i + 1,
                    "quote_ref": tick.source_ref,
                    "bid": str(bid),
                    **bracket,
                }
    return {"trigger": trigger, "bracket": bracket}


def entry_limits(policy, paper, feed_document, tick, now):
    if (
        tick.instrument_id != policy.spec.instrument_id
        or tick.provider_id != policy.spec.source
        or tick.venue != policy.venue
    ):
        raise RiskMemoryError("ORB book differs from pinned source/venue/instrument")
    plan = policy.spec.plan
    limits = {"tick_size": plan.tick_size, "buy": {}}
    pending = [
        o
        for o in paper._orders.values()
        if o.request.side.value == "BUY"
        and o.request.instrument_id == tick.instrument_id
        and o.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
    ]
    if len(pending) > 1:
        raise RiskMemoryError("ORB execution requires exactly one entry attempt")
    if not pending:
        return limits
    signal = frozen_signal(policy, feed_document, now)
    stop = floor_tick(signal["range_low"], plan.tick_size)
    for order in pending:
        ceiling = order.quantity
        for i in range(0, len(feed_document["records"]), 2):
            intent = feed_document["records"][i]["body"]["payload"]
            if intent["operation"] != "EXECUTE":
                continue
            value = decode_input(intent["input"])
            if isinstance(value, dict):
                previous = value["fill_limits"]["buy"].get(order.request.idempotency_key)
                if previous is not None:
                    ceiling = min(ceiling, previous["max_total_quantity"])
        terms = {
            "max_total_quantity": ceiling,
            "stop": stop,
            "target_multiple": plan.target_multiple,
            "stop_slippage_bps": plan.sizing_slippage_bps,
            "max_gross": plan.capital * plan.position_fraction,
            "cash_reserve": plan.cash_reserve,
            "loss_budget": plan.modelled_loss_budget,
        }
        asks = [lv.ask_price for lv in tick.levels if lv.ask_qty > 0 and lv.ask_price > 0]
        if asks:
            price = max(asks) * (1 + paper.paper_config.assumptions.extra_slippage_bps / 10000)
            price = (price / plan.tick_size).to_integral_value(
                rounding=ROUND_CEILING
            ) * plan.tick_size
            terms["max_total_quantity"] = entry_cap(
                terms, plan.tick_size, order, paper._cash, price, paper._neutral
            )
        limits["buy"][order.request.idempotency_key] = terms
    return validate_limits(limits)


def verify_execution_history(policy, config, model, broker_document, feed_document):
    """Recompute every declared envelope at its original pre-fill boundary."""
    paper, bi = InternalPaperBroker(config, model), 0
    for i in range(0, len(feed_document["records"]), 2):
        intent = feed_document["records"][i]["body"]["payload"]
        while bi < intent["broker_head"]["sequence"]:
            op = broker_document["records"][bi]["body"]["payload"]
            _replay(paper, op["operation"], unpack_input(op["input"]))
            bi += 2
        if intent["operation"] != "EXECUTE":
            continue
        value = decode_input(intent["input"])
        if not isinstance(value, dict) or set(value) != {"instrument_id", "fill_limits"}:
            raise RiskMemoryError("governed ORB execution lacks fill limits")
        after = feed_document["records"][i + 1]["body"]["payload"]["broker_head"]["sequence"]
        if after != bi + 2:
            raise RiskMemoryError("governed ORB execution lacks exact broker tick")
        op = broker_document["records"][bi]["body"]["payload"]
        payload = unpack_input(op["input"])
        if op["operation"] != "TICK":
            raise RiskMemoryError("governed ORB execution lacks tick")
        prefix = {**feed_document, "records": feed_document["records"][:i]}
        state = execution_state(
            policy,
            paper,
            {**broker_document, "records": broker_document["records"][:bi]},
            prefix,
            decode_input(intent["now"]),
        )
        if state["trigger"] is not None and any(
            o.request.side.value == "BUY"
            and o.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
            for o in paper._orders.values()
        ):
            raise RiskMemoryError("ORB trigger leaves an active entry")
        expected = entry_limits(policy, paper, prefix, payload["tick"], decode_input(intent["now"]))
        if digest(encode(value["fill_limits"])) != digest(encode(expected)):
            raise RiskMemoryError("ORB fill limits differ from captured budgets/ceiling")
