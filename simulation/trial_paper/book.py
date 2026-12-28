"""Several trial engines sharing one feed, one account and one daily loss stop.

Each stock keeps its own tested engine with an equal slot of the account. This class shares out
the feed, lets only the first `max_buys` stocks buy, stops the day at the total loss limit, and
passes questions to the AI. Like the engine, it reads no clock and opens no connection.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import Decimal

from data.live.feed_contract import FeedFrame, TransportEvent
from domain.models.enums import Action
from markets.lane import DataProvenance
from simulation.trial_paper.advice import Advice, Question, entry_question, review_question
from simulation.trial_paper.config import LABEL, BookConfig
from simulation.trial_paper.engine import TrialEngine
from simulation.trial_paper.journal import TrialJournal

STEP = timedelta(milliseconds=250)


class StockJournal:
    """The shared journal, with the stock's name on every record."""

    def __init__(self, journal: TrialJournal, stock: str):
        self._journal, self._stock = journal, stock

    def write(self, kind: str, at: datetime, **data) -> dict:
        return self._journal.write(kind, at, stock=self._stock, **data)


class TrialBook:
    def __init__(
        self,
        config: BookConfig,
        journal: TrialJournal,
        provenance: DataProvenance,
        gate,
        ask: Callable[[Question], None] | None = None,
    ):
        self.config, self.journal, self.provenance = config, journal, provenance
        self.gate, self._ask = gate, ask
        self.engines = {}
        for stock in config.stocks:
            engine = TrialEngine(
                config.slot(stock),
                StockJournal(journal, stock.symbol),
                provenance,
                gate.stocks[stock.symbol],
            )
            engine.permit = self._permit
            if config.ai:
                engine.ask = self._ask_entry
            self.engines[stock.symbol] = engine
        self.now: datetime | None = None
        self.halted: str | None = None
        self.closed: str | None = None
        self.max_loss = Decimal(0)
        self.result_now = Decimal(0)
        self._advanced: datetime | None = None
        self._losses = dict.fromkeys(self.engines, Decimal(0))
        self._review_at = config.at(9, 50)

    # ---------------------------------------------------------------- inputs
    def on_item(self, item: FeedFrame | TransportEvent | Advice, now: datetime) -> None:
        if not self._begin(now):
            return
        now = self.now
        if isinstance(item, Advice):
            engine = self.engines.get(item.stock)
            if engine is not None:
                engine.on_advice(item, now)
        elif isinstance(item, TransportEvent):
            self.gate.on_event(item)
            self.journal.write("FEED", now, event=item.kind.value, detail=item.detail)
        else:
            for quote in self.gate.on_frame(item, now):
                engine = self.engines[quote.instrument_id]
                engine.on_quote(quote, item.receive_time, now)
                self._mark(engine)
        self._check_loss(now)

    def on_time(self, now: datetime) -> None:
        if self._begin(now):
            self._check_loss(self.now)

    def stop(self, now: datetime, reason: str) -> None:
        if self.halted is None:
            self.halted = reason
            for engine in self.engines.values():
                engine.stop(now, reason)

    def _begin(self, now: datetime) -> bool:
        if self.halted is not None:
            return False
        if self.now is not None and self.now - now > timedelta(seconds=1):
            self.stop(self.now, "LOCAL_CLOCK_WENT_BACKWARDS")
            return False
        self.now = now if self.now is None else max(now, self.now)
        if self._advanced is None or self.now - self._advanced >= STEP:
            self._advanced = self.now
            for engine in self.engines.values():
                engine.on_time(self.now)
            self._review(self.now)
        return True

    # ----------------------------------------------------------------- buying
    def bought(self) -> int:
        """Slots in use: a buy that is waiting, or one that filled at least one share."""
        return sum(
            bool(e.broker.paper_fills or e._pending(Action.BUY)) for e in self.engines.values()
        )

    def _permit(self) -> bool:
        return self.closed is None and self.bought() < self.config.max_buys

    # --------------------------------------------------------------------- AI
    def _ask_entry(self, engine: TrialEngine, now: datetime) -> None:
        self.journal.write("AI_ASKED", now, stock=engine.symbol, question="ENTRY")
        if self._ask is not None:
            self._ask(entry_question(engine, list(self.engines.values()), now))

    def _review(self, now: datetime) -> None:
        if not self.config.ai or now < self._review_at or self.closed is not None:
            return
        self._review_at = now + self.config.review_every
        engines = list(self.engines.values())
        held = [e for e in engines if e.held and e.exit_reason is None and e.last_price]
        if not held or now >= self.config.clock.liquidate_at:
            return
        self.journal.write("AI_ASKED", now, question="REVIEW", stocks=[e.symbol for e in held])
        if self._ask is not None:
            self._ask(review_question(held, engines, now))

    # ------------------------------------------------------------- daily loss
    def _mark(self, engine: TrialEngine) -> None:
        if engine.held:
            if engine.marked_result is not None:
                self._losses[engine.symbol] = -engine.marked_result
        else:
            cash = engine.broker.ledger_snapshot()["cash"]
            self._losses[engine.symbol] = engine.plan.capital - cash

    def _check_loss(self, now: datetime) -> None:
        loss = sum(self._losses.values(), Decimal(0))
        self.result_now, self.max_loss = -loss, max(self.max_loss, loss)
        if self.closed is None and loss >= self.config.daily_loss_limit:
            self.closed = "DAILY_LOSS_LIMIT"
            self.journal.write("DAY_CLOSED", now, reason=self.closed, loss=loss)
            for engine in self.engines.values():
                engine.close_day(now, self.closed)

    # ---------------------------------------------------------------- report
    def report(self) -> dict:
        stocks = {name: engine.report() for name, engine in self.engines.items()}
        rows = stocks.values()
        fills = [{"stock": name, **f} for name, r in stocks.items() for f in r["fills"]]
        cash = sum(
            (r["cash"] - self.engines[n].plan.capital for n, r in stocks.items()), Decimal(0)
        )
        held = sum(r["open_shares"] for r in rows)
        return {
            "label": LABEL,
            "provenance": self.provenance.value,
            "proves_strategy_works": False,
            "session_date": self.config.session_date.isoformat(),
            "watched": len(stocks),
            "bought": sum(any(f["side"] == "BUY" for f in r["fills"]) for r in rows),
            "open_stocks": sum(bool(r["open_shares"]) for r in rows),
            "open_shares": held,
            "fills": sorted(fills, key=lambda f: f["at"]),
            "fees": sum((r["fees"] for r in rows), Decimal(0)),
            "cash": self.config.capital + cash,
            "realised_result": None if held else cash,
            "result_now": self.result_now,
            "worst_marked_loss": self.max_loss,
            "day_closed": self.closed,
            "halted": self.halted,
            "stocks_halted": {n: r["halted"] for n, r in stocks.items() if r["halted"]},
            "ledger_problems": [p for r in rows for p in r["ledger_problems"]],
            "quotes_accepted": sum(r["quotes_accepted"] for r in rows),
            "quotes_refused": dict(
                sum((f.refusals for f in self.gate.stocks.values()), self.gate.refusals.copy())
            ),
            "minutes_missing": [[n, *m] for n, r in stocks.items() for m in r["minutes_missing"]],
            "stocks": stocks,
        }
