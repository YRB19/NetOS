import json
from datetime import date

import pytest

from simulation.trial_paper.config import Stock, TrialConfig
from tools import trial_paper, trial_research
from tools.trial_research import MINUTES, replay_day, usable

CONFIG = TrialConfig(date(2026, 12, 29))


def prices(after):
    """Invented day: range 1990 to 2000, breakout close at 09:30, then `after`."""
    rows = []
    for i, minute in enumerate(MINUTES):
        p = 1995.0 if i < 15 else 2001.0 if i == 15 else after
        high, low = (2000.0, 1990.0) if i < 15 else (p, p)
        rows.append([f"2026-12-01T{minute}:00+05:30", p, high, low, p, 100, 0])
    return rows


def test_past_days_follow_the_trial_rule_after_costs():
    flat = replay_day(prices(2001.0), CONFIG)
    assert (
        flat[0] == "closing time" and flat[2] == "09:31" and -22 < flat[1] < -15
    )  # no move still costs money
    rows = prices(2001.0)
    rows[40][3] = 1985.0
    assert replay_day(rows, CONFIG)[0] == "stop"
    rows = prices(2001.0)
    rows[40][2] = 2100.0
    what, money, _ = replay_day(rows, CONFIG)
    assert what == "target" and money > 0
    rows[40][3] = 1985.0
    assert replay_day(rows, CONFIG)[0] == "stop"  # both touched: assume the worse one
    assert replay_day(prices(2001.0)[1:], CONFIG) is None
    assert replay_day([[*r[:4], 1995.0, 100, 0] for r in prices(2001.0)], CONFIG) == (
        "no trade",
        0.0,
        "",
    )


def test_only_ordinary_shares_can_be_chosen():
    row = {
        "segment": "NSE_EQ",
        "instrument_type": "EQ",
        "security_type": "NORMAL",
        "trading_symbol": "ABC",
        "instrument_key": "NSE_EQ|INE000A01001",
        "tick_size": 5.0,
    }
    assert str(usable(row).tick_size) == "0.05"
    assert usable({**row, "security_type": "SME"}) is None
    assert usable({**row, "instrument_key": "NSE_EQ|INF000A01001"}) is None  # a fund
    with pytest.raises(ValueError):
        Stock("../x", row["instrument_key"], CONFIG.stock.tick_size)


def test_a_session_needs_a_researched_stock_for_its_own_date(tmp_path, monkeypatch):
    monkeypatch.setattr(trial_paper, "ROOT", tmp_path)
    assert trial_paper.load_config(date(2026, 12, 28)).stock.symbol == "SUNPHARMA"
    with pytest.raises(SystemExit, match="No stock is chosen"):
        trial_paper.load_config(date(2026, 12, 29))
    (tmp_path / "stocks").mkdir()
    saved = {
        "date": "2026-12-29",
        "max_buys": 2,
        "ai": False,
        "stocks": [
            {"symbol": f"ABC{i}", "key": f"NSE_EQ|INE000A0100{i}", "tick_size": "0.05"}
            for i in range(3)
        ],
    }
    path = tmp_path / "stocks" / "2026-12-29.json"
    path.write_text(json.dumps(saved))
    config = trial_paper.load_config(date(2026, 12, 29))
    assert [s.symbol for s in config.stocks] == ["ABC0", "ABC1", "ABC2"] and not config.ai
    saved["stocks"][1] = saved["stocks"][0]
    path.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="twice"):
        trial_paper.load_config(date(2026, 12, 29))


def test_the_earliest_breakouts_get_the_slots():
    first = {"d1": ("stop", -10.0, "09:40"), "d2": ("no trade", 0.0, "")}
    second = {"d1": ("target", 20.0, "09:31")}
    assert trial_research.account_days([first, second], 1) == [("d1", 1, 20.0), ("d2", 0, 0)]
    assert trial_research.account_days([first, second], 2)[0] == ("d1", 2, 10.0)
    assert trial_research.fits(450) and trial_research.fits(900)
    assert not trial_research.fits(500) and not trial_research.fits(200)
    assert not trial_research.fits(2000)
