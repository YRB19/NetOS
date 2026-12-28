"""Choose the next trial stocks from Upstox data, and test the rule on their price history.

    python -m tools.trial_research --date 2026-12-29            # research and show
    python -m tools.trial_research --date 2026-12-29 --choose   # also save the choice

The choice uses rules fixed in advance: each must fit a slot of the account and be among
the most traded on a normal day. Past profit is reported but never used to choose, because in
six months of history the stocks that did best in one half did no better in the next. Prices
stay on this Mac: Upstox does not allow sharing them. Virtual money only; not investment advice.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import statistics
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import quote

import requests

from shared.costs.calculator import CostModel
from shared.costs.models import CostInputs, TradeType, TransactionSide
from simulation.trial_paper.config import BookConfig, Stock, TrialConfig
from tools.local_credentials import upstox_token
from tools.trial_paper import ROOT

INSTRUMENTS = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"
API = "https://api.upstox.com"
SHORTLIST, HISTORY_MONTHS = 75, 6
SLOT, MAX_SHARES = 980, 2  # rupees and shares one stock may use
UNUSUAL = 2.5  # today's trading against its own 20-day middle value
SLIPPAGE = 0.001
MINUTES = [f"{m // 60:02d}:{m % 60:02d}" for m in range(9 * 60 + 15, 15 * 60 + 10)]


class Upstox:
    def __init__(self, token: str):
        self._session, self._lock, self._next = requests.Session(), threading.Lock(), 0.0
        self._session.headers.update(
            {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        )

    def get(self, path: str, **params) -> dict:
        for wait in (1, 5, 20, 0):
            with self._lock:  # one request every 0.13 s: stay under 500 a minute
                self._next = max(time.monotonic(), self._next) + 0.13
                pause = self._next - time.monotonic()
            time.sleep(max(0.0, pause))
            reply = self._session.get(API + path, params=params, timeout=30, allow_redirects=False)
            if reply.status_code == 200:
                return reply.json()["data"]
            time.sleep(wait)
        raise SystemExit(f"Upstox refused {path.split('/')[2]} with status {reply.status_code}")

    def candles(self, key: str, unit: str, start: date, end: date) -> list[list]:
        safe = quote(key, safe="")
        return self.get(f"/v3/historical-candle/{safe}/{unit}/1/{end}/{start}")["candles"]


def usable(row: dict) -> Stock | None:
    if row.get("segment") != "NSE_EQ" or row.get("instrument_type") != "EQ":
        return None
    if row.get("security_type") != "NORMAL":
        return None
    try:
        tick = Decimal(str(row["tick_size"])) / 100
        return Stock(row["trading_symbol"], row["instrument_key"], tick)
    except (KeyError, ValueError, ArithmeticError):
        return None


def fees(buy: float, sell: float, shares: int, schedule: str) -> float:
    sides = ((TransactionSide.BUY, buy), (TransactionSide.SELL, sell))
    total = Decimal(0)
    for side, price in sides:
        inputs = CostInputs(
            side, TradeType.INTRADAY, shares, Decimal(str(round(price, 2))), schedule
        )
        total += CostModel().estimate(inputs).total_cost
    return float(total)


def replay_day(rows: list[list], config: TrialConfig) -> tuple[str, float, str] | None:
    """One past day under the fixed rule: (what happened, rupees after costs, minute bought).

    Buys at the next minute's open and assumes the stop came first when a minute touched both.
    None means the day's data is incomplete. No AI opinion is included.
    """
    plan = config.spec().plan
    day = {row[0][11:16]: row for row in rows}
    if any(m not in day for m in MINUTES[:105]):
        return None
    top = max(day[m][2] for m in MINUTES[:15])
    stop = min(day[m][3] for m in MINUTES[:15])
    signal = next((i for i in range(15, 105) if day[MINUTES[i]][4] > top), None)
    later = [m for m in MINUTES[signal + 1 :] if m in day] if signal is not None else []
    if not later:
        return "no trade", 0.0, ""
    buy = day[later[0]][1] * (1 + SLIPPAGE)
    shares = min(config.max_shares, int(plan.capital * plan.position_fraction / Decimal(buy)))
    if buy <= stop or not shares:
        return "no trade", 0.0, ""
    while shares:
        worst = (buy - stop) * shares + fees(buy, stop, shares, plan.cost_schedule_version)
        if worst <= float(plan.modelled_loss_budget):
            break
        shares -= 1
    if not shares:
        return "no trade", 0.0, ""
    target = buy + float(plan.target_multiple) * (buy - stop)
    for minute in later:
        _, opened, high, low, *_ = day[minute]
        if minute >= "15:05":
            what, sell = "closing time", opened
        elif low <= stop:
            what, sell = "stop", min(stop, opened)
        elif high >= target:
            what, sell = "target", target
        else:
            continue
        sell *= 1 - SLIPPAGE
        cost = fees(buy, sell, shares, plan.cost_schedule_version)
        return what, (sell - buy) * shares - cost, later[0]
    return None


def history(upstox: Upstox, config: TrialConfig) -> dict[str, tuple[str, float, str]]:
    days, before = defaultdict(list), config.session_date
    end = before - timedelta(days=1)
    for _ in range(HISTORY_MONTHS):
        start = end - timedelta(days=29)
        for row in upstox.candles(config.stock.key, "minutes", start, end):
            days[row[0][:10]].append(row)
        end = start - timedelta(days=1)
    results = {day: replay_day(rows, config) for day, rows in days.items()}
    return {day: r for day, r in results.items() if r}


def account_days(past: list[dict], max_buys: int) -> list[tuple[str, int, float]]:
    """(day, stocks bought, rupees) for the whole account: the earliest breakouts get the slots."""
    out = []
    for day in sorted(set().union(*past)):
        trades = [p[day] for p in past if day in p and p[day][0] != "no trade"]
        used = sorted(trades, key=lambda t: t[2])[:max_buys]  # ties keep the most-traded first
        out.append((day, len(used), sum(t[1] for t in used)))
    return out


def fits(price: float) -> bool:
    """One or two shares must use a real part of a slot."""
    shares = min(MAX_SHARES, int(SLOT / price)) if price else 0
    return shares * price >= SLOT * 0.6


def shortlist(upstox: Upstox, day: date) -> list[dict]:
    listing = json.loads(gzip.decompress(requests.get(INSTRUMENTS, timeout=60).content))
    stocks = {s.key: (s, row["name"]) for row in listing if (s := usable(row))}
    keys, rows = list(stocks), []
    for i in range(0, len(keys), 400):
        quotes = upstox.get("/v2/market-quote/quotes", instrument_key=",".join(keys[i : i + 400]))
        for q in quotes.values():
            price = q.get("last_price") or 0
            if fits(price):
                stock, name = stocks[q["instrument_token"]]
                traded = (q.get("average_price") or price) * (q.get("volume") or 0) / 1e7
                rows.append({"stock": stock, "name": name, "price": price, "today": traded})
    rows = sorted(rows, key=lambda r: -r["today"])[:SHORTLIST]

    def usual(row: dict) -> None:
        start, end = day - timedelta(days=45), day - timedelta(days=1)
        past = upstox.candles(row["stock"].key, "days", start, end)
        values = [(c[2] + c[3] + c[4]) / 3 * c[5] / 1e7 for c in past[:20]]
        row["usual"] = statistics.median(values) if len(values) == 20 else 0.0
        row["unusual"] = not row["usual"] or row["today"] > UNUSUAL * row["usual"]

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(usual, rows))
    return sorted(rows, key=lambda r: -r["usual"])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--choose", action="store_true")
    parser.add_argument("--watch", type=int, default=40)
    parser.add_argument("--skip", nargs="*", default=[], help="symbols with news or results due")
    parser.add_argument("--no-ai", action="store_true", help="let the fixed rule decide alone")
    args = parser.parse_args(argv)
    token = upstox_token()
    if not token:
        parser.error("no Upstox token is saved")
    upstox = Upstox(token)
    rows = shortlist(upstox, args.date)
    chosen = [r for r in rows if not r["unusual"] and r["stock"].symbol not in args.skip]
    chosen = chosen[: args.watch]
    book = BookConfig(args.date, tuple(r["stock"] for r in chosen), ai=not args.no_ai)
    with ThreadPoolExecutor(6) as pool:
        past = list(pool.map(lambda r: history(upstox, book.slot(r["stock"])), chosen))
    print("Crore = 10 million rupees traded on a usual day. Past results use the fixed rule only.")
    for row, days in zip(chosen, past, strict=True):
        trades = [t[1] for t in days.values() if t[0] != "no trade"]
        row["trades"], row["average_result"] = len(trades), round(statistics.mean(trades or [0]), 2)
        print(
            f"{row['stock'].symbol:12} price {row['price']:7.2f}  usual {row['usual']:5.0f} crore  "
            f"{len(trades):3} trades  average {row['average_result']:6.2f} rupees"
        )
    account = account_days(past, book.max_buys)
    results = [money for _, _, money in account]
    summary = {
        "days": len(account),
        "winning_days": sum(m > 0 for m in results),
        "average_day": round(statistics.mean(results), 2),
        "best_day": round(max(results), 2),
        "worst_day": round(min(results), 2),
        "average_stocks_bought": round(statistics.mean(n for _, n, _ in account), 1),
        "days_with_every_slot_used": sum(n == book.max_buys for _, n, _ in account),
    }
    print("Whole account on past days:", json.dumps(summary))
    if args.choose:
        folder = ROOT / "stocks"
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        path = folder / f"{args.date}.json"
        record = {
            "date": args.date.isoformat(),
            "max_buys": book.max_buys,
            "ai": book.ai,
            "why": "most traded on a usual day among shares that fit a slot",
            "past_days": summary,
            "stocks": [
                {
                    **{k: v for k, v in r.items() if k != "stock"},
                    "symbol": r["stock"].symbol,
                    "key": r["stock"].key,
                    "tick_size": str(r["stock"].tick_size),
                }
                for r in chosen
            ],
        }
        path.write_text(json.dumps(record, indent=1), encoding="utf-8")
        os.chmod(path, 0o600)
        print(f"Saved {len(chosen)} stocks for {args.date}. The first {book.max_buys} may buy.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
