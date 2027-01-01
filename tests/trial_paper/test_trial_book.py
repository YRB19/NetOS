"""Several stocks in one account, with and without the AI. Prices are invented."""

import json
import subprocess
from collections import deque
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from console_api.server import route
from console_api.store import ArtifactStore
from data.live.feed_contract import FeedFrame, TransportEvent, TransportEventKind
from markets.lane import DataProvenance
from simulation.trial_paper.advice import Advice, Question, read_answer
from simulation.trial_paper.config import BookConfig, Stock
from simulation.trial_paper.journal import TrialJournal
from simulation.trial_paper.status import StatusFile
from tests.slice13b import pb
from tests.trial_paper.day import CONFIG, KEY, NORMAL_OPEN, candle, ms, price_at, status
from tools.trial_advisor import ClaudeAdvisor
from tools.trial_paper import STEP, build_engine, drive_replay, recorded_advice

STOCKS = tuple(
    Stock(f"TEST{i:02d}", f"NSE_EQ|INE{i:03d}A01010", Decimal("0.05")) for i in range(12)
)
AT = CONFIG.at
END = AT(15, 12)


def config(ai=False, **over):
    return BookConfig(date(2026, 12, 28), STOCKS, ai=ai, **over)


def frames(after, *, until=END):
    """Every stock follows the shared invented day at a quarter of its price."""
    yield TransportEvent(TransportEventKind.SUBSCRIBED, AT(9, 0), "r")
    at, seq = AT(9, 15) + timedelta(milliseconds=200), 1
    yield FeedFrame(at, status(at, NORMAL_OPEN), "r", seq)
    while at < until:
        at, seq = at + timedelta(seconds=5), seq + 1
        feeds = {}
        for number, stock in enumerate(STOCKS):
            path = after(number)
            price = round(price_at(at, path) / 4, 2)
            tag, *ohlc, volume, start = candle(at, path)
            bar = (tag, *(x / 4 for x in ohlc), volume, start)
            depth = [(5000, price, 5000, round(price + 0.05, 2))]
            feeds[stock.key] = pb.feed(
                price, ms(at) - 40, depth=depth, vtt=1000 + seq, candles=[bar]
            )
        yield FeedFrame(at, pb.response(feeds, ts=ms(at) - 30), "r", seq)


def drive(book_config, items, answer=None, delay=4):
    """The replay loop, with each AI answer arriving `delay` seconds after its question."""
    questions, waiting = [], deque()

    def ask(question):
        questions.append(question)
        for advice in answer(question) if answer else ():
            waiting.append((book.now + timedelta(seconds=delay), advice))

    book = build_engine(book_config, TrialJournal(KEY), DataProvenance.REPLAY, ask)
    for item in items:
        at = item.receive_time if isinstance(item, FeedFrame) else item.at
        while book.halted is None and book.now is not None and book.now + STEP < at:
            book.on_time(book.now + STEP)
        while waiting and waiting[0][0] <= at:
            book.on_item(waiting.popleft()[1], book.now)
        book.on_item(item, at)
    return book, questions


def rising(_number):
    return lambda m: 1912.0


def test_ten_of_twelve_breakouts_are_bought_within_one_account():
    book, _ = drive(config(), frames(rising))
    report = book.report()
    assert (report["bought"], report["open_stocks"], report["halted"]) == (10, 0, None)
    left = [e.entry for e in book.engines.values() if not e.broker.paper_fills]
    assert left == ["ALL_BUYS_USED"] * 2
    spent = sum(f["price"] * f["quantity"] for f in report["fills"] if f["side"] == "BUY")
    assert 9000 < spent < 10000 and report["ledger_problems"] == []
    assert report["realised_result"] == report["cash"] - 10000 == report["result_now"]
    assert {e.exit_reason for e in book.engines.values()} == {"SCHEDULED_CLOSE", None}


def test_the_daily_loss_stop_covers_the_whole_account():
    crash = config(daily_loss_limit=Decimal("100"))
    fall = [1912.0, 1860.0]  # below every stop, and more than the modelled loss

    book, _ = drive(crash, frames(lambda n: lambda m: fall[m > 30]))
    report = book.report()
    assert report["day_closed"] == "DAILY_LOSS_LIMIT" and report["open_stocks"] == 0
    assert report["worst_marked_loss"] >= 100
    kinds = [r["kind"] for r in book.journal.records]
    assert kinds.count("DAY_CLOSED") == 1


def opinion(question):
    if question.kind == "REVIEW":
        first = next(iter(question.numbers.values()))
        return [Advice("REVIEW", first, "SELL", "It has failed.")]
    stock = question.numbers[1]
    if stock == "TEST02":
        return []  # no answer: the fixed rule decides
    return [Advice("ENTRY", stock, "SKIP" if stock in ("TEST01", "TEST03") else "BUY", "Because.")]


def test_claude_can_refuse_a_buy_and_sell_early_but_changes_no_limit():
    items = list(frames(rising, until=AT(9, 58)))
    book, questions = drive(config(ai=True), items, opinion)
    assert book.engines["TEST01"].entry == "AI_SAID_SKIP"
    assert book.engines["TEST00"].exit_reason == "AI_SELL" and not book.engines["TEST00"].held
    kinds = [(r["kind"], r["data"].get("stock")) for r in book.journal.records]
    assert ("AI_NO_ANSWER", "TEST02") in kinds and book.engines["TEST02"].held
    assert book.report()["bought"] == 10
    assert {q.kind for q in questions} == {"ENTRY", "REVIEW"}

    again = build_engine(config(ai=True), TrialJournal(KEY), DataProvenance.REPLAY)
    drive_replay(again, items, AT(9, 58), recorded_advice(book.journal.records))
    fills = [
        [(f["stock"], f["side"], f["price"]) for f in b.report()["fills"]] for b in (book, again)
    ]
    assert fills[0] == fills[1]


def test_a_question_holds_no_price_and_no_stock_name():
    _, questions = drive(config(ai=True), frames(rising, until=AT(9, 58)), opinion)
    for question in questions:
        assert "TEST" not in question.text and "INE" not in question.text
        for price in ("475", "477", "478", "1912"):
            assert price not in question.text


def test_only_the_fixed_words_are_accepted_as_an_answer():
    entry = Question("ENTRY", {1: "TEST00"}, "")
    assert read_answer(entry, 'Sure: {"score": 4, "reason": "ok"}', "m", 1)[0].stock == "TEST00"
    for text in (
        "",
        "BUY",
        '{"score": 11}',
        '{"score": "9"}',
        '{"verdict": "BUY"}',
        '{"verdict": ',
        "[1]",
        '{"reason": "x"}',
    ):
        assert read_answer(entry, text, "m", 1) == []
    review = Question("REVIEW", {1: "TEST00"}, "")
    rows = [{"stock": 9, "verdict": "SELL"}, {"stock": 1, "verdict": "SELL", "reason": "r" * 999}]
    got = read_answer(review, json.dumps({"answers": rows}), "m", 1)
    assert [a.stock for a in got] == ["TEST00"] and len(got[0].reason) == 200
    with pytest.raises(ValueError):
        Advice("ENTRY", "TEST00", "SELL", "")


def test_claude_runs_alone_and_any_failure_is_no_answer(monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "outer")
    question, seen = Question("ENTRY", {1: "TEST00"}, "numbers"), {}

    def reply(command, **kwargs):
        seen.update(kwargs, command=command)
        out = json.dumps({"is_error": False, "result": '{"score": 3, "reason": "thin"}'})
        return SimpleNamespace(returncode=0, stdout=out)

    assert ClaudeAdvisor(run=reply, program="claude").answer(question)[0].verdict == "SKIP"
    assert not any(name.startswith("CLAUDE") for name in seen["env"])
    assert (
        seen["command"][seen["command"].index("--tools") + 1] == "" and seen["input"] == "numbers"
    )

    def slow(*_, **__):
        raise subprocess.TimeoutExpired("claude", 25)

    assert ClaudeAdvisor(run=slow, program="claude").answer(question) == []


def test_the_console_shows_every_stock_and_one_chart(tmp_path):
    folder = tmp_path / "trial" / "2026-12-28"
    folder.mkdir(parents=True)
    book, _ = drive(config(ai=True), frames(rising, until=AT(9, 58)), opinion)
    StatusFile(folder / "status.json", config(ai=True)).write("RUNNING", AT(9, 58), book)
    rows = {
        s.symbol: [["2026-12-28T09:15:00+05:30", 1, 2, 1, i, True]] for i, s in enumerate(STOCKS)
    }
    body = {"schema": "netos-trial-candles-v2", "stocks": rows}
    (folder / "candles.json").write_text(json.dumps(body))

    def shown(**query):
        return route(ArtifactStore(tmp_path), "/api/trial-session", query)[1]

    page = shown()
    assert len(page["stocks"]) == 12 and page["max_buys"] == 10 and page["ai"]
    assert page["selected"] == "TEST02"  # the first stock still held
    assert shown(stock="TEST05")["candles"] == rows["TEST05"]
    assert shown(stock="../x")["selected"] == "TEST02"
    assert "REDACTED" not in json.dumps(page)


def test_one_stock_can_have_the_whole_of_a_larger_account():
    one = BookConfig(
        date(2026, 12, 28),
        STOCKS[:1],
        max_buys=1,
        capital=Decimal("90000"),
        daily_loss_limit=Decimal("1800"),
        max_shares=4500,
    )
    book, questions = drive(
        one,
        frames(lambda n: lambda m: 1912.0),
        lambda q: read_answer(q, '{"score": 6, "reason": "ok"}', "m", 1.0),
    )
    report = book.report()
    buys = [f for f in report["fills"] if f["side"] == "BUY"]
    spent = sum(f["quantity"] * f["price"] for f in buys)
    assert report["halted"] is None and report["open_shares"] == 0
    assert 80000 < spent <= 88200 and sum(f["quantity"] for f in buys) > 100
    # Upstox's fee stops at Rs 20 an order, so the larger trade is told a lower cost.
    assert '"round_trip_cost_percent": 0.3' in questions[0].text
    assert "about 0.3 percent" in questions[0].text


@pytest.mark.parametrize("bad", [{"max_shares": 0}, {"daily_loss_limit": Decimal("501")}])
def test_a_day_cannot_set_unsafe_limits(bad):
    with pytest.raises(ValueError):
        config(**bad)
