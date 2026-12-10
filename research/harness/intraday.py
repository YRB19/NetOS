"""Opt-in, one-session arrival-clock replay. No provider, broker or authority handle."""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

from data.live.quote import QuoteObservation, quote_problems
from domain.models.enums import Action
from domain.models.market_data import MarketData
from domain.models.trade import CandidateTrade
from markets.lane import MarketLane, SessionPhase
from research.contamination.point_in_time import AvailabilityBasis
from research.harness.failures import FailureCategory, ResearchRunFailure
from research.orb15 import Orb15Spec, floor_tick
from shared.costs import CostInputs, CostModel, TradeType, TransactionSide
from shared.costs.booking import order_cost_accrual

ASSUMPTION = "NEXT_OBSERVED_BOOK_INTRADAY_V1"


@dataclass(frozen=True)
class IntradayPolicy:
    session_open: datetime
    entry_cutoff: datetime
    square_off: datetime
    flat_deadline: datetime
    calendar_ref: str
    bar_seconds: int
    tick_size: Decimal
    stop_fraction: Decimal
    target_multiple: Decimal
    participation_fraction: Decimal
    slippage_bps: Decimal
    max_book_age_seconds: int
    max_signal_age_seconds: int
    book_time_basis: str
    orb15: Orb15Spec | None = None

    def errors(self):
        errors = []
        times = (self.session_open, self.entry_cutoff, self.square_off, self.flat_deadline)
        if any(not isinstance(t, datetime) or t.utcoffset() != timedelta(0) for t in times):
            return ["intraday session times must be UTC-aware"]
        if not all(a < b for a, b in zip(times, times[1:], strict=False)):
            errors.append("intraday requires open < entry cutoff < square-off < flat deadline")
        if len({t.astimezone(ZoneInfo("Asia/Kolkata")).date() for t in times}) != 1:
            errors.append("intraday v1 supports one India-local session only")
        for name in ("calendar_ref", "book_time_basis"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                errors.append(f"intraday {name} must be explicit")
        if self.book_time_basis == "UNKNOWN":
            errors.append("intraday book-time basis must be qualified explicitly")
        for name in ("bar_seconds", "max_book_age_seconds", "max_signal_age_seconds"):
            if type(getattr(self, name)) is not int or getattr(self, name) <= 0:
                errors.append(f"intraday {name} must be a positive integer")
        for name in (
            "tick_size",
            "stop_fraction",
            "target_multiple",
            "participation_fraction",
            "slippage_bps",
        ):
            value = getattr(self, name)
            if not isinstance(value, Decimal) or not value.is_finite():
                errors.append(f"intraday {name} must be a finite Decimal")
        if errors:
            return errors
        if self.tick_size <= 0 or not 0 < self.stop_fraction < 1 or self.target_multiple <= 0:
            errors.append("intraday tick, stop fraction and target multiple are invalid")
        if not 0 < self.participation_fraction <= 1 or not 0 <= self.slippage_bps < 10000:
            errors.append("intraday participation or adverse slippage is invalid")
        if self.orb15 is not None:
            if not isinstance(self.orb15, Orb15Spec):
                errors.append("orb15 must be an explicit Orb15Spec")
            else:
                orb_errors = self.orb15.errors(self.session_open)
                errors.extend(orb_errors)
                if orb_errors:
                    return errors
                if (
                    self.bar_seconds != 60
                    or self.orb15.plan.tick_size != self.tick_size
                    or self.orb15.plan.target_multiple != self.target_multiple
                    or self.orb15.plan.sizing_slippage_bps < self.slippage_bps
                ):
                    errors.append("ORB-15 requires consistent minute/tick/target/slippage policy")
                if (
                    self.orb15.last_signal_close
                    + timedelta(seconds=self.orb15.plan.delivery_lag_seconds)
                    >= self.entry_cutoff
                ):
                    errors.append("ORB-15 last signal decision must precede entry cutoff")
        return errors

    def payload(self):
        payload = asdict(self)
        if self.orb15 is None:
            payload.pop("orb15")
        elif isinstance(self.orb15, Orb15Spec):
            payload["orb15"] = self.orb15.payload()
        return payload


class IntradayReplay:
    """Known arrivals drive decisions; only the exact current quote can execute.

    Top-book liquidity is bounded and consumed once per identity. Replayed packets do
    not replenish it. Bid/ask and their quantities remain execution inputs, not features.
    """

    def __init__(self, ledger, quotes, policy, report, costs=None):
        if ledger is None or quotes is None:
            self.fail("intraday requires availability ledger and execution quotes")
        self.ledger, self.policy = ledger, policy
        self.costs = costs if costs is not None else CostModel()
        self._orb_screen = None
        self._quotes, self._liquidity = {}, {}
        self._quotes_at = {}
        self._latest = {}
        self._seen = set()
        self._book_watermark = {}
        self.entered = set()
        self._entry_ceiling = {}
        for o in ledger.observations:
            if o.basis is AvailabilityBasis.UNKNOWN or o.available_at is None:
                self.fail("intraday source availability is unknown")
            if o.market_data.adjusted:
                self.fail("intraday execution requires as-traded prices")
            if o.available_at < o.market_data.timestamp + timedelta(seconds=policy.bar_seconds):
                self.fail("intraday bar is available before its declared completion")
        self.instrument_ids = ledger.instrument_ids
        for q in quotes:
            if not isinstance(q, QuoteObservation):
                self.fail("intraday execution inputs must be canonical QuoteObservation")
            key = (q.instrument_id, q.available_time)
            if key in self._quotes:
                self.fail("ambiguous duplicate instrument/receipt quote")
            if policy.session_open <= q.available_time <= policy.flat_deadline:
                self._quotes[key] = q
                self._quotes_at.setdefault(q.available_time, []).append((q.instrument_id, q))
        arrivals = [o.available_at for o in ledger.observations if o.available_at is not None]
        arrivals += [t for _, t in self._quotes]
        if policy.orb15 is not None:
            arrivals += list(policy.orb15.clocks(policy.session_open))
        self._cycles = sorted(
            {t for t in arrivals if policy.session_open <= t <= policy.flat_deadline}
            | {policy.entry_cutoff, policy.square_off, policy.flat_deadline}
        )
        report["intraday"] = {
            "execution_assumption": ASSUMPTION,
            "policy": policy.payload(),
            "input_quotes": len(self._quotes),
            "invalid_quotes": [],
            "session_flat_confirmed": False,
            "model": "Top book only; explicit participation and adverse tick-rounded slippage",
            "operating_qualification": False,
        }
        self.report = report["intraday"]
        self.report["entry_cancellations"] = []
        self.report["quote_provenance"] = sorted({q.provenance.value for q in quotes})
        if policy.orb15 is not None:
            self.report["orb15"] = {"screen": None, "entry_checks": [], "bracket": None}

    @staticmethod
    def fail(message):
        raise ResearchRunFailure(FailureCategory.INVALID_DATA, message)

    def require_instruments(self, instruments):
        if len(set(instruments)) != 1:
            self.fail("intraday v1 requires exactly one instrument")
        if self.policy.orb15 is not None and set(instruments) != {self.policy.orb15.instrument_id}:
            self.fail("ORB-15 instrument must match the permitted single-instrument universe")
        if not set(instruments) <= self.instrument_ids:
            self.fail("intraday universe has no available canonical bars")

    def decision_timestamps(self, start, end):
        if start > self.policy.session_open or end < self.policy.flat_deadline:
            self.fail("evaluation window must cover the complete explicit intraday session")
        return self._cycles

    def visible(self, t):
        return self.ledger.resolve(t)

    def observe(self, t):
        if self.policy.orb15 is not None:
            if self._orb_screen is None or self._orb_screen["status"] == "AWAITING_DATA":
                self._orb_screen = self.policy.orb15.screen(
                    self.ledger, self.policy.session_open, t, self.costs
                )
                self.report["orb15"]["screen"] = self._orb_screen
            if self._orb_screen["status"] == "BLOCKED":
                self.fail("ORB-15 required source prefix blocked: " + self._orb_screen["reason"])
        for inst, q in self._quotes_at.get(t, ()):
            issues = quote_problems(q)
            if (
                q.lane is not MarketLane.IN_EQUITIES
                or q.currency != "INR"
                or q.session is not SessionPhase.REGULAR
            ):
                issues.append("NON_REGULAR_INDIA_QUOTE")
            if q.event_time > t or q.ingestion_time < t:
                issues.append("INVALID_QUOTE_CHRONOLOGY")
            if (
                q.book_time is None
                or q.book_time_basis != self.policy.book_time_basis
                or not timedelta(0)
                <= t - q.book_time
                <= timedelta(seconds=self.policy.max_book_age_seconds)
            ):
                issues.append("UNQUALIFIED_OR_STALE_BOOK")
            levels = [d for d in q.depth if not d.empty]
            if not levels or min(levels[0].bid_price, levels[0].ask_price) <= 0:
                issues.append("NO_TWO_SIDED_BOOK")
            if levels:
                d = levels[0]
                if min(d.bid_qty, d.ask_qty) <= 0 or any(
                    Decimal(str(p)) % self.policy.tick_size for p in (d.bid_price, d.ask_price)
                ):
                    issues.append("INVALID_SIZE_OR_TICK")
            if issues:
                self._latest.pop(inst, None)
                self.report["invalid_quotes"].append(
                    {"instrument": inst, "at": t, "reasons": issues}
                )
                self.fail("intraday inadmissible execution quote: " + ", ".join(issues))
            identity = (q.provider_id, inst, q.frame_sha256, q.book_time)
            # A packet re-delivered with a new receipt time cannot create liquidity.
            if (
                not q.frame_sha256
                or not q.source_ref
                or identity in self._seen
                or (inst in self._book_watermark and q.book_time <= self._book_watermark[inst])
            ):
                continue
            self._seen.add(identity)
            self._book_watermark[inst] = q.book_time
            self._latest[inst] = q
            d = levels[0]
            self._liquidity[(inst, t)] = [
                int(Decimal(d.bid_qty) * self.policy.participation_fraction),
                int(Decimal(d.ask_qty) * self.policy.participation_fraction),
            ]

    def quote(self, inst, t):
        q = self._latest.get(inst)
        return q if q is not None and q.available_time == t else None

    def price(self, inst, side, t):
        q = self.quote(inst, t)
        if q is None:
            return None
        d = next(d for d in q.depth if not d.empty)
        raw = Decimal(str(d.ask_price if side is Action.BUY else d.bid_price))
        factor = 1 + self.policy.slippage_bps / 10000 * (1 if side is Action.BUY else -1)
        rounding = ROUND_CEILING if side is Action.BUY else ROUND_FLOOR
        return (raw * factor / self.policy.tick_size).to_integral_value(
            rounding=rounding
        ) * self.policy.tick_size

    def capacity(self, inst, side, t):
        return self._liquidity.get((inst, t), [0, 0])[side is Action.BUY]

    def consume(self, inst, side, t, qty):
        self._liquidity[(inst, t)][side is Action.BUY] -= qty

    def bar_at(self, inst, t):
        q = self._latest.get(inst)
        if q is None or not timedelta(0) <= t - q.book_time <= timedelta(
            seconds=self.policy.max_book_age_seconds
        ):
            return None
        bid = next(d.bid_price for d in q.depth if not d.empty)
        return MarketData(
            inst, t, bid, bid, bid, bid, 0, q.provider_id, q.ingestion_time, q.frame_sha256
        )

    def last_close_on_or_before(self, inst, t):
        return self.bar_at(inst, t)  # no carried or inferred execution marks

    def check_deadline(self, portfolio, t):
        if t >= self.policy.flat_deadline:
            if portfolio.held_instruments():
                raise ResearchRunFailure(
                    FailureCategory.MISSING_EXECUTION_PRICE,
                    "intraday flat deadline missed; no closing fill fabricated",
                    positions=portfolio.positions_snapshot(),
                )
            self.report["session_flat_confirmed"] = True

    def candidates(self, candidates, snapshots, portfolio, t, strategy_version, busy):
        out = []
        by_inst = {s.instrument_id: s for s in snapshots}
        exits = set()
        for inst in portfolio.held_instruments():
            if inst in busy or inst not in by_inst:
                continue
            reason = self.exit_reason(inst, portfolio, t)
            if reason:
                snap = by_inst[inst]
                out.append(
                    CandidateTrade(
                        inst,
                        t,
                        Action.SELL,
                        1.0,
                        f"Intraday deterministic {reason}",
                        snap.snapshot_id,
                        strategy_version,
                        size_hint=0.0,
                        candidate_id=str(
                            uuid5(NAMESPACE_URL, f"intraday:{inst}:{t.isoformat()}:{reason}")
                        ),
                    )
                )
                exits.add(inst)
        for c in candidates:
            if self.policy.orb15 is not None:
                expected = self.policy.orb15.candidate(
                    by_inst[c.instrument_id], self.policy.session_open, self._orb_screen
                )
                if c != expected:
                    self.fail("candidate does not match the pinned ORB-15 signal and prefix")
            if c.instrument_id in exits:
                continue
            if c.action is Action.BUY:
                if t >= self.policy.entry_cutoff or c.instrument_id in self.entered:
                    continue
                self.entered.add(c.instrument_id)
            out.append(c)
        return out

    def exit_reason(self, inst, portfolio, t):
        if t >= self.policy.square_off:
            return "SQUARE_OFF"
        q = self.quote(inst, t)
        if q is None:
            return None
        position = next(p for p in portfolio.positions_snapshot() if p["instrument_id"] == inst)
        average = Decimal(position["avg_cost"])
        bid = Decimal(str(next(d.bid_price for d in q.depth if not d.empty)))
        if self.policy.orb15 is not None:
            try:
                stop, target = self.policy.orb15.bracket(average, self._orb_screen["signal"])
            except ValueError as e:
                self.fail(str(e))
            self.report["orb15"]["bracket"] = {
                "stop": stop,
                "target": target,
                "average_entry": average,
                "quantity": portfolio.quantity(inst),
            }
        else:
            stop = average * (1 - self.policy.stop_fraction)
            target = average * (1 + self.policy.stop_fraction * self.policy.target_multiple)
        if bid <= stop:
            return "STOP"
        if bid >= target:
            return "TARGET"
        return None

    def entry_cancellations(self, portfolio, t):
        if t >= self.policy.entry_cutoff:
            return set(self.instrument_ids)
        return {
            i for i in portfolio.held_instruments() if self.entry_cancel_reason(i, portfolio, t)
        }

    def entry_cancel_reason(self, inst, portfolio, t):
        if t >= self.policy.entry_cutoff:
            return "ENTRY_CUTOFF"
        if inst in self._entry_ceiling and portfolio.quantity(inst) >= self._entry_ceiling[inst]:
            return "ORB_ENTRY_LIMIT_REACHED"
        return self.exit_reason(inst, portfolio, t)

    def entry_quantity(self, inst, t, quantity, held_quantity, held_turnover, cash, previous):
        """Additional declared ORB scenario caps; never enlarge accepted/risk/book caps."""
        if self.policy.orb15 is None or quantity <= 0:
            return quantity
        quantity = min(
            quantity, self._entry_ceiling.get(inst, held_quantity + quantity) - held_quantity
        )
        if quantity <= 0:
            return 0
        plan = self.policy.orb15.plan
        price = self.price(inst, Action.BUY, t)
        signal = self._orb_screen["signal"]

        def scenario(q):
            total = held_quantity + q
            turnover = held_turnover + q * price
            average = turnover / total
            try:
                stop, target = self.policy.orb15.bracket(average, signal)
            except ValueError as e:
                self.fail(str(e))
            stressed_stop = floor_tick(
                stop * (1 - plan.sizing_slippage_bps / 10000), plan.tick_size
            )
            if stressed_stop <= 0:
                self.fail("ORB-15 stressed stop must remain positive")
            increment, cumulative = order_cost_accrual(
                self.costs.estimate,
                CostInputs(
                    TransactionSide.BUY, TradeType.INTRADAY, q, price, plan.cost_schedule_version
                ),
                previous,
            )
            sell = self.costs.estimate(
                CostInputs(
                    TransactionSide.SELL,
                    TradeType.INTRADAY,
                    total,
                    stressed_stop,
                    plan.cost_schedule_version,
                )
            )
            loss = max(
                Decimal(0),
                turnover - total * stressed_stop + cumulative.total_cost + sell.total_cost,
            )
            after_cash = cash - q * price - increment.total_cost
            gross = max(turnover, total * price)
            return {
                "at": t,
                "proposed_quantity": q,
                "total_quantity": total,
                "entry_price": price,
                "average_entry": average,
                "stop": stop,
                "target": target,
                "stressed_stop": stressed_stop,
                "modelled_loss_INR": loss,
                "cash_after_entry": after_cash,
                "gross_exposure_at_entry": gross,
            }

        def fits(row):
            return (
                row["modelled_loss_INR"] <= plan.modelled_loss_budget
                and row["cash_after_entry"] >= plan.cash_reserve
                and row["gross_exposure_at_entry"] <= plan.capital * plan.position_fraction
            )

        low, high = 0, quantity
        while low < high:
            mid = (low + high + 1) // 2
            if fits(scenario(mid)):
                low = mid
            else:
                high = mid - 1
        if low == 0:
            self.fail("ORB-15 entry refused: no share fits declared scenario/cash/exposure budgets")
        self._entry_ceiling[inst] = held_quantity + low
        self.report["orb15"]["entry_checks"].append(scenario(low))
        self.report["orb15"]["accepted_total_ceiling"] = self._entry_ceiling[inst]
        return low


def version_suffix(policy):
    if isinstance(policy, IntradayPolicy) and policy.orb15 is not None:
        return "-intraday-v1-orb15-v1"
    return "-intraday-v1"
