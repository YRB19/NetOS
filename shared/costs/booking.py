"""Versioned simulation booking policy; the historical rate calculator is unchanged.

All six schedule components accrue per order on exact executed turnover. Round each
cumulative component using the pinned calculator, then book only its increase. This
is an explicit simulation convention, not a broker contract-note/daily fee model.
"""

from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal

from .models import CostEstimate, CostInputs

ORDER_COST_BOOKING_POLICY = "india-order-cumulative-components-v1"
COMPONENTS = ("brokerage", "stt", "exchange_txn_charges", "sebi_charges", "gst", "stamp_duty")


def order_cost_accrual(
    estimate: Callable[[CostInputs], CostEstimate],
    inputs: CostInputs,
    previous: CostEstimate | None,
) -> tuple[CostEstimate, CostEstimate]:
    """Return (increment, cumulative); callers commit cumulative only after booking.

    Quantity 1 with exact summed turnover avoids a rounded cumulative average price.
    The India calculator depends on turnover, side and trade type, not share count.
    Only executed fills enter this calculation; cancellation incurs no further fee.
    """
    if inputs.quantity <= 0:
        raise ValueError("fee accrual requires an executed positive quantity")
    if previous is not None and (
        previous.schedule_version != inputs.schedule_version
        or previous.side is not inputs.side
        or previous.trade_type is not inputs.trade_type
    ):
        raise ValueError("order fee scope changed")
    turnover = inputs.gross_turnover + (
        previous.gross_turnover if previous is not None else Decimal(0)
    )
    cumulative = estimate(replace(inputs, quantity=1, price=turnover))
    amounts = {
        name: getattr(cumulative, name) - (getattr(previous, name) if previous else Decimal(0))
        for name in COMPONENTS
    }
    if any(not value.is_finite() or value < 0 for value in amounts.values()):
        raise ValueError("order fee accrual must have finite nonnegative increments")
    increment = replace(
        cumulative,
        gross_turnover=inputs.gross_turnover,
        **amounts,
        total_cost=sum(amounts.values(), Decimal(0)),
        schedule_notes={
            **cumulative.schedule_notes,
            "order_cost_booking_policy": ORDER_COST_BOOKING_POLICY,
            "order_executed_turnover": str(turnover),
            "order_cumulative_cost": str(cumulative.total_cost),
        },
    )
    return increment, cumulative
