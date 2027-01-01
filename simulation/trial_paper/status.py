"""Display-only snapshot of a trial session for the read-only console.

The sealed journal stays the record. This file is overwritten, unsealed, and never read back
by the trading code; failing to write it changes nothing about the session.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

from simulation.trial_paper.book import TrialBook
from simulation.trial_paper.config import LABEL, BookConfig, TrialConfig
from simulation.trial_paper.engine import TrialEngine
from simulation.trial_paper.journal import _encode

SCHEMA = "netos-trial-status-v1"
MAX_EVENTS = 200


class StatusFile:
    def __init__(self, path: Path, config: TrialConfig | BookConfig, *, record_only: bool = False):
        self._path, self._config, self._record_only = path, config, record_only
        self._results: dict[str, float] = {}
        self._prices: dict[str, float] = {}
        self._due: datetime | None = None
        self.failed = False

    def write(self, phase: str, now: datetime, engine: TrialEngine | None = None, **extra) -> None:
        try:
            text = _encode(self.payload(phase, now, engine, **extra))
            draft = self._path.with_suffix(".tmp")
            draft.write_text(text, encoding="utf-8")
            os.chmod(draft, 0o600)
            os.replace(draft, self._path)
            self.failed = False
        except Exception:  # noqa: BLE001 - a display fault must never reach the trading loop
            self.failed = True

    def tick(
        self, now: datetime, engine: TrialEngine | TrialBook | None, fault: str | None = None
    ) -> None:
        """At most one write every two seconds."""
        if self._due is None or now >= self._due:
            self._due = now + timedelta(seconds=2)
            self.write("RUNNING", now, engine, trading_fault=fault)

    def payload(self, phase: str, now: datetime, engine, **extra) -> dict:
        whole = self._config
        book = isinstance(whole, BookConfig)
        config = whole.clock if book else whole
        plan = config.spec().plan
        body: dict = {
            "schema": SCHEMA,
            "label": LABEL,
            "phase": phase,
            "updated_at": now,
            "record_only": self._record_only,
            "trading_day": config.session_date.isoformat(),
            "instrument_id": f"{len(whole.stocks)} stocks"
            if book and len(whole.stocks) > 1
            else config.stock.symbol,
            "virtual_money_only": True,
            "times": {
                "connect": config.at(9, 0),
                "open": config.session_open,
                "range_end": config.at(9, 30),
                "last_buy": config.last_signal_close,
                "sell_from": config.liquidate_at,
                "flat_by": config.flat_by,
                "end": config.at(15, 35),
            },
            "limits": {
                "starting_cash": whole.capital,
                "max_position": plan.capital * plan.position_fraction,
                "max_shares": config.max_shares,
                "daily_loss": config.daily_loss_limit,
            },
            "max_buys": whole.max_buys if book else 1,
            "ai": book and whole.ai,
            "recording_failure": None,
            "trading_fault": None,
            **extra,
        }
        if engine is None:
            return body
        events = [r for r in engine.journal.records if r["kind"] not in ("START", "REPORT")]
        body["events"] = events[-MAX_EVENTS:]
        if isinstance(engine, TrialBook):
            minute = now.replace(second=0, microsecond=0).isoformat()
            if now >= config.session_open:
                self._results[minute] = float(engine.result_now)
            report = engine.report()
            reports = report.pop("stocks")
            stocks = [{"name": n, **_stock(e, reports[n])} for n, e in engine.engines.items()]
            return {
                **body,
                "report": report,
                "stocks": stocks,
                "results": sorted(self._results.items()),
            }
        price = engine.last_price
        if price is not None:
            minute = price["at"].replace(second=0, microsecond=0).isoformat()
            self._prices[minute] = float(price["bid"] or price["last"])
        return {**body, **_stock(engine, engine.report()), "prices": sorted(self._prices.items())}


def _stock(engine: TrialEngine, report: dict) -> dict:
    opening = [b.market_data for b in engine.bars.final[:15]]
    whole = len(opening) == 15 and opening[-1].timestamp < engine.config.at(9, 30)
    stop, target = engine.bracket() if engine.held else (None, None)
    return {
        "report": report,
        "price": engine.last_price,
        "marked_result": engine.marked_result,
        "range": {"high": max(b.high for b in opening), "low": min(b.low for b in opening)}
        if whole
        else None,
        "stop": stop,
        "target": target,
    }
