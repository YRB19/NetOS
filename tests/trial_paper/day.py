"""Synthetic SUNPHARMA day as encoded Upstox frames. TEST ONLY: prices are invented."""

from datetime import date, timedelta

from data.live.feed_contract import FeedFrame, TransportEvent, TransportEventKind
from markets.lane import DataProvenance
from simulation.trial_paper.config import TrialConfig
from simulation.trial_paper.journal import TrialJournal
from tests.slice13b import pb
from tools.trial_paper import build_engine, drive_replay

CONFIG = TrialConfig(date(2026, 12, 28))
KEY = b"k" * 32
NORMAL_OPEN, CLOSING_START = 2, 4


def ms(at):
    return int(at.timestamp() * 1000)


def status(at, value=None, extension=None):
    info = b""
    if value is not None:
        info += pb.b(1, pb.b(1, "NSE_EQ") + pb.v(2, value))
    if extension:  # field 2 is the closing auction, field 3 the pre-open session
        info += pb.b(extension, pb.b(1, "NSE_EQ") + pb.b(2, pb.b(1, "X") + pb.v(2, ms(at))))
    return pb.v(1, 2) + pb.v(3, ms(at)) + pb.b(4, info)


def price_at(at, after):
    minute = (at - CONFIG.session_open) / timedelta(minutes=1)
    if minute < 15:
        return 1900.0 + 2.0 * (int(minute * 4) % 6)  # range 1900 to 1910
    if minute < 25:
        return 1906.0
    return 1912.0 if minute < 27 else after(minute)


def candle(at, after):
    """The provider candle for the minute before `at`, from the same invented prices."""
    start = at.replace(second=0, microsecond=0) - timedelta(minutes=1)
    seen = [price_at(start + timedelta(seconds=s), after) for s in range(0, 60, 4)]
    return ("I1", seen[0], max(seen), min(seen), seen[-1], 500, ms(start))


def quote(at, price, *, quantity=5000, volume=0, sent=None, extra=b"", candles=()):
    depth = [(quantity, price, quantity, round(price + 0.1, 1))]
    feed = pb.feed(price, ms(at) - 40, depth=depth, vtt=volume, candles=candles)
    if extra:
        inner = pb.b(1, pb.ltpc(price, ms(at) - 40, 7))
        inner += pb.b(2, pb.b(1, pb.quote(*depth[0]))) + pb.v(6, volume) + extra
        feed = pb.b(2, pb.b(1, inner))
    return pb.response({CONFIG.stock.key: feed}, ts=ms(sent or at) - 30)


def day(after=lambda m: 1912.0, *, start=None, until=None, skip=lambda at: False, change=None):
    """Connect at 09:00, pre-open status, then one frame every four seconds from 09:15."""
    at, seq = start or CONFIG.at(9, 0), 1
    yield TransportEvent(TransportEventKind.CONNECTED, at, "r")
    yield TransportEvent(TransportEventKind.SUBSCRIBED, at, "r")
    yield FeedFrame(at + timedelta(seconds=1), status(at, 0, extension=3), "r", seq)
    at = max(at + timedelta(seconds=2), CONFIG.session_open + timedelta(milliseconds=200))
    yield FeedFrame(at, status(at, NORMAL_OPEN), "r", seq + 1)
    volume, seq = 1000, 3
    while at < (until or CONFIG.at(15, 12)):
        at += timedelta(seconds=4)
        if skip(at):
            continue
        volume, seq = volume + 10, seq + 1
        args = {"volume": volume, "candles": [candle(at, after)], **(change(at) if change else {})}
        yield FeedFrame(at, quote(at, price_at(at, after), **args), "r", seq)


def run(items, *, path=None, config=CONFIG):
    engine = build_engine(config, TrialJournal(KEY, path), DataProvenance.REPLAY)
    drive_replay(engine, items, config.at(15, 12))
    return engine


def kinds(engine):
    return [r["kind"] for r in engine.journal.records if r["kind"] != "FEED"]
