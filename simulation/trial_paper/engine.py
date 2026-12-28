"""Deterministic trial session: received items and explicit times in, journalled decisions out.

No network, credentials or clock reads. Any internal error halts trading for the day; the
caller keeps recording. A stop cancels pending orders and leaves holdings open, as in the
strict lane.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import ROUND_FLOOR, Decimal
from uuid import NAMESPACE_URL, uuid5

from data.live.feed_contract import FeedFrame, TransportEvent
from data.live.quote import QuoteObservation
from domain.models.enums import Action, OrderState, PortfolioStateSource
from domain.models.portfolio import PortfolioState
from domain.models.trade import CandidateTrade
from markets.lane import DataProvenance
from research.contamination.point_in_time import AvailabilityLedger
from research.orb15 import floor_tick
from risk_execution.broker.adapters.paper_internal import InternalPaperBroker, MarketTick
from risk_execution.broker.fill_limits import entry_cap
from risk_execution.risk_engine.config import KillSwitchState
from risk_execution.risk_engine.context import RiskContext
from risk_execution.risk_engine.engine import RiskEngine
from risk_execution.sizing.sizer import SizingInputs, SizingOutcome, size_order
from shared.costs import CostModel, TradeType, TransactionSide
from shared.costs.neutral import IndiaNeutralCostModel
from simulation.multi_market.paper_feed import ExecutionQuoteRejected, quote_to_tick
from simulation.trial_paper.advice import Advice
from simulation.trial_paper.bars import MinuteBars
from simulation.trial_paper.config import LABEL, SOURCE, TrialConfig
from simulation.trial_paper.journal import TrialJournal

ASKING = "ASKING_AI"
PENDING = (OrderState.ACKNOWLEDGED, OrderState.PARTIALLY_FILLED)


class TrialEngine:
    def __init__(
        self, config: TrialConfig, journal: TrialJournal, provenance: DataProvenance, gate
    ):
        """`gate` turns frames into regular-session quotes and counts what it refuses."""
        self.config, self.journal, self.provenance = config, journal, provenance
        self.symbol = config.stock.symbol
        self.spec = config.spec()
        self.plan = self.spec.plan
        self.feed = gate
        self.bars = MinuteBars(config.session_open, config.last_signal_close, config.bar_grace)
        self.model = IndiaNeutralCostModel(self.plan.cost_schedule_version)
        self.broker = InternalPaperBroker(config.broker(), self.model)
        self.session = self.broker.authenticate()
        self.risk = RiskEngine(config.risk())
        self.strategy_id = self.spec.strategy_version(config.session_open)
        self.now: datetime | None = None
        self.halted: str | None = None
        self.entry: str = (
            "WAITING"  # WAITING, ASKING_AI, SUBMITTED, or the reason no entry will happen
        )
        self.signal: dict | None = None
        self.exit_reason: str | None = None
        self.max_loss = Decimal(0)
        # Display only: the latest accepted price, and the result if holdings were sold now.
        self.last_price: dict | None = None
        self.marked_result: Decimal | None = None
        self.minutes: list = []  # the last price of each minute, for the AI's review
        self._minute: datetime | None = None
        self._ceiling = config.max_shares
        self._decide_at: datetime | None = None
        self._orders: list[datetime] = []
        self._next_exit_try: datetime | None = None
        self._fills_logged = 0
        self._not_flat_logged = False
        # Set by a multi-stock book: may this stock still buy, and who to ask first.
        self.permit = lambda: True
        self.ask = None
        self._answer_by: datetime | None = None

    # ---------------------------------------------------------------- inputs
    def on_item(self, item: FeedFrame | TransportEvent, now: datetime) -> None:
        self._guard(now, lambda t: self._item(item, t))

    def on_quote(self, quote: QuoteObservation, received: datetime, now: datetime) -> None:
        self._guard(now, lambda t: self._quote(quote, received, t))

    def on_advice(self, advice: Advice, now: datetime) -> None:
        self._guard(now, lambda t: self._advice(advice, t))

    def close_day(self, now: datetime, reason: str) -> None:
        self._guard(now, lambda t: self._close_day(t, reason))

    def on_time(self, now: datetime) -> None:
        self._guard(now, lambda t: None)

    def stop(self, now: datetime, reason: str) -> None:
        if self.halted is None:
            now = now if self.now is None else max(now, self.now)
            self._halt(now, reason)

    def _guard(self, now: datetime, action) -> None:
        if self.halted is not None:
            return
        if self.now is not None and now < self.now:
            if self.now - now > timedelta(seconds=1):
                self._halt(self.now, "LOCAL_CLOCK_WENT_BACKWARDS")
                return
            now = self.now
        self.now = now
        try:
            self._advance(now)
            action(now)
        except Exception as error:  # noqa: BLE001 - fail closed; the caller keeps recording
            self._halt(now, f"ENGINE_ERROR:{type(error).__name__}:{str(error)[:160]}")

    def _halt(self, now: datetime, reason: str) -> None:
        self.halted = reason
        self.broker.heartbeat(now)
        self._cancel(now, None)
        self.journal.write("HALT", now, reason=reason, held=self.held)

    # -------------------------------------------------------------- timeline
    def _advance(self, now: datetime) -> None:
        for status in self.broker.heartbeat(now):
            self.journal.write("ORDER_EXPIRED", now, filled=status.filled_quantity)
        if self.bars.close_due(now, self.symbol, SOURCE):
            self._decide_at = now + timedelta(seconds=self.plan.delivery_lag_seconds)
            self._decide_at -= self.config.bar_grace
        if self.entry == "WAITING":
            if self._decide_at is not None and now >= self._decide_at:
                self._decide_at = None
                self._decide(now)
        if self.entry == ASKING and self._answer_by is not None and now >= self._answer_by:
            self.journal.write("AI_NO_ANSWER", now)
            self._buy(now)
        if self.entry in ("WAITING", ASKING):
            if now >= self.config.entry_cutoff:
                self._no_entry(now, "NO_BREAKOUT_BY_CUTOFF")
        if now >= self.config.entry_cutoff:
            self._cancel(now, Action.BUY)
        if now >= self.config.liquidate_at and self.held and self.exit_reason is None:
            self._trigger(now, "SCHEDULED_CLOSE")
        if now >= self.config.flat_by and self.held and not self._not_flat_logged:
            self._not_flat_logged = True
            self._cancel(now, Action.SELL)
            self.journal.write("NOT_FLAT_BY_DEADLINE", now, held=self.held)
        self._exit(now)

    def _item(self, item: FeedFrame | TransportEvent, now: datetime) -> None:
        if isinstance(item, TransportEvent):
            self.feed.on_event(item)
            self.journal.write("FEED", now, event=item.kind.value, detail=item.detail)
            return
        quote = self.feed.on_frame(item, now)
        if quote is None:
            return
        self._quote(quote, item.receive_time, now)

    def _quote(self, quote: QuoteObservation, received: datetime, now: datetime) -> None:
        self.bars.add(quote, received)
        self._trade(quote, now)

    def _advice(self, advice: Advice, now: datetime) -> None:
        """An opinion can approve or refuse a buy, or sell early. It can change no limit."""
        used = (
            self.entry == ASKING
            if advice.kind == "ENTRY"
            else bool(self.held) and self.exit_reason is None
        )
        self.journal.write("AI_ANSWER", now, used=used, **advice.payload())
        if not used:
            return
        if advice.kind == "ENTRY":
            if advice.verdict == "BUY":
                self._buy(now)
            else:
                self._no_entry(now, "AI_SAID_SKIP")
        elif advice.verdict == "SELL":
            self._trigger(now, "AI_SELL")
            self._exit(now)

    def _close_day(self, now: datetime, reason: str) -> None:
        self._cancel(now, Action.BUY)
        if self.entry in ("WAITING", ASKING):
            self._no_entry(now, reason)
        if self.held and self.exit_reason is None:
            self._trigger(now, reason)
            self._exit(now)

    # ----------------------------------------------------------------- entry
    def _no_entry(self, now: datetime, reason: str) -> None:
        self.entry = reason
        self.journal.write("NO_ENTRY", now, reason=reason)

    def _decide(self, now: datetime) -> None:
        if not self.bars.final:
            self._no_entry(now, f"MINUTE_MISSING:{self.bars.missing[0][1]}")
            return
        screen = self.spec.screen(
            AvailabilityLedger(self.bars.final), self.config.session_open, now, CostModel()
        )
        status = screen["status"]
        if status in ("BLOCKED", "NO_SIGNAL", "UNAFFORDABLE"):
            why = [w for t, w in self.bars.missing if t.isoformat() in screen["reason"]]
            detail = ":".join([status, screen["reason"], *why])
            self._no_entry(now, detail)
        elif status == "CANDIDATE":
            signal = screen["signal"]
            self.signal = {
                name: signal[name]
                for name in ("decision_at", "range_high", "range_low", "reference_close")
            }
            self.journal.write("SIGNAL", now, **self.signal)
            if now - signal["decision_at"] > self.config.max_signal_delay:
                self._no_entry(now, "SIGNAL_TOO_LATE")
                return
            if not self.permit():
                self._no_entry(now, "ALL_BUYS_USED")
            elif self.ask is not None:
                self.entry, self._answer_by = ASKING, now + self.config.ai_wait
                self.ask(self, now)
            else:
                self._buy(now)

    def _buy(self, now: datetime) -> None:
        assert self.signal is not None
        if not self.permit():
            self._no_entry(now, "ALL_BUYS_USED")
            return
        # The latest price once an answer has been waited for; the signal's own close otherwise.
        price = self.signal["reference_close"]
        if self._answer_by is not None and self.last_price is not None:
            price = Decimal(str(self.last_price["last"]))
            if price <= self.signal["range_low"]:
                self._no_entry(now, "PRICE_FELL_BACK")
                return
        size = float(self.plan.position_fraction)
        if self._submit(now, Action.BUY, size, price, "entry"):
            self.entry = "SUBMITTED"
        else:
            self._no_entry(now, "REFUSED_BY_RISK_OR_SIZING")

    # ---------------------------------------------------------------- orders
    @property
    def held(self) -> int:
        return self.broker.ledger_snapshot()["positions"].get(self.symbol, 0)

    def _pending(self, side: Action | None):
        return [
            o
            for o in self.broker._orders.values()
            if o.order.state in PENDING and side in (None, o.request.side)
        ]

    def _cancel(self, now: datetime, side: Action | None) -> None:
        for order in self._pending(side):
            self.broker.cancel_order(self.session, order.order.broker_order_id)
            self.journal.write(
                "ORDER_CANCELLED", now, side=order.request.side.value, filled=order.filled
            )

    def _submit(
        self, now: datetime, side: Action, size: float, price: Decimal, purpose: str
    ) -> bool:
        ledger = self.broker.ledger_snapshot()
        run = f"{self.config.account}:{purpose}"
        snapshot = str(uuid5(NAMESPACE_URL, f"{run}:{now.isoformat()}"))
        candidate = CandidateTrade(
            self.symbol,
            now,
            side,
            1.0,
            self.spec.signal_rationale if side is Action.BUY else f"Exit: {self.exit_reason}",
            snapshot,
            self.strategy_id,
            size_hint=size,
            candidate_id=str(uuid5(NAMESPACE_URL, f"candidate:{snapshot}")),
        )
        portfolio = PortfolioState(
            now,
            self.broker.get_positions(self.session),
            float(ledger["cash"]),
            PortfolioStateSource.BROKER_CONFIRMED,
        )
        equity = ledger["cash"] + self.held * price
        decision = self.risk.evaluate(
            candidate,
            RiskContext(
                evaluated_at=now,
                portfolio=portfolio,
                equity=equity,
                peak_equity=max(equity, self.plan.capital),
                reference_prices={self.symbol: price},
                permitted_instrument_ids=frozenset({self.symbol}),
                universe_version="trial-single-instrument-v1",
                account_scope=self.config.account,
                kill_switch=KillSwitchState.INACTIVE,
                recent_order_timestamps=tuple(self._orders),
                snapshot_ids={self.symbol: snapshot},
                research_run_id=run,
                config_version_id=self.config.risk().configuration_version().version_id,
                expected_risk_rule_version_id=self.risk.risk_rule_version_id,
            ),
        )
        sized = size_order(
            candidate,
            decision,
            SizingInputs(portfolio, equity, price, research_run_id=run),
            self.config.sizing(),
        )
        placed = sized.outcome is SizingOutcome.ORDER and sized.order_request is not None
        self.journal.write(
            "ORDER" if placed else "ORDER_REFUSED",
            now,
            purpose=purpose,
            side=side.value,
            quantity=sized.quantity,
            verdict=decision.final_verdict.value,
            veto=list(decision.reasons),
            sizing=sized.reason,
        )
        if placed:
            self._orders.append(now)
            self.broker.place_order(self.session, sized.order_request)
        return placed

    def _entry_limits(self, tick: MarketTick) -> dict:
        limits: dict = {"tick_size": self.plan.tick_size, "buy": {}}
        for order in self._pending(Action.BUY):
            assert self.signal is not None
            terms = {
                "max_total_quantity": min(self._ceiling, order.quantity),
                "stop": floor_tick(self.signal["range_low"], self.plan.tick_size),
                "target_multiple": self.plan.target_multiple,
                "stop_slippage_bps": self.plan.sizing_slippage_bps,
                "max_gross": self.plan.capital * self.plan.position_fraction,
                "cash_reserve": self.plan.cash_reserve,
                "loss_budget": self.plan.modelled_loss_budget,
            }
            asks = [x.ask_price for x in tick.levels if x.ask_qty > 0 and x.ask_price > 0]
            if asks:
                slip = 1 + self.broker.paper_config.assumptions.extra_slippage_bps / 10000
                worst = -floor_tick(-max(asks) * slip, self.plan.tick_size)  # rounds up
                self._ceiling = entry_cap(
                    terms, self.plan.tick_size, order, self.broker._cash, worst, self.model
                )
                terms["max_total_quantity"] = self._ceiling
            limits["buy"][order.request.idempotency_key] = terms
        return limits

    # ------------------------------------------------------------------ book
    def _trade(self, quote: QuoteObservation, now: datetime) -> None:
        try:
            tick = quote_to_tick(quote, policy=self.broker.paper_config.quote_policy, now=now)
        except ExecutionQuoteRejected as refused:
            self.feed.refusals.update(refused.problems)
            return
        if now >= self.config.flat_by:
            return
        self.broker.on_tick(tick, now=now, fill_limits=self._entry_limits(tick))
        filled = False
        for fill in self.broker.paper_fills[self._fills_logged :]:
            filled = True
            self.journal.write(
                "FILL",
                now,
                side=fill.side,
                quantity=fill.quantity,
                price=fill.fill_price,
                fees=fill.cost.total_cost,
            )
        self._fills_logged = len(self.broker.paper_fills)
        bids = [x.bid_price for x in tick.levels if x.bid_qty > 0 and x.bid_price > 0]
        best = max(bids) if bids else None
        self.last_price = {"last": tick.ltp, "bid": best, "at": now}
        minute = now.replace(second=0, microsecond=0)
        if self._minute == minute:
            self.minutes[-1] = tick.ltp
        else:
            self._minute = minute
            self.minutes.append(tick.ltp)
        self.marked_result = None
        if not self.held or best is None:
            return
        loss = self._loss(best)
        self.marked_result = -loss
        self.max_loss = max(self.max_loss, loss)
        if self.exit_reason is not None:
            return
        if loss >= self.config.daily_loss_limit:
            self._trigger(now, "DAILY_LOSS_LIMIT", bid=max(bids), loss=loss)
        elif not filled:  # a book that filled the entry cannot also trigger the exit
            stop, target = self.bracket()
            if bids[0] <= stop:
                self._trigger(now, "STOP", bid=bids[0], stop=stop)
            elif bids[0] >= target:
                self._trigger(now, "TARGET", bid=bids[0], target=target)
        self._exit(now)

    def bracket(self) -> tuple[Decimal, Decimal]:
        assert self.signal is not None
        bought = [f for f in self.broker.paper_fills if f.side == "BUY"]
        total = sum((f.fill_price * f.quantity for f in bought), Decimal(0))
        return self.spec.bracket(total / sum(f.quantity for f in bought), self.signal)

    def _loss(self, bid: Decimal) -> Decimal:
        """Cash plus holdings marked at an adverse bid, less the estimated exit fee."""
        slip = 1 - self.broker.paper_config.assumptions.extra_slippage_bps / Decimal(10000)
        tick = self.plan.tick_size
        mark = (bid * slip / tick).to_integral_value(rounding=ROUND_FLOOR) * tick
        fee = self.model.estimate(TransactionSide.SELL, TradeType.INTRADAY, self.held, mark)
        equity = self.broker.ledger_snapshot()["cash"] + self.held * mark - fee.total_cost
        return self.plan.capital - equity

    # ------------------------------------------------------------------ exit
    def _trigger(self, now: datetime, reason: str, **detail) -> None:
        self.exit_reason = reason
        self.journal.write("EXIT_TRIGGER", now, reason=reason, **detail)
        self._cancel(now, Action.BUY)

    def _exit(self, now: datetime) -> None:
        if (
            self.exit_reason is None
            or not self.held
            or now >= self.config.flat_by
            or self._pending(Action.SELL)
            or (self._next_exit_try is not None and now < self._next_exit_try)
        ):
            return
        self._next_exit_try = now + self.config.exit_retry
        average = self.broker.ledger_snapshot()["avg_costs"][self.symbol]
        self._submit(now, Action.SELL, 0.0, average, f"exit-{len(self._orders)}")

    # ---------------------------------------------------------------- report
    def report(self) -> dict:
        ledger = self.broker.ledger_snapshot()
        fills = self.broker.paper_fills
        return {
            "label": LABEL,
            "provenance": self.provenance.value,
            "proves_strategy_works": False,
            "session_date": self.config.session_date.isoformat(),
            "entry": self.entry,
            "exit_reason": self.exit_reason,
            "halted": self.halted,
            "signal": self.signal,
            "fills": [
                {"side": f.side, "quantity": f.quantity, "price": f.fill_price, "at": f.fill_time}
                for f in fills
            ],
            "fees": sum((f.cost.total_cost for f in fills), Decimal(0)),
            "cash": ledger["cash"],
            "open_shares": self.held,
            "realised_result": None if self.held else ledger["cash"] - self.plan.capital,
            "worst_marked_loss": self.max_loss,
            "ledger_problems": self.broker.verify_ledger(),
            "quotes_accepted": self.feed.quotes,
            "quotes_refused": dict(self.feed.refusals),
            "minutes_missing": [[t, why] for t, why in self.bars.missing],
            "candles_used": len(self.bars.final),
            "late_corrections": self.bars.late_corrections,
        }
