"""Explicit reduce-only per-book constraints; no strategy or authority capability."""

from decimal import ROUND_FLOOR, Decimal

from shared.costs.booking import order_cost_accrual
from shared.costs.models import CostInputs, TradeType, TransactionSide

TERMS = {
    "max_total_quantity",
    "stop",
    "target_multiple",
    "stop_slippage_bps",
    "max_gross",
    "cash_reserve",
    "loss_budget",
}


def validate_limits(value):
    if not isinstance(value, dict) or set(value) != {"tick_size", "buy"}:
        raise ValueError("invalid fill limit envelope")
    tick = value["tick_size"]
    if not isinstance(tick, Decimal) or not tick.is_finite() or tick <= 0 or tick % Decimal(".01"):
        raise ValueError("fill tick must be a positive whole number of paise")
    if not isinstance(value["buy"], dict):
        raise ValueError("invalid buy limits")
    for key, terms in value["buy"].items():
        if (
            not isinstance(key, str)
            or not key
            or not isinstance(terms, dict)
            or set(terms) != TERMS
        ):
            raise ValueError("invalid order fill terms")
        if type(terms["max_total_quantity"]) is not int or terms["max_total_quantity"] < 0:
            raise ValueError("invalid fill quantity ceiling")
        for name in TERMS - {"max_total_quantity"}:
            v = terms[name]
            if not isinstance(v, Decimal) or not v.is_finite() or v < 0:
                raise ValueError("invalid monetary fill limit")
        if (
            not all(terms[n] > 0 for n in ("stop", "target_multiple", "max_gross", "loss_budget"))
            or terms["stop_slippage_bps"] >= 10000
        ):
            raise ValueError("invalid positive scenario limits")
    return value


def fits_entry(terms, tick, order, cash, quantity, price, model):
    if quantity <= 0 or price <= terms["stop"]:
        return False
    previous = order.booked_cost
    filled = order.filled
    total = filled + quantity
    if total > terms["max_total_quantity"] or total > order.quantity:
        return False
    turnover = (previous.gross_turnover if previous else Decimal(0)) + quantity * price
    average = turnover / total
    stop = terms["stop"]
    target = ((average + terms["target_multiple"] * (average - stop)) / tick).to_integral_value(
        rounding=ROUND_FLOOR
    ) * tick
    stressed = (stop * (1 - terms["stop_slippage_bps"] / 10000) / tick).to_integral_value(
        rounding=ROUND_FLOOR
    ) * tick
    if not 0 < stressed <= stop < average < target:
        return False
    incremental, cumulative = order_cost_accrual(
        lambda i: model.legacy_estimate(i.side, i.trade_type, i.quantity, i.price),
        CostInputs(
            TransactionSide.BUY, TradeType.INTRADAY, quantity, price, model.schedule_version
        ),
        previous,
    )
    sell = model.estimate(TransactionSide.SELL, TradeType.INTRADAY, total, stressed)
    loss = max(Decimal(0), turnover - total * stressed + cumulative.total_cost + sell.total_cost)
    return (
        loss <= terms["loss_budget"]
        and cash - quantity * price - incremental.total_cost >= terms["cash_reserve"]
        and max(turnover, total * price) <= terms["max_gross"]
    )


def entry_cap(terms, tick, order, cash, price, model):
    """Conservative current-book worst ask; liquidity still independently limits actual fills."""
    low, high = 0, max(0, min(order.quantity, terms["max_total_quantity"]) - order.filled)
    if high and not fits_entry(terms, tick, order, cash, 1, price, model):
        return order.filled
    while low < high:
        mid = (low + high + 1) // 2
        if fits_entry(terms, tick, order, cash, mid, price, model):
            low = mid
        else:
            high = mid - 1
    return order.filled + low
