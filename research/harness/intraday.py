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
        return errors

    def payload(self):
        return asdict(self)


class IntradayReplay:
    """Known arrivals drive decisions; only the exact current quote can execute.

    Top-book liquidity is bounded and consumed once per identity. Replayed packets do
    not replenish it. Bid/ask and their quantities remain execution inputs, not features.
    """

    def __init__(self, ledger, quotes, policy, report):
        if ledger is None or quotes is None:
            self.fail("intraday requires availability ledger and execution quotes")
        self.ledger, self.policy = ledger, policy
        self._quotes, self._liquidity = {}, {}
        self._latest = {}
        self._seen = set()
        self._book_watermark = {}
        self.entered = set()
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
        arrivals = [o.available_at for o in ledger.observations if o.available_at is not None]
        arrivals += [t for _, t in self._quotes]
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

    @staticmethod
    def fail(message):
        raise ResearchRunFailure(FailureCategory.INVALID_DATA, message)

    def require_instruments(self, instruments):
        if len(set(instruments)) != 1:
            self.fail("intraday v1 requires exactly one instrument")
        if not set(instruments) <= self.instrument_ids:
            self.fail("intraday universe has no available canonical bars")

    def decision_timestamps(self, start, end):
        if start > self.policy.session_open or end < self.policy.flat_deadline:
            self.fail("evaluation window must cover the complete explicit intraday session")
        return self._cycles

    def visible(self, t):
        return self.ledger.resolve(t)

    def observe(self, t):
        for (inst, at), q in self._quotes.items():
            if at != t:
                continue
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
        if bid <= average * (1 - self.policy.stop_fraction):
            return "STOP"
        if bid >= average * (1 + self.policy.stop_fraction * self.policy.target_multiple):
            return "TARGET"
        return None

    def entry_cancellations(self, portfolio, t):
        if t >= self.policy.entry_cutoff:
            return set(self.instrument_ids)
        return {i for i in portfolio.held_instruments() if self.exit_reason(i, portfolio, t)}
