"""Read-only pending exposure from jointly reconciled paper evidence (ADR-44).

Current marks are explicit inputs, not recovered prices or proof of feed readiness.
The reservation convention matches the existing risk engine and whole-book sizer.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from domain.models.enums import Action, OrderState
from domain.models.order import TERMINAL_STATES
from risk_execution.broker.interface import broker_order_id_for_idempotency_key
from risk_execution.broker.paper_journal import JournalHead
from risk_execution.order_lifecycle import SubmissionStatus
from risk_execution.risk_engine.context import PendingIntent

POLICY = "reconciled-paper-pending-buys-v1"
ZERO = Decimal(0)


class ReservationError(RuntimeError):
    """Pending risk is unproven; no execution permission follows from accounting."""


@dataclass(frozen=True)
class ReferenceMark:
    price: Decimal
    available_time: datetime
    evidence_id: str


@dataclass(frozen=True)
class OrderReservation:
    key: str
    approval_id: str
    instrument_id: str
    side: Action
    state: OrderState
    quantity: int
    filled_quantity: int
    reserved_quantity: int


@dataclass(frozen=True)
class InstrumentReservation:
    instrument_id: str
    held_quantity: int
    pending_buy_qty: int
    pending_sell_qty: int
    mark: ReferenceMark

    @property
    def sellable_quantity(self) -> int:
        return self.held_quantity - self.pending_sell_qty


@dataclass(frozen=True)
class PendingReservations:
    evaluated_at: datetime
    max_price_age: timedelta
    broker_head: JournalHead
    settlement_head: JournalHead
    orders: tuple[OrderReservation, ...]
    instruments: tuple[InstrumentReservation, ...]
    cash: Decimal
    pending_buy_notional: Decimal
    gross_exposure: Decimal
    active_halt_ids: tuple[str, ...]
    policy: str = POLICY
    execution_reopen_allowed: bool = False

    @property
    def cash_after_buy_reservations(self) -> Decimal:
        return self.cash - self.pending_buy_notional

    @property
    def pending_intents(self) -> tuple[PendingIntent, ...]:
        return tuple(
            PendingIntent(order.instrument_id, order.side, order.reserved_quantity)
            for order in self.orders
            if order.reserved_quantity
        )

    def sizing_reservations(self, instrument_id: str) -> dict:
        """Only reservation fields; full approval/config/feed context remains required."""
        row = next((r for r in self.instruments if r.instrument_id == instrument_id), None)
        return {
            "pending_buy_qty": row.pending_buy_qty if row else 0,
            "pending_sell_qty": row.pending_sell_qty if row else 0,
            "pending_buy_notional": self.pending_buy_notional,
        }


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ReservationError("reservation timestamps must be aware UTC")


def _quantity(value):
    if type(value) not in (int, float) or not Decimal(str(value)).is_finite():
        raise ReservationError("invalid whole-share quantity")
    if value < 0 or value != int(value):
        raise ReservationError("invalid whole-share quantity")
    return int(value)


def reconstruct_reservations(
    records,
    statuses,
    bindings,
    ledger,
    halts,
    *,
    broker_head,
    settlement_head,
    reference_marks,
    evaluated_at,
    max_price_age,
):
    """Internal composition helper; inputs must come from joint settlement recovery.

    No state is written, no halt is cleared, and no approval or execution is issued.
    Even rejected/cancelled orders must match retained evidence before release.
    """
    try:
        return _reconstruct(
            records,
            statuses,
            bindings,
            ledger,
            halts,
            broker_head=broker_head,
            settlement_head=settlement_head,
            reference_marks=reference_marks,
            evaluated_at=evaluated_at,
            max_price_age=max_price_age,
        )
    except ReservationError:
        raise
    except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError) as exc:
        raise ReservationError("pending evidence is incomplete or inconsistent") from exc


def _reconstruct(
    records,
    statuses,
    bindings,
    ledger,
    halts,
    *,
    broker_head,
    settlement_head,
    reference_marks,
    evaluated_at,
    max_price_age,
):
    _utc(evaluated_at)
    if not isinstance(max_price_age, timedelta) or max_price_age <= timedelta(0):
        raise ReservationError("positive explicit mark age is required")
    local = {r.key: r for r in records}
    if len(local) != len(records) or len({r.approval_id for r in records}) != len(records):
        raise ReservationError("duplicate order/approval evidence")
    if any(key not in local or local[key].request != request for key, request in bindings.items()):
        raise ReservationError("broker request is missing original lifecycle evidence")
    expected_statuses = {broker_order_id_for_idempotency_key(key) for key in bindings}
    if set(statuses) != expected_statuses:
        raise ReservationError("broker status/binding evidence mismatch")
    buy, sell, orders = {}, {}, []
    for r in sorted(records, key=lambda r: r.key):
        q = r.request
        quantity, filled = _quantity(q.quantity), _quantity(r.filled_qty)
        if (
            quantity <= 0
            or filled > quantity
            or r.approval_id != q.risk_decision_id
            or not isinstance(q.side, Action)
            or q.side not in (Action.BUY, Action.SELL)
            or r.quarantined
            or r.unresolved_reason
        ):
            raise ReservationError("unresolved or inconsistent lifecycle quantity/approval")
        if r.key not in bindings:
            if not (
                r.order.broker_order_id is None
                and filled == 0
                and r.order.state is OrderState.REJECTED
                and r.submission
                in (
                    SubmissionStatus.ABSENT_AT_BROKER,
                    SubmissionStatus.REJECTED_BY_BROKER,
                )
            ):
                raise ReservationError("unconfirmed order cannot release its reservation")
        else:
            st = statuses[broker_order_id_for_idempotency_key(r.key)]
            if (
                st.broker_order_id != r.order.broker_order_id
                or st.order_id != r.order.order_id
                or st.state is not r.order.state
                or _quantity(st.quantity) != quantity
                or _quantity(st.filled_quantity) != filled
                or _quantity(st.remaining_quantity) != quantity - filled
                or r.submission
                not in (
                    SubmissionStatus.ACCEPTED,
                    SubmissionStatus.RECONCILED_FROM_BROKER,
                    SubmissionStatus.REJECTED_BY_BROKER,
                )
            ):
                raise ReservationError("broker/lifecycle remainder evidence mismatch")
        if r.order.state not in TERMINAL_STATES | {
            OrderState.ACKNOWLEDGED,
            OrderState.PARTIALLY_FILLED,
        }:
            raise ReservationError("unresolved order cannot release its reservation")
        if (r.order.state is OrderState.FILLED) != (filled == quantity):
            # A completely filled order cannot simultaneously have a cancelled remainder.
            raise ReservationError("terminal fill quantity mismatch")
        remainder = 0 if r.order.state in TERMINAL_STATES else quantity - filled
        totals = buy if q.side is Action.BUY else sell
        totals[q.instrument_id] = totals.get(q.instrument_id, 0) + remainder
        orders.append(
            OrderReservation(
                r.key,
                r.approval_id,
                q.instrument_id,
                q.side,
                r.order.state,
                quantity,
                filled,
                remainder,
            )
        )
    cash = ledger["cash"]
    if not isinstance(cash, Decimal) or not cash.is_finite() or cash < 0:
        raise ReservationError("invalid reconciled cash")
    held = {key: _quantity(qty) for key, qty in ledger["positions"].items()}
    instruments, notional, gross = [], ZERO, ZERO
    needed = set(held) | {i for i in buy if buy[i]} | {i for i in sell if sell[i]}
    for instrument in sorted(needed):
        mark = reference_marks.get(instrument)
        if not isinstance(mark, ReferenceMark):
            raise ReservationError(f"missing reference mark for {instrument}")
        _utc(mark.available_time)
        if (
            not isinstance(mark.price, Decimal)
            or not mark.price.is_finite()
            or mark.price <= 0
            or not isinstance(mark.evidence_id, str)
            or not mark.evidence_id.strip()
            or not timedelta(0) <= evaluated_at - mark.available_time <= max_price_age
        ):
            raise ReservationError(f"invalid/stale/future reference mark for {instrument}")
        h, b, s = held.get(instrument, 0), buy.get(instrument, 0), sell.get(instrument, 0)
        if s > h:
            raise ReservationError("pending sells exceed settled holdings")
        notional += Decimal(b) * mark.price
        gross += Decimal(h + b) * mark.price
        instruments.append(InstrumentReservation(instrument, h, b, s, mark))
    if not notional.is_finite() or not gross.is_finite() or notional > cash:
        raise ReservationError("pending buys exceed reconciled cash at supplied marks")
    return PendingReservations(
        evaluated_at,
        max_price_age,
        broker_head,
        settlement_head,
        tuple(orders),
        tuple(instruments),
        cash,
        notional,
        gross,
        tuple(h.halt_id for h in halts),
    )
