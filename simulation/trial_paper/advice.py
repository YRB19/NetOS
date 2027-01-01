"""What the AI is asked, and what its answer may be.

Upstox does not allow passing its raw market data to anyone, so a question holds only derived
numbers: percentages against the opening range and ratios, with no prices and no stock names.
An answer is one of a few fixed words. It cannot carry a price, a size or a limit.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from shared.costs import TradeType, TransactionSide

VERDICTS = {"ENTRY": ("BUY", "SKIP"), "REVIEW": ("HOLD", "SELL")}
MAX_REASON = 200
# Below this score a breakout is refused. Set so that ten buys a day stay possible: asked
# plainly to approve or refuse, Claude refused 95 of 100 past breakouts.
PASS_SCORE = 4

RULES = """You advise a virtual paper-trading test on Indian shares. No real money is involved.
A share is bought only on a one-minute close above its first 15 minutes' high, before 11:00,
and is sold the same day at a stop (the range low), at a target (twice the risk), or at 15:05.
A round trip costs about COST percent, and over six months this rule lost money on average
because most breakouts were too small to pay that cost. All numbers are derived: percent
moves and ratios. Stocks are numbered, not named. Judge only from what is given. Do not guess
news. Say plainly when the evidence is weak."""

ENTRY = """Score this breakout from 0 to 10 for how likely it is to earn more than its cost by the
end of the day, compared with other breakouts of this kind. 5 is a typical one. Use the whole
scale: real volume, a supportive group and room to the target score high; a thin, late or
fading break scores low.
Reply with JSON only: {"score": whole number, "reason": "one short plain sentence"}"""

REVIEW = """For each open position, should it be kept or sold now? The stop, target and 15:05 sale
stay in force either way, and selling now still pays the exit cost. Prefer HOLD unless the
move has clearly failed.
Reply with JSON only: {"answers": [{"stock": number, "verdict": "HOLD" or "SELL",
"reason": "one short plain sentence"}]} with one entry for every position."""


@dataclass(frozen=True)
class Advice:
    kind: str  # ENTRY or REVIEW
    stock: str
    verdict: str
    reason: str
    model: str = ""
    seconds: float = 0.0
    score: int | None = None

    def __post_init__(self) -> None:
        if self.verdict not in VERDICTS.get(self.kind, ()):
            raise ValueError("unknown advice")

    def payload(self) -> dict:
        return {
            "question": self.kind,
            "verdict": self.verdict,
            "reason": self.reason,
            "model": self.model,
            "seconds": self.seconds,
            "score": self.score,
        }


@dataclass(frozen=True)
class Question:
    kind: str
    numbers: dict[int, str]  # the number shown to the AI -> stock symbol, kept on this Mac
    text: str


def _percent(value, base) -> float:
    return round((float(value) / float(base) - 1) * 100, 2)


def _path(bars: Sequence, base, count: int) -> list[float]:
    return [_percent(b.close, base) for b in bars[-count:]]


def _volume_ratio(bars: Sequence) -> float | None:
    """The last three minutes' average volume against the average of all earlier minutes."""
    before = [b.volume for b in bars[:-3]]
    if not before or not sum(before):
        return None
    return round((sum(b.volume for b in bars[-3:]) / 3) / (sum(before) / len(before)), 2)


def group_mood(engines) -> dict:
    """How all watched stocks have moved since the open, as percentages only."""
    moves = [
        _percent(e.last_price["last"], e.bars.final[0].market_data.open)
        for e in engines
        if e.last_price is not None and e.bars.final
    ]
    if not moves:
        return {}
    return {
        "stocks": len(moves),
        "rising_percent": round(100 * sum(m > 0 for m in moves) / len(moves)),
        "average_move_percent": round(sum(moves) / len(moves), 2),
    }


def round_trip_cost(engine) -> float:
    """Fees and assumed slippage for a full-size trade: a larger one pays a smaller share."""
    config, price = engine.config, float(engine.signal["reference_close"])
    room = float(config.capital * config.position_fraction)
    shares = max(1, min(config.max_shares, int(room / price)))
    fees = sum(
        float(
            engine.model.estimate(side, TradeType.INTRADAY, shares, Decimal(str(price))).total_cost
        )
        for side in (TransactionSide.BUY, TransactionSide.SELL)
    )
    slip = 2 * float(engine.broker.paper_config.assumptions.extra_slippage_bps) / 10000
    return round(100 * (fees / (shares * price) + slip), 1)


def _ask(kind: str, cost: float, task: str, body: dict, numbers: dict) -> Question:
    rules = RULES.replace("COST", str(cost))
    return Question(kind, numbers, f"{rules}\n\n{task}\n\n{json.dumps(body)}")


def entry_question(engine, engines, now: datetime) -> Question:
    bars = [o.market_data for o in engine.bars.final]
    high, low = engine.signal["range_high"], engine.signal["range_low"]
    close = engine.signal["reference_close"]
    risk = -_percent(low, close)
    body = {
        "minutes_since_open": int((now - engine.config.session_open).total_seconds() // 60),
        "closes_percent_from_range_high": _path(bars, high, 40),
        "range_width_percent": _percent(high, low),
        "close_above_range_percent": _percent(close, high),
        "volume_now_vs_earlier": _volume_ratio(bars),
        "stop_distance_percent": round(risk, 2),
        "target_distance_percent": round(2 * risk, 2),
        "round_trip_cost_percent": round_trip_cost(engine),
        "move_since_open_percent": _percent(close, bars[0].open),
        "group": group_mood(engines),
    }
    return _ask("ENTRY", body["round_trip_cost_percent"], ENTRY, body, {1: engine.symbol})


def review_question(held, engines, now: datetime) -> Question:
    rows, numbers = [], {}
    for number, engine in enumerate(held, 1):
        numbers[number] = engine.symbol
        paid = max(f.fill_price for f in engine.broker.paper_fills if f.side == "BUY")
        stop, target = engine.bracket()
        rows.append(
            {
                "stock": number,
                "path_percent_from_purchase": [_percent(p, paid) for p in engine.minutes[-40:]],
                "now_percent": _percent(engine.last_price["last"], paid),
                "stop_percent": _percent(stop, paid),
                "target_percent": _percent(target, paid),
            }
        )
    left = int((engines[0].config.liquidate_at - now).total_seconds() // 60)
    body = {"minutes_left": left, "group": group_mood(engines), "positions": rows}
    return _ask("REVIEW", round_trip_cost(held[0]), REVIEW, body, numbers)


def read_answer(question: Question, text: str, model: str, seconds: float) -> list[Advice]:
    """Only the fixed words are accepted; anything else counts as no answer."""
    found = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        body = json.loads(found[0]) if found else {}
        rows = [{**body, "stock": 1}] if question.kind == "ENTRY" else body["answers"]
        advice = {}
        for row in rows:
            stock, score = question.numbers.get(row["stock"]), None
            if question.kind == "ENTRY":
                score = row["score"]
                if type(score) is not int or not 0 <= score <= 10:
                    continue
                row["verdict"] = "BUY" if score >= PASS_SCORE else "SKIP"
            if stock is None or row["verdict"] not in VERDICTS[question.kind]:
                continue
            reason = " ".join(str(row.get("reason", "")).split())[:MAX_REASON]
            advice[stock] = Advice(
                question.kind, stock, row["verdict"], reason, model, seconds, score
            )
        return list(advice.values())
    except (ValueError, KeyError, TypeError):
        return []
