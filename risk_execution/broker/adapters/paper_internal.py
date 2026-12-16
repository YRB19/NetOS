"""InternalPaperBroker — NetOS's own virtual-INR paper broker for the Indian lane (Slice 13C,\
 ADR-30).

Extends the existing SimulatedBrokerAdapter (same order lifecycle, idempotency, cancel/reject\
 rules, ledger)
and replaces ONLY the fill engine: instead of \"next bar open, no slippage\" it fills MARKET\
 orders against
quote/depth ticks. It is a SIMULATION. It sends nothing anywhere: no network, no credentials, no\
 clock, no
randomness. Every assumption is explicit, versioned and recorded.

Fill model (deterministic):
  * latency: an order accepted at t may only fill against a tick whose `available_time` >= t +\
 latency
    (and > t). A tick NetOS could not yet have seen is never used.
  * liquidity: a BUY consumes ASK levels, a SELL consumes BID levels, best price first. At each\
 level at most
    floor(displayed_qty * max_participation) shares are taken. Liquidity consumed by one order on\
 a tick is
    not available to the next order on the same tick. Each distinct quote is processed once
    across deliveries; recapture metadata cannot replenish depth. Empty levels are skipped.
  * price: size-weighted average of consumed levels, then `extra_slippage_bps` applied ADVERSELY,\
 rounded
    adversely to the paisa (BUY up, SELL down).
  * no liquidity: the order keeps resting (no fill from LTP unless `allow_ltp_fallback` is\
 explicitly set).
  * TTL: an order resting longer than `order_ttl_seconds` is rejected (unfilled) / its remainder\
 cancelled.
  * costs: the neutral India cost model for the pinned schedule; cross-checked against the legacy\
 calculator.
NOT modelled: queue position, market impact beyond depth walk, auction/circuit/freeze limits, T+1\
 settlement,
margin, corporate actions, partial-fill latency, exchange outages. Assumption values in
INDICATIVE_PAPER_ASSUMPTIONS_V1 are NOT calibrated to real fills.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from typing import Literal, cast

from domain.models.enums import Action, FillType, OrderState
from risk_execution.broker.adapters.simulated import (
    ADAPTER_VERSION as _PARENT_VERSION,  # noqa: F401
)
from risk_execution.broker.adapters.simulated import (
    SimulatedBrokerAdapter,
    SimulatedBrokerConfig,
    _BrokerOrder,
)
from risk_execution.broker.fill_limits import fits_entry, validate_limits
from risk_execution.broker.interface import (
    BrokerFillReport,
    BrokerOperationNotSupported,
    OrderStatus,
)
from risk_execution.broker.quote_policy import ExecutionQuotePolicy, execution_quote_problems
from shared.costs.booking import ORDER_COST_BOOKING_POLICY, order_cost_accrual
from shared.costs.models import CostInputs, TradeType, TransactionSide
from shared.costs.neutral import (
    IndiaNeutralCostModel,
    NeutralCostBreakdown,
    india_breakdown_from_estimate,
)
from shared.versioning.content_hash import hash_json_stable

ADAPTER_ID = "internal-paper-broker"
ADAPTER_VERSION = "internal-paper-broker-v6"
TICK_REPLAY_POLICY = "quote-content-and-source-once-v1"
EXPIRY_POLICY = "all-orders-on-trusted-time-v1"
_PAISA = Decimal("0.01")


@dataclass(frozen=True)
class BookLevel:
    bid_qty: int
    bid_price: Decimal
    ask_qty: int
    ask_price: Decimal


_TickIdentity = tuple[str, str, str, datetime, Decimal, tuple[BookLevel, ...]]


@dataclass(frozen=True)
class MarketTick:
    """Broker-side input: provider-neutral and free of any data-layer import."""

    instrument_id: str
    currency: str
    event_time: datetime
    available_time: datetime
    ltp: Decimal
    levels: tuple[BookLevel, ...]
    provenance: str  # LIVE | REPLAY | SYNTHETIC ... carried into every fill record
    source_ref: str = ""
    provider_id: str = ""
    venue: str = ""
    frame_sha256: str = ""
    lane: str = ""
    session: str = "UNKNOWN"
    ingestion_time: datetime | None = None
    book_time: datetime | None = None
    book_time_basis: str = "UNKNOWN"
    quality_problems: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.available_time.tzinfo is None or self.event_time.tzinfo is None:
            raise ValueError("tick times must be timezone-aware")

    def liquidity_identity(self) -> _TickIdentity:
        """Execution content, independent of receive/capture metadata and provenance.

        Last-trade time is not a book sequence: a changed book at the same trade
        time remains distinct. Decimal equality avoids scale-dependent identities.
        """
        return (
            self.instrument_id,
            self.currency,
            self.venue,
            self.event_time.astimezone(UTC),
            self.ltp,
            self.levels,
        )


@dataclass(frozen=True)
class PaperAssumptions:
    version_id: str
    latency_seconds: Decimal
    extra_slippage_bps: Decimal
    max_participation: Decimal
    order_ttl_seconds: Decimal | None
    allow_ltp_fallback: bool = False
    calibrated: bool = False
    notes: str = ""

    def validate(self) -> list[str]:
        e = []
        if not self.version_id:
            e.append("version_id required")
        if self.latency_seconds < 0:
            e.append("latency_seconds must be >= 0")
        if self.extra_slippage_bps < 0:
            e.append("extra_slippage_bps must be >= 0")
        if not (Decimal(0) < self.max_participation <= Decimal(1)):
            e.append("max_participation must be in (0, 1]")
        ttl = self.order_ttl_seconds
        if ttl is not None and (not isinstance(ttl, Decimal) or not ttl.is_finite() or ttl <= 0):
            e.append("order_ttl_seconds must be a finite positive Decimal when set")
        return e

    def payload(self) -> dict:
        return {k: (str(v) if isinstance(v, Decimal) else v) for k, v in vars(self).items()}


INDICATIVE_PAPER_ASSUMPTIONS_V1 = PaperAssumptions(
    version_id="paper-assumptions-in-v1-indicative-uncalibrated",
    latency_seconds=Decimal("1"),
    extra_slippage_bps=Decimal("2"),
    max_participation=Decimal("0.5"),
    order_ttl_seconds=Decimal("300"),
    notes=(
        "Indicative round numbers chosen to be mildly conservative. NOT"
        " measured from real fills; calibrate before reading anything i"
        "nto paper P&L."
    ),
)


@dataclass(frozen=True)
class InternalPaperConfig:
    label: str
    initial_cash_inr: Decimal
    assumptions: PaperAssumptions  # REQUIRED: no hidden default
    trade_type: TradeType = (
        TradeType.DELIVERY
    )  # TR-5 (intraday vs delivery) is still an open operator decision
    quote_policy: ExecutionQuotePolicy | None = None  # no policy means no executable ticks

    def validate(self) -> list[str]:
        e = list(self.assumptions.validate())
        if not self.label.strip():
            e.append("label must be non-empty")
        if Decimal(self.initial_cash_inr) <= 0:
            e.append("initial_cash_inr must be positive")
        if self.quote_policy is not None and not isinstance(
            self.quote_policy, ExecutionQuotePolicy
        ):
            e.append("quote_policy must be an ExecutionQuotePolicy")
        return e


@dataclass(frozen=True)
class PaperFillRecord:
    fill_id: str
    order_id: str
    instrument_id: str
    side: str
    quantity: int
    levels_consumed: tuple[tuple[Decimal, int], ...]  # (price, qty) per book level used
    book_vwap: Decimal
    slippage_bps_applied: Decimal
    fill_price: Decimal
    fill_time: datetime
    tick_ref: str
    tick_provenance: str
    assumptions_version: str
    cost: NeutralCostBreakdown
    currency: str = "INR"
    quote_available_time: datetime | None = None
    book_time: datetime | None = None
    book_time_basis: str = "UNKNOWN"
    quote_policy_hash: str = ""
    order_cost_booking_policy: str = ""


@dataclass
class _TickLiquidity:
    ask: list[int] = field(default_factory=list)
    bid: list[int] = field(default_factory=list)


class InternalPaperBroker(SimulatedBrokerAdapter):
    adapter_id = ADAPTER_ID
    adapter_version = ADAPTER_VERSION

    def __init__(self, config: InternalPaperConfig, cost_model: IndiaNeutralCostModel) -> None:
        errs = config.validate()
        if errs:
            raise ValueError("invalid InternalPaperConfig: " + "; ".join(errs))
        if cost_model.jurisdiction != "IN" or cost_model.currency != "INR":
            raise ValueError(
                "InternalPaperBroker is the INDIAN lane broker: INR / IN cost model required"
            )
        super().__init__(
            SimulatedBrokerConfig(
                config.label, Decimal(config.initial_cash_inr), cost_model.schedule_version
            )
        )
        self.paper_config, self._neutral = config, cost_model
        self.paper_fills: list[PaperFillRecord] = []
        self.rejected_ticks: list[tuple[str, str]] = []
        # Session-local, retained even when no order fills. Never evict and make
        # an old quote executable again. Durable/bounded session recovery is open.
        self._seen_ticks: set[_TickIdentity] = set()
        self._tick_aliases: dict[tuple[str, str, str, str], _TickIdentity] = {}
        self._latest_book_time: dict[tuple[str, str], datetime] = {}
        self.duplicate_ticks = 0

    # the bar-open engine must not be reachable on this broker
    def advance(self, *a, **k):
        raise BrokerOperationNotSupported(
            "InternalPaperBroker fills from quote ticks; use on_tick()"
        )

    def heartbeat(self, now: datetime) -> tuple[OrderStatus, ...]:
        """Advance trusted time and report newly expired orders, without needing a quote.

        The caller must schedule this independently of feed traffic and reconcile
        returned terminal statuses. This component provides no wall clock or timer.
        """
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("heartbeat time must be a timezone-aware datetime")
        now = now.astimezone(UTC)
        super().set_simulated_time(now)  # validates monotonicity before any order mutation
        ttl = self.paper_config.assumptions.order_ttl_seconds
        if ttl is None:
            return ()
        expired = []
        for order in self._orders.values():
            if order.order.state not in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED):
                continue
            age = now - order.accepted_at
            micros = (age.days * 86400 + age.seconds) * 1000000 + age.microseconds
            if Decimal(micros) / Decimal(1000000) > ttl:
                self._stop(order, now, "expired: not filled within order_ttl_seconds")
                expired.append(self._status(order))
        return tuple(expired)

    def set_simulated_time(self, ts: datetime) -> None:
        """Every explicit time advance also expires due remainders."""
        self.heartbeat(ts)

    def assumptions_payload(self) -> dict:
        policy = self.paper_config.quote_policy
        return {
            "adapter_version": ADAPTER_VERSION,
            "assumptions": self.paper_config.assumptions.payload(),
            "tick_replay_policy": TICK_REPLAY_POLICY,
            "expiry_policy": EXPIRY_POLICY,
            "order_cost_booking_policy": ORDER_COST_BOOKING_POLICY,
            "quote_policy": policy.payload() if policy else None,
            "quote_policy_hash": policy.content_hash() if policy else None,
            "trade_type": self.paper_config.trade_type.value,
            "cost_schedule_version": self._neutral.schedule_version,
            "cost_schedule_verified": self._neutral.schedule_verified,
            "currency": "INR",
        }

    # ------------------------------------------------------------------ fills
    def _observe_tick(
        self, tick: MarketTick, now: datetime
    ) -> Literal["NEW", "DUPLICATE", "CONFLICT"]:
        identity = tick.liquidity_identity()
        aliases = [
            (kind, tick.provider_id, tick.instrument_id, value)
            for kind, value in (("ref", tick.source_ref), ("frame", tick.frame_sha256))
            if value
        ]
        for alias in aliases:
            previous = self._tick_aliases.get(alias)
            if previous is not None and previous != identity:
                self.rejected_ticks.append((tick.source_ref, "conflicting tick source identity"))
                return "CONFLICT"
        duplicate = identity in self._seen_ticks
        # Old duplicates are harmless; new out-of-order input retains the existing
        # clock error. Later redelivery advances receive time, never execution.
        if self._now != now and (self._now is None or now > self._now or not duplicate):
            self.set_simulated_time(now)
        self._seen_ticks.add(identity)
        for alias in aliases:
            self._tick_aliases[alias] = identity
        if duplicate:
            self.duplicate_ticks += 1
        return "DUPLICATE" if duplicate else "NEW"

    def on_tick(
        self, tick: MarketTick, *, now: datetime | None = None, fill_limits=None
    ) -> tuple[BrokerFillReport, ...]:
        self._active_fill_limits = None if fill_limits is None else validate_limits(fill_limits)
        try:
            return self._consume_tick(tick, now=now)
        finally:
            self._active_fill_limits = None

    def _consume_tick(self, tick, *, now):
        if (
            isinstance(now, datetime)
            and now.tzinfo is not None
            and now.utcoffset() is not None
            and (self._now is None or now >= self._now)
        ):
            self.heartbeat(now)  # trusted processing time, before currency/quality/identity checks
        if tick.currency != "INR":
            self.rejected_ticks.append((tick.source_ref, f"currency {tick.currency} != INR"))
            return ()
        issues = execution_quote_problems(tick, now, self.paper_config.quote_policy)
        if issues:
            self.rejected_ticks.append((tick.source_ref, ";".join(issues)))
            return ()
        assert now is not None
        delivery = self._observe_tick(tick, now)
        if delivery == "CONFLICT":
            return ()
        book_key = (tick.instrument_id, tick.venue)
        latest = self._latest_book_time.get(book_key)
        assert tick.book_time is not None
        if latest is not None and tick.book_time < latest:
            self.rejected_ticks.append((tick.source_ref, "BOOK_TIME_REGRESSION"))
            return ()
        self._latest_book_time[book_key] = tick.book_time
        a = self.paper_config.assumptions
        latency = timedelta(seconds=float(a.latency_seconds))
        liq = _TickLiquidity(
            ask=[
                int(Decimal(lv.ask_qty) * a.max_participation)
                if lv.ask_qty > 0 and lv.ask_price > 0
                else 0
                for lv in tick.levels
            ],
            bid=[
                int(Decimal(lv.bid_qty) * a.max_participation)
                if lv.bid_qty > 0 and lv.bid_price > 0
                else 0
                for lv in tick.levels
            ],
        )
        live = [
            bo
            for bo in self._orders.values()
            if bo.order.state in (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)
            and bo.request.instrument_id == tick.instrument_id
        ]
        live.sort(
            key=lambda b: (b.request.side is not Action.SELL, b.seq)
        )  # sells first: frees cash, as the parent does
        out: list[BrokerFillReport] = []
        for bo in live:
            if delivery == "DUPLICATE":
                continue  # time advancement already swept all orders; never reuse the quote
            if (
                tick.available_time <= bo.accepted_at
                or tick.available_time < bo.accepted_at + latency
            ):
                continue  # NetOS could not have acted on this tick yet
            rep = self._fill_against(bo, tick, liq, now)
            if rep:
                out.append(rep)
        return tuple(out)

    def _fill_against(
        self, bo: _BrokerOrder, tick: MarketTick, liq: _TickLiquidity, now: datetime
    ) -> BrokerFillReport | None:
        a, r = self.paper_config.assumptions, bo.request
        buy = r.side is Action.BUY
        remaining = bo.quantity - bo.filled
        limits = self._active_fill_limits
        terms = None if limits is None else limits["buy"].get(r.idempotency_key)
        if limits is not None and buy:
            if terms is None or terms["max_total_quantity"] > bo.quantity:
                raise ValueError("pending buy lacks reduce-only fill terms")
            remaining = min(remaining, terms["max_total_quantity"] - bo.filled)
            if remaining <= 0:
                self._stop(bo, now, "ENTRY_LIMIT_REACHED")
                return None
        caps = liq.ask if buy else liq.bid
        taken: list[tuple[Decimal, int, int]] = []  # (price, qty, level_index)
        need = remaining
        for i, lv in enumerate(tick.levels):
            if need <= 0:
                break
            q = min(need, caps[i])
            if q > 0:
                taken.append((lv.ask_price if buy else lv.bid_price, q, i))
                need -= q
        if not taken and a.allow_ltp_fallback and tick.ltp > 0:
            policy = self.paper_config.quote_policy
            if policy is None or now - tick.event_time > policy.max_ltp_age:
                self.rejected_ticks.append((tick.source_ref, "LTP_STALE_FOR_FALLBACK"))
                return None
            taken = [(tick.ltp, remaining, -1)]
        if not taken:
            return None
        qty = sum(q for _, q, _ in taken)
        vwap = sum((p * q for p, q, _ in taken), Decimal(0)) / Decimal(qty)
        slip = a.extra_slippage_bps / Decimal(10000)
        px = vwap * (Decimal(1) + slip) if buy else vwap * (Decimal(1) - slip)
        price = px.quantize(_PAISA, rounding=ROUND_CEILING if buy else ROUND_FLOOR)
        if limits is not None:
            rounding = ROUND_CEILING if buy else ROUND_FLOOR
            price = (price / limits["tick_size"]).to_integral_value(rounding=rounding) * limits[
                "tick_size"
            ]
            if buy and not fits_entry(
                terms, limits["tick_size"], bo, self._cash, qty, price, self._neutral
            ):
                raise ValueError("actual entry fill violates recorded budget or geometry")
        side = TransactionSide.BUY if buy else TransactionSide.SELL
        tt = self.paper_config.trade_type
        legacy, cumulative = order_cost_accrual(
            lambda inputs: self._neutral.legacy_estimate(
                inputs.side, inputs.trade_type, inputs.quantity, inputs.price
            ),
            CostInputs(side, tt, qty, price, self._neutral.schedule_version),
            bo.booked_cost,
        )
        neutral_cumulative = self._neutral.estimate(side, tt, 1, cumulative.gross_turnover)
        expected = india_breakdown_from_estimate(
            cumulative, 1, cumulative.gross_turnover, self._neutral.schedule_verified
        )
        if neutral_cumulative != expected:
            raise AssertionError(
                "neutral/legacy cost mismatch: refusing to book"
            )  # cannot happen unless code is broken
        neutral = india_breakdown_from_estimate(legacy, qty, price, self._neutral.schedule_verified)
        turnover = Decimal(qty) * price
        if buy and turnover + neutral.total_cost > self._cash:
            self._stop(bo, now, "insufficient cash at fill")
            return None
        if not buy and qty > self._qty.get(r.instrument_id, 0):
            self._stop(bo, now, "insufficient position at fill")
            return None
        for _, q, i in taken:  # consume shared liquidity only once the fill is certain
            if i >= 0:
                caps[i] -= q
        self._book(r, qty, price, turnover, neutral.total_cost)
        bo.booked_cost = cumulative
        bo.filled += qty
        done = bo.filled >= bo.quantity
        fid = "fill_" + hash_json_stable([bo.order.order_id, now.isoformat(), bo.filled])[:24]
        fill = self._make_fill(
            bo.order.order_id,
            float(qty),
            float(price),
            now,
            FillType.FULL if done else FillType.PARTIAL,
            fid,
        )
        new_state = OrderState.FILLED if done else OrderState.PARTIALLY_FILLED
        if bo.order.state is not new_state:
            bo.order.transition_to(new_state, at=now, detail=f"filled {bo.filled}/{bo.quantity}")
        bo.order.last_broker_response = new_state.value
        rep = BrokerFillReport(
            fill,
            legacy,
            bo.order.broker_order_id or "",
            r.idempotency_key,
            r.risk_decision_id,
            new_state,
            ADAPTER_ID,
            ADAPTER_VERSION,
        )
        bo.fills.append(rep)
        self.paper_fills.append(
            PaperFillRecord(
                fid,
                bo.order.order_id,
                r.instrument_id,
                side.value,
                qty,
                tuple((p, q) for p, q, _ in taken),
                vwap.quantize(Decimal("0.0001")),
                a.extra_slippage_bps,
                price,
                now,
                tick.source_ref,
                tick.provenance,
                a.version_id,
                neutral,
                quote_available_time=tick.available_time,
                book_time=tick.book_time,
                book_time_basis=tick.book_time_basis,
                quote_policy_hash=cast(
                    ExecutionQuotePolicy, self.paper_config.quote_policy
                ).content_hash(),
                order_cost_booking_policy=ORDER_COST_BOOKING_POLICY,
            )
        )
        if terms is not None and bo.filled >= terms["max_total_quantity"] and not done:
            self._stop(bo, now, "ENTRY_LIMIT_REACHED")
        return rep

    # --------------------------------------------------------- independent audit
    def verify_ledger(self) -> list[str]:
        """Recompute cash/positions/average cost ONLY from the fill records and compare with the\
 live ledger."""
        return verify_ledger_from_fills(
            Decimal(self.paper_config.initial_cash_inr), self.paper_fills, self.ledger_snapshot()
        )


def verify_ledger_from_fills(
    initial_cash: Decimal, fills: Sequence[PaperFillRecord], ledger: dict
) -> list[str]:
    cash = initial_cash
    qty: dict[str, int] = {}
    basis: dict[str, Decimal] = {}
    for f in fills:
        turnover = Decimal(f.quantity) * f.fill_price
        if f.side == "BUY":
            cash -= turnover + f.cost.total_cost
            qty[f.instrument_id] = qty.get(f.instrument_id, 0) + f.quantity
            basis[f.instrument_id] = basis.get(f.instrument_id, Decimal(0)) + turnover
        else:
            cash += turnover - f.cost.total_cost
            old = qty[f.instrument_id]
            basis[f.instrument_id] = (
                basis[f.instrument_id] * Decimal(old - f.quantity) / Decimal(old)
            )
            qty[f.instrument_id] = old - f.quantity
            if qty[f.instrument_id] == 0:
                del qty[f.instrument_id]
                basis.pop(f.instrument_id, None)
    errs = []
    if cash != ledger["cash"]:
        errs.append(f"cash: fills imply {cash}, ledger {ledger['cash']}")
    if dict(sorted(qty.items())) != ledger["positions"]:
        errs.append(
            f"positions: fills imply {dict(sorted(qty.items()))}, ledger {ledger['positions']}"
        )
    for i, q in qty.items():
        if basis[i] / Decimal(q) != ledger["avg_costs"].get(i):
            errs.append(
                f"avg cost "
                f"{i}"
                f": fills imply "
                f"{basis[i] / Decimal(q)}"
                f", ledger "
                f"{ledger['avg_costs'].get(i)}"
            )
    if cash < 0:
        errs.append("negative cash")
    return errs
