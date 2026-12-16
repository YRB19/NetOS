"""Signed single-session loss observation; no authority, fills or booked estimates."""

from decimal import ROUND_FLOOR, Decimal

from shared.costs import TradeType, TransactionSide
from simulation.paper_feed_recovery import _eligible
from simulation.paper_risk_journal import RiskMemoryError

POLICY = "captured-orb-daily-loss-v1"


def initial_daily_loss(policy, config):
    if getattr(policy, "daily_loss_limit", None) is None:
        return None
    return {
        "policy": POLICY,
        "limit_INR": str(policy.daily_loss_limit),
        "baseline_INR": str(config.initial_cash_inr),
        "latched": False,
        "first_breach": None,
        "latest": None,
    }


def observe_daily_loss(policy, config, model, paper, pipeline, now, previous):
    """Cash includes booked fees; a standalone hypothetical exit fee is never booked.

    The whole holding is marked at the best available positive bid, regardless of displayed
    capacity. This is a loss observation, not a claim that all shares can exit at that price.
    A standalone exit estimate may exceed incremental fees on a partially filled exit order.
    """
    ledger = paper.ledger_snapshot()
    positions = {i: q for i, q in ledger["positions"].items() if q}
    if set(positions) - {policy.spec.instrument_id} or any(q < 0 for q in positions.values()):
        raise RiskMemoryError("daily loss requires the bound single long instrument")
    quantity = positions.get(policy.spec.instrument_id, 0)
    price, bid, fee, tick = Decimal(0), None, Decimal(0), None
    if quantity:
        tick, _ = _eligible(pipeline, policy.spec.instrument_id, now, config.quote_policy)
        if tick is None or tick.provider_id != policy.spec.source or tick.venue != policy.venue:
            raise RiskMemoryError("daily loss requires a current bound source book")
        prior = previous["latest"]
        if prior is not None and prior["book_time"] is not None:
            if tick.book_time.isoformat() < prior["book_time"]:
                raise RiskMemoryError("daily loss book time regressed")
        bids = [lv.bid_price for lv in tick.levels if lv.bid_qty > 0 and lv.bid_price > 0]
        if not bids:
            raise RiskMemoryError("daily loss requires a positive executable bid")
        bid = max(bids)
        raw = bid * (1 - config.assumptions.extra_slippage_bps / Decimal(10000))
        size = policy.spec.plan.tick_size
        price = (raw / size).to_integral_value(rounding=ROUND_FLOOR) * size
        if price <= 0:
            raise RiskMemoryError("daily loss mark is not positive")
        fee = model.estimate(TransactionSide.SELL, TradeType.INTRADAY, quantity, price).total_cost
    equity = ledger["cash"] + quantity * price - fee
    loss = Decimal(previous["baseline_INR"]) - equity
    latest = {
        "observed_at": now.isoformat(),
        "cash_INR": str(ledger["cash"]),
        "held_quantity": quantity,
        "bid_INR": None if bid is None else str(bid),
        "marked_price_INR": str(price),
        "estimated_exit_fee_INR": str(fee),
        "equity_INR": str(equity),
        "loss_INR": str(loss),
        "book_time": None if tick is None else tick.book_time.isoformat(),
        "book_ref": None if tick is None else tick.source_ref,
    }
    breached = loss >= policy.daily_loss_limit
    return {
        **previous,
        "latched": previous["latched"] or breached,
        "first_breach": previous["first_breach"] or (latest if breached else None),
        "latest": latest,
    }


def with_daily_loss(execution, daily):
    if daily is None:
        return execution
    trigger = execution["trigger"]
    if daily["latched"]:
        trigger = {"kind": "DAILY_LOSS", "limit_INR": daily["limit_INR"], **daily["first_breach"]}
    return {**execution, "trigger": trigger, "daily_loss": daily}
