"""Jurisdiction-neutral cost breakdown (Slice 13C, ADR-30).

A breakdown is an ordered tuple of NAMED components (code, category, amount) instead of\
 India-shaped
fields, so a US fee structure never has to be relabelled as STT/SEBI/GST/stamp duty. Components\
 are
never silently omitted: a component that does not apply on this side/trade type is present with\
 amount 0.

This module wraps the existing, unchanged India calculator: the neutral total MUST equal the\
 legacy
`CostEstimate.total_cost` to the paisa (asserted at construction, so V1/V2 historical results\
 cannot drift).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Protocol

from shared.versioning.content_hash import hash_json_stable

from .calculator import CostModel
from .models import CostEstimate, CostInputs, TradeType, TransactionSide


class ComponentCategory(str, Enum):  # noqa: UP042
    BROKERAGE = "BROKERAGE"
    TRANSACTION_TAX = "TRANSACTION_TAX"
    EXCHANGE_FEE = "EXCHANGE_FEE"
    REGULATORY_FEE = "REGULATORY_FEE"
    INDIRECT_TAX = "INDIRECT_TAX"
    STAMP_DUTY = "STAMP_DUTY"


@dataclass(frozen=True)
class CostComponent:
    code: str  # jurisdiction-prefixed, e.g. IN_STT, US_SEC_FEE
    category: ComponentCategory
    amount: Decimal

    def __post_init__(self) -> None:
        if (
            not self.code
            or not isinstance(self.amount, Decimal)
            or not self.amount.is_finite()
            or self.amount < 0
        ):
            raise ValueError("component needs a code and a finite, non-negative Decimal amount")


@dataclass(frozen=True)
class NeutralCostBreakdown:
    jurisdiction: str  # "IN" | "US"
    currency: str  # "INR" | "USD"
    schedule_version: str
    schedule_verified: bool
    side: TransactionSide
    trade_type: TradeType
    quantity: int
    price: Decimal
    gross_turnover: Decimal
    components: tuple[CostComponent, ...]
    total_cost: Decimal
    notes: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.component_total() != self.total_cost:
            raise ValueError("total_cost must equal the exact sum of components")
        codes = [c.code for c in self.components]
        if len(codes) != len(set(codes)):
            raise ValueError("duplicate component codes")

    def component_total(self) -> Decimal:
        return sum((c.amount for c in self.components), Decimal("0"))

    def amount(self, code: str) -> Decimal:
        for c in self.components:
            if c.code == code:
                return c.amount
        raise KeyError(code)


class JurisdictionCostModel(Protocol):
    jurisdiction: str
    currency: str
    schedule_version: str
    schedule_verified: bool

    def estimate(
        self, side: TransactionSide, trade_type: TradeType, quantity: int, price: Decimal
    ) -> NeutralCostBreakdown: ...


_IN_MAP = (
    ("IN_BROKERAGE", ComponentCategory.BROKERAGE, "brokerage"),
    ("IN_STT", ComponentCategory.TRANSACTION_TAX, "stt"),
    ("IN_EXCHANGE_TXN", ComponentCategory.EXCHANGE_FEE, "exchange_txn_charges"),
    ("IN_SEBI_TURNOVER", ComponentCategory.REGULATORY_FEE, "sebi_charges"),
    ("IN_GST", ComponentCategory.INDIRECT_TAX, "gst"),
    ("IN_STAMP_DUTY", ComponentCategory.STAMP_DUTY, "stamp_duty"),
)


def india_breakdown_from_estimate(
    est: CostEstimate, quantity: int, price: Decimal, verified: bool
) -> NeutralCostBreakdown:
    return NeutralCostBreakdown(
        "IN",
        "INR",
        est.schedule_version,
        verified,
        est.side,
        est.trade_type,
        quantity,
        Decimal(price),
        est.gross_turnover,
        tuple(CostComponent(code, cat, getattr(est, attr)) for code, cat, attr in _IN_MAP),
        est.total_cost,
        dict(est.schedule_notes),
    )


class IndiaNeutralCostModel:
    """Neutral view of the existing India calculator for ONE pinned schedule version. Never\
 recomputes rates."""

    jurisdiction = "IN"
    currency = "INR"

    def __init__(self, schedule_version: str, model: CostModel | None = None):
        self._model = model or CostModel()
        self.schedule_version = schedule_version
        self.schedule_verified = bool(self._model._registry.get(schedule_version).verified)  # noqa: SLF001

    def estimate(
        self, side: TransactionSide, trade_type: TradeType, quantity: int, price: Decimal
    ) -> NeutralCostBreakdown:
        est = self._model.estimate(
            CostInputs(side, trade_type, quantity, price, self.schedule_version)
        )
        return india_breakdown_from_estimate(est, quantity, Decimal(price), self.schedule_verified)

    def legacy_estimate(
        self, side: TransactionSide, trade_type: TradeType, quantity: int, price: Decimal
    ) -> CostEstimate:
        return self._model.estimate(
            CostInputs(side, trade_type, quantity, price, self.schedule_version)
        )

    def schedule_content_hash(self) -> str:
        """Bind actual pinned rates/notes, including caller-supplied test registries."""
        return hash_json_stable(asdict(self._model._registry.get(self.schedule_version)))
