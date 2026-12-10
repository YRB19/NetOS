"""Exploratory ORB-15 signal/cost screen, never an execution or backtest path.

Consumes canonical observations through the existing availability ledger. Reference
prices and quantities are hypothetical; no fills, portfolio, orders or P&L are produced.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from decimal import ROUND_FLOOR, Decimal

from research.contamination.point_in_time import AvailabilityBasis, AvailabilityLedger
from shared.costs.calculator import CostModel
from shared.costs.models import CostInputs, TradeType, TransactionSide
from shared.versioning.content_hash import hash_json_stable

VERSION = "orb15-feasibility-v1"
MINUTE = timedelta(minutes=1)
BPS = Decimal("10000")


@dataclass(frozen=True)
class ScreenPlan:
    """Explicit research assumptions, independent of any operator risk configuration."""

    capital: Decimal
    position_fraction: Decimal
    cash_reserve: Decimal
    modelled_loss_budget: Decimal
    target_multiple: Decimal
    sizing_slippage_bps: Decimal
    scenario_slippage_bps: tuple[Decimal, ...]
    tick_size: Decimal
    delivery_lag_seconds: int
    cost_schedule_version: str

    def __post_init__(self) -> None:
        for name in (
            "capital",
            "position_fraction",
            "cash_reserve",
            "modelled_loss_budget",
            "target_multiple",
            "sizing_slippage_bps",
            "tick_size",
        ):
            value = getattr(self, name)
            if not isinstance(value, Decimal) or not value.is_finite():
                raise ValueError(f"{name} must be a finite Decimal")
        if self.capital <= 0 or not 0 < self.position_fraction <= 1:
            raise ValueError("positive capital and position fraction in (0, 1] required")
        if not 0 <= self.cash_reserve < self.capital:
            raise ValueError("cash reserve must be in [0, capital)")
        if not 0 < self.modelled_loss_budget <= self.capital or self.target_multiple <= 0:
            raise ValueError("positive bounded loss budget and target multiple required")
        if self.tick_size <= 0 or not 0 <= self.sizing_slippage_bps < BPS:
            raise ValueError("positive tick and sizing slippage in [0, 10000) required")
        if (
            not self.scenario_slippage_bps
            or any(
                not isinstance(x, Decimal) or not x.is_finite() or not 0 <= x < BPS
                for x in self.scenario_slippage_bps
            )
            or self.sizing_slippage_bps not in self.scenario_slippage_bps
        ):
            raise ValueError("explicit finite slippage scenarios must include sizing stress")
        if type(self.delivery_lag_seconds) is not int or not 0 <= self.delivery_lag_seconds < 60:
            raise ValueError("delivery lag must be an integer in [0, 60) seconds")
        if not isinstance(self.cost_schedule_version, str) or not self.cost_schedule_version:
            raise ValueError("explicit cost schedule required")


def _utc(value: datetime) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ValueError("session and decision times must be UTC-aware")


def _floor_tick(value: Decimal, tick: Decimal) -> Decimal:
    return (value / tick).to_integral_value(rounding=ROUND_FLOOR) * tick


def _scenario(
    quantity: int,
    reference: Decimal,
    exit_reference: Decimal,
    bps: Decimal,
    plan: ScreenPlan,
    costs: CostModel,
) -> dict:
    # Deliberately unrounded adverse prices: scenarios are not tick-valid fills.
    buy = reference * (1 + bps / BPS)
    sell = exit_reference * (1 - bps / BPS)
    estimates = [
        costs.estimate(
            CostInputs(side, TradeType.INTRADAY, quantity, price, plan.cost_schedule_version)
        )
        for side, price in ((TransactionSide.BUY, buy), (TransactionSide.SELL, sell))
    ]
    fees = sum((x.total_cost for x in estimates), Decimal(0))
    return {
        "slippage_bps_per_side": bps,
        "hypothetical_buy_price": buy,
        "hypothetical_sell_price": sell,
        "buy_cost": asdict(estimates[0]),
        "sell_cost": asdict(estimates[1]),
        "fees": fees,
        "hypothetical_net_change_INR": quantity * (sell - buy) - fees,
    }


def screen_session(
    ledger: AvailabilityLedger,
    *,
    instrument_id: str,
    source: str,
    session_open: datetime,
    last_signal_close: datetime,
    as_of: datetime,
    plan: ScreenPlan,
    costs: CostModel,
    entry_rule: str = "BREAKOUT",
) -> dict:
    """Inspect the first close above a fixed 15-minute range on an explicit session.

    Caller supplies a qualified regular-session calendar and BAR_START semantics.
    Resolve each minute at its own close + lag; freeze that version. A missing,
    late, adjusted, off-tick or zero-volume required minute blocks the day. Never
    retrospectively fill a gap with a later revision or assume a past-open fill.
    """
    if entry_rule not in {"BREAKOUT", "FIRST_POST_RANGE_CLOSE"}:
        raise ValueError("unsupported explicit entry rule")
    for value in (session_open, last_signal_close, as_of):
        _utc(value)
    if not instrument_id or not source:
        raise ValueError("instrument and source required")
    if any(t.second or t.microsecond for t in (session_open, last_signal_close)):
        raise ValueError("bar boundaries must align to a minute")
    if not session_open + 16 * MINUTE <= last_signal_close < session_open + timedelta(hours=6):
        raise ValueError("signal window must include minute 16 and end within six hours")
    # Validate the explicitly selected schedule even on a no-signal day.
    costs.estimate(
        CostInputs(
            TransactionSide.BUY, TradeType.INTRADAY, 0, Decimal(0), plan.cost_schedule_version
        )
    )
    consumed: list[dict] = []
    report: dict = {
        "schema": VERSION,
        "research_only": True,
        "execution_authorized": False,
        "profitability_established": False,
        "backtest_performed": False,
        "evidence_class": "UNVERIFIED_INPUT_FEASIBILITY",
        "instrument_id": instrument_id,
        "source": source,
        "session_open": session_open,
        "last_signal_close": last_signal_close,
        "as_of": as_of,
        "plan": asdict(plan),
        "signal": None,
    }

    if entry_rule != "BREAKOUT":
        report.update(schema="first-post-range-close-feasibility-v1", entry_rule=entry_rule)

    def finish(status: str, reason: str) -> dict:
        return {
            **report,
            "status": status,
            "reason": reason,
            "consumed_observations": consumed,
            "consumed_prefix_sha256": hash_json_stable(consumed),
        }

    highs: list[Decimal] = []
    lows: list[Decimal] = []
    start = session_open
    while start + MINUTE <= last_signal_close:
        decision = start + MINUTE + timedelta(seconds=plan.delivery_lag_seconds)
        if decision > as_of:
            return finish("AWAITING_DATA", "declared decision time has not been reached")
        bar = ledger.resolve_one(instrument_id, start, decision)
        if bar is None:
            return finish("BLOCKED", f"required minute unavailable: {start.isoformat()}")
        # The existing ledger chooses the highest visible revision. Retain its
        # availability evidence, never substitute ingestion_time or final vintage.
        observed = max(
            (
                o
                for o in ledger.observations
                if o.key == (instrument_id, start)
                and o.available_at is not None
                and o.available_at <= decision
            ),
            key=lambda o: o.revision,
        )
        assert observed.available_at is not None
        _utc(observed.available_at)
        prices = [Decimal(str(getattr(bar, name))) for name in ("open", "high", "low", "close")]
        if (
            observed.basis is AvailabilityBasis.UNKNOWN
            or observed.available_at < start + MINUTE
            or bar.source != source
            or bar.adjusted is not False
            or bar.volume <= 0
            or any(price % plan.tick_size for price in prices)
        ):
            return finish("BLOCKED", f"invalid finalized as-traded minute: {start.isoformat()}")
        consumed.append(
            {
                "market_data": asdict(bar),
                "revision": observed.revision,
                "available_at": observed.available_at,
                "basis": observed.basis.value,
            }
        )
        if start < session_open + 15 * MINUTE:
            highs.append(prices[1])
            lows.append(prices[2])
        elif prices[3] > max(highs) or entry_rule == "FIRST_POST_RANGE_CLOSE":
            reference, stop = prices[3], min(lows)
            if stop >= reference or max(highs) == min(lows):
                return finish("BLOCKED", "degenerate opening range")
            target = _floor_tick(
                reference + plan.target_multiple * (reference - stop), plan.tick_size
            )

            def fits(quantity: int, reference: Decimal = reference, stop: Decimal = stop) -> bool:
                scenario = _scenario(
                    quantity, reference, stop, plan.sizing_slippage_bps, plan, costs
                )
                turnover = quantity * scenario["hypothetical_buy_price"]
                return (
                    turnover <= plan.capital * plan.position_fraction
                    and turnover + scenario["buy_cost"]["total_cost"]
                    <= plan.capital - plan.cash_reserve
                    and -scenario["hypothetical_net_change_INR"] <= plan.modelled_loss_budget
                )

            low, high = 0, int(plan.capital / reference)
            while low < high:
                mid = (low + high + 1) // 2
                if fits(mid):
                    low = mid
                else:
                    high = mid - 1
            report["signal"] = {
                "decision_at": decision,
                "range_high": max(highs),
                "range_low": stop,
                "reference_close": reference,
                "stop_reference": stop,
                "target_reference": target,
                "hypothetical_quantity": low,
                "is_order_or_fill": False,
                "stop_scenarios": [
                    _scenario(low, reference, stop, b, plan, costs)
                    for b in plan.scenario_slippage_bps
                ],
                "target_scenarios": [
                    _scenario(low, reference, target, b, plan, costs)
                    for b in plan.scenario_slippage_bps
                ],
            }
            return finish(
                "CANDIDATE" if low else "UNAFFORDABLE",
                (
                    "first breakout; reference-price feasibility only; next-price sizing required"
                    if entry_rule == "BREAKOUT"
                    else "fixed first post-range close; next-price sizing required"
                ),
            )
        start += MINUTE
    return finish("NO_SIGNAL", "no strict close above the first fifteen-minute high")
