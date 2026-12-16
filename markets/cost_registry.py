"""Lane -> neutral cost model (Slice 13C, ADR-30). Enforces market/currency isolation for costs."""

from __future__ import annotations

from decimal import Decimal

from markets.lane import LANE_SPECS, MarketLane
from markets.us_costs import (
    US_EQUITY_SCHEDULE_V1_UNVERIFIED,
    UsEquityCostSchedule,
    estimate_us_cost,
)
from shared.costs.models import TradeType, TransactionSide
from shared.costs.neutral import (
    ComponentCategory,
    CostComponent,
    IndiaNeutralCostModel,
    JurisdictionCostModel,
    NeutralCostBreakdown,
)


class CostJurisdictionMismatch(ValueError):  # noqa: N818
    pass


class UsNeutralCostModel:
    """Neutral wrapper over the standalone US schedule. The schedule is UNVERIFIED (ADR-25);\
 nothing here
    changes that, and no slippage/impact/tax is modelled."""

    jurisdiction = "US"
    currency = "USD"

    def __init__(self, schedule: UsEquityCostSchedule = US_EQUITY_SCHEDULE_V1_UNVERIFIED):
        self._s = schedule
        self.schedule_version, self.schedule_verified = schedule.version_id, schedule.verified

    def estimate(
        self, side: TransactionSide, trade_type: TradeType, quantity: int, price: Decimal
    ) -> NeutralCostBreakdown:
        e = estimate_us_cost(side.value, quantity, price, self._s)
        comps = (
            CostComponent("US_COMMISSION", ComponentCategory.BROKERAGE, e.commission),
            CostComponent("US_SEC_FEE", ComponentCategory.REGULATORY_FEE, e.sec_fee),
            CostComponent("US_FINRA_TAF", ComponentCategory.REGULATORY_FEE, e.finra_taf),
        )
        return NeutralCostBreakdown(
            "US",
            "USD",
            e.schedule_version,
            e.verified,
            side,
            trade_type,
            quantity,
            Decimal(price),
            e.gross_turnover,
            comps,
            e.total_cost,
            dict(self._s.notes),
        )


def neutral_cost_model(
    lane: MarketLane, schedule_version: str | None = None
) -> JurisdictionCostModel:
    """The ONLY sanctioned way to get a cost model for a lane. A schedule can never cross lanes."""
    spec = LANE_SPECS[lane]
    if lane is MarketLane.IN_EQUITIES:
        model = IndiaNeutralCostModel(schedule_version or spec.cost_schedule_id)
        if model.jurisdiction != "IN" or model.currency != spec.currency:
            raise CostJurisdictionMismatch("India cost model currency does not match the lane")
        return model
    if schedule_version not in (None, US_EQUITY_SCHEDULE_V1_UNVERIFIED.version_id):
        raise CostJurisdictionMismatch(f"unknown US cost schedule {schedule_version!r}")
    return UsNeutralCostModel()


def internal_execution_integrated(lane: MarketLane) -> bool:
    """Whether the lane's internal paper path is integrated with a neutral cost model + paper\
 broker.
    India: True from Slice 13C. US: False (schedule unverified, no US internal broker; 13F)."""
    return lane is MarketLane.IN_EQUITIES


def cost_schedule_fully_verified(lane: MarketLane) -> bool:
    """Always False today, honestly: India brokerage is an assumption, BSE exchange charges and\
 the full GST
    base are unverified (roadmap invariant 7); the US schedule is wholly unverified.\
 `schedule_verified` on a
    neutral model means 'statutory components verified', NOT 'fully verified'."""
    return False
