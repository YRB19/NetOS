from datetime import timedelta
from decimal import Decimal

import pytest

from data.live.feed_contract import FeedFrame, TransportEvent, TransportEventKind
from data.live.upstox_v3 import PROVIDER_ID
from simulation.trial_paper.config import SOURCE
from tests.trial_paper.day import CLOSING_START, CONFIG, day, kinds, ms, run, status


def test_breakout_buys_two_shares_and_takes_the_target():
    engine = run(day(lambda m: 1912.0 if m < 60 else 1945.0))
    report = engine.report()
    assert report["halted"] is None and report["minutes_missing"] == []
    assert kinds(engine) == ["SIGNAL", "ORDER", "FILL", "EXIT_TRIGGER", "ORDER", "FILL"]
    assert [(f["side"], f["quantity"]) for f in report["fills"]] == [("BUY", 2), ("SELL", 2)]
    assert engine.signal["range_high"] == 1910 and engine.signal["range_low"] == 1900
    # Bought at ask 1912.1 and sold at bid 1945, each 10 bps worse and rounded to the tick.
    assert [f["price"] for f in report["fills"]] == [Decimal("1914.1"), Decimal("1943.0")]
    assert engine.bracket() == (1900, Decimal("1942.3"))
    assert report["realised_result"] == 2 * Decimal("28.9") - report["fees"]
    assert report["exit_reason"] == "TARGET" and report["ledger_problems"] == []
    assert not report["proves_strategy_works"]


@pytest.mark.parametrize(
    ("price", "reason"), [(1899.0, "STOP"), (1800.0, "DAILY_LOSS_LIMIT"), (1915.0, None)]
)
def test_every_other_exit_ends_flat(price, reason):
    engine = run(day(lambda m: 1912.0 if m < 60 else price))
    report = engine.report()
    assert report["exit_reason"] == (reason or "SCHEDULED_CLOSE")
    assert report["open_shares"] == 0 and len(report["fills"]) == 2
    if reason is None:
        assert CONFIG.liquidate_at < report["fills"][1]["at"] < CONFIG.flat_by


def test_flat_market_never_trades(monkeypatch):
    monkeypatch.setattr("tests.trial_paper.day.price_at", lambda at, after: 1900.0 + at.second % 9)
    engine = run(day(until=CONFIG.at(11, 2)))
    assert engine.entry.startswith("NO_SIGNAL") and engine.report()["fills"] == []
    assert len(engine.bars.final) == 105


def test_a_gap_or_late_start_blocks_entry():
    gap = run(day(skip=lambda at: CONFIG.at(9, 20) < at < CONFIG.at(9, 22)))
    assert "NO_PROVIDER_CANDLE" in gap.entry and gap.report()["fills"] == []
    late_start = run(day(start=CONFIG.at(9, 18)))
    assert "NO_PROVIDER_CANDLE" in late_start.entry and late_start.report()["fills"] == []


def test_reconnect_needs_a_new_session_status():
    def items():
        for item in day():
            yield item
            if isinstance(item, FeedFrame) and item.seq == 30:
                at = item.receive_time
                yield TransportEvent(TransportEventKind.DISCONNECTED, at, "r")
                yield TransportEvent(TransportEventKind.SUBSCRIBED, at, "r")

    engine = run(items())
    assert engine.feed.refusals["SEGMENT_UNKNOWN"] > 1000
    assert "NO_PROVIDER_CANDLE" in engine.entry


@pytest.mark.parametrize(
    ("change", "refusal"),
    [
        ({"extra": b"\x59" + b"\x00" * 6 + b"\x9e\x40"}, "INDICATIVE_AUCTION_VALUES"),
        ({"sent": CONFIG.at(9, 0)}, "PROVIDER_SEND_TIME_TOO_FAR_FROM_RECEIPT"),
    ],
)
def test_auction_values_and_old_messages_are_refused(change, refusal):
    engine = run(day(until=CONFIG.at(9, 30), change=lambda at: change))
    assert engine.feed.quotes == 0 and engine.feed.refusals[refusal] > 100
    assert engine.report()["fills"] == []


def test_a_left_over_reference_price_does_not_block_the_day():
    reference = b"\x61" + b"\x00" * 6 + b"\x9e\x40"  # field 12, rp
    engine = run(day(until=CONFIG.at(9, 30), change=lambda at: {"extra": reference}))
    assert engine.feed.quotes > 200 and not engine.feed.refusals


def test_closing_auction_status_stops_fills_and_reports_the_open_position():
    def items():
        for item in day(lambda m: 1912.0):
            if isinstance(item, FeedFrame) and item.receive_time > CONFIG.at(12, 0):
                yield FeedFrame(item.receive_time, status(item.receive_time, CLOSING_START), "r", 1)
                return
            yield item

    engine = run(items())
    report = engine.report()
    assert report["open_shares"] == 2 and report["realised_result"] is None
    assert "NOT_FLAT_BY_DEADLINE" in kinds(engine)


def test_thin_book_fills_only_part_and_never_more_than_two():
    engine = run(day(change=lambda at: {"quantity": 10}))  # 10% participation is one share
    bought = [f for f in engine.report()["fills"] if f["side"] == "BUY"]
    assert [f["quantity"] for f in bought] == [1, 1]
    assert engine.report()["open_shares"] == 0


def test_operator_stop_keeps_holdings_and_ignores_later_prices():
    items = list(day(until=CONFIG.at(9, 50)))
    engine = run([])
    for item in items:
        at = item.receive_time if isinstance(item, FeedFrame) else item.at
        for step in range(8, 0, -1):
            if isinstance(item, FeedFrame) and item.seq > 3:
                engine.on_time(at - timedelta(milliseconds=500 * step - 100))
        engine.on_item(item, at)
    assert engine.held == 2
    engine.stop(engine.now, "OPERATOR_STOP")
    before = len(engine.journal.records)
    engine.on_time(CONFIG.at(15, 6))
    assert engine.held == 2 and len(engine.journal.records) == before
    assert engine.halted == "OPERATOR_STOP"


def test_clock_jump_backwards_halts():
    engine = run([])
    engine.on_time(CONFIG.at(9, 20))
    engine.on_time(CONFIG.at(9, 19))
    assert engine.halted == "LOCAL_CLOCK_WENT_BACKWARDS"


def test_selected_limits_match_the_operator_selection():
    broker, risk, plan = CONFIG.broker(), CONFIG.risk(), CONFIG.spec().plan
    assert broker.initial_cash_inr == 10000 and plan.capital * plan.position_fraction == 5000
    assert risk.max_position_fraction == Decimal("0.5") and CONFIG.daily_loss_limit == 200
    assert plan.modelled_loss_budget == 100 and plan.cash_reserve == 200
    assert CONFIG.max_shares == 2 and SOURCE == PROVIDER_ID


def test_a_brief_high_between_updates_still_sets_the_range():
    """28 December 2026: sampled prices missed the true high and bought too early."""

    def spike(at):
        start = at.replace(second=0, microsecond=0) - timedelta(minutes=1)
        if start != CONFIG.at(9, 15):
            return {}
        return {"candles": [("I1", 1900.0, 1911.5, 1900.0, 1906.0, 500, ms(start))]}

    engine = run(day(change=spike, until=CONFIG.at(9, 50)))
    assert engine.signal["range_high"] == Decimal("1911.5")
    assert engine.report()["candles_used"] > 30


def test_a_forming_candle_is_ignored_and_a_correction_counts_until_the_decision():
    from types import SimpleNamespace as Row

    from simulation.trial_paper.bars import MinuteBars

    start = CONFIG.session_open
    bars = MinuteBars(start, CONFIG.last_signal_close, CONFIG.bar_settle, CONFIG.bar_wait)

    def send(seconds, close):
        candle = Row(interval="I1", ts=start, open=1.0, high=9.0, low=1.0, close=close, volume=5)
        bars.add(Row(candles=(candle,)), start + timedelta(seconds=seconds))

    send(30, 2.0)
    send(62, 3.0)
    send(63, 4.0)
    assert not bars.close_due(start + timedelta(seconds=64), "X", "Y")
    assert bars.close_due(start + timedelta(seconds=65), "X", "Y")
    send(75, 5.0)
    assert bars.final[0].market_data.close == 4.0 and bars.late_corrections == 1


def held_back(minute, seconds):
    """Frames whose candle for one minute only shows up `seconds` after that minute ended."""

    def change(at):
        start = at.replace(second=0, microsecond=0) - timedelta(minutes=1)
        late = start == minute and at < start + timedelta(minutes=1, seconds=seconds)
        return {"candles": []} if late else {}

    return change


@pytest.mark.parametrize("minute", [CONFIG.at(9, 20), CONFIG.at(9, 35)])
def test_a_slow_candle_is_waited_for_and_a_missing_one_blocks(minute):
    """29 December 2026: candles up to 48 seconds late blocked 14 stocks."""
    slow = run(day(change=held_back(minute, 45), until=CONFIG.at(9, 50)))
    assert minute not in [t for t, _ in slow.bars.missing] and slow.entry == "SUBMITTED"
    never = run(day(change=held_back(minute, 60), until=CONFIG.at(9, 50)))
    assert "NO_PROVIDER_CANDLE" in never.entry and never.report()["fills"] == []


def test_an_ordinary_candle_is_judged_soon_after_it_arrives():
    engine = run(day(until=CONFIG.at(9, 50)))
    after = engine.signal["decision_at"] - CONFIG.at(9, 41)
    assert timedelta(0) < after < timedelta(seconds=8)


def test_an_opening_price_outside_its_own_first_candle_does_not_halt():
    """29 December 2026: ten stocks halted at 09:16 on exactly this."""

    def auction(at):
        start = at.replace(second=0, microsecond=0) - timedelta(minutes=1)
        if start != CONFIG.session_open:
            return {}
        return {"candles": [("I1", 1911.0, 1908.0, 1902.0, 1906.0, 500, ms(start))]}

    engine = run(day(change=auction, until=CONFIG.at(9, 50)))
    assert engine.halted is None and engine.signal["range_high"] == 1911
