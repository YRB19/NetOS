"""The console's view of a trial session: display only, and never able to disturb trading."""

import json
import threading

import pytest

from console_api.errors import ApiError
from console_api.server import route
from console_api.store import ArtifactStore
from data.live.capture import FrameCaptureWriter
from data.live.feed_contract import FeedFrame
from markets.lane import DataProvenance
from simulation.trial_paper.journal import TrialJournal
from simulation.trial_paper.status import StatusFile
from tests.trial_paper import day as D
from tools import trial_paper as cli


def status_for(tmp_path, name="2026-12-28"):
    folder = tmp_path / "trial" / name
    folder.mkdir(parents=True)
    return StatusFile(folder / "status.json", D.CONFIG)


def shown(tmp_path, **query):
    kind, body = route(ArtifactStore(tmp_path), "/api/trial-session", query)
    assert kind == "json"
    return json.loads(json.dumps(body))


def test_a_held_position_reaches_the_console_with_its_levels(tmp_path):
    status = status_for(tmp_path)
    engine = D.run(D.day(until=D.CONFIG.at(10, 0)))
    status.write("RUNNING", D.CONFIG.at(10, 0), engine)
    body = shown(tmp_path)
    assert (body["chosen"], body["phase"], body["trading_day"]) == (
        "2026-12-28",
        "RUNNING",
        "2026-12-28",
    )
    assert body["report"]["open_shares"] == 2
    assert float(body["stop"]) < float(body["report"]["fills"][0]["price"]) < float(body["target"])
    assert (float(body["range"]["low"]), float(body["range"]["high"])) == (1900, 1910)
    assert body["price"]["bid"] and body["marked_result"] is not None
    assert body["execution_authorized"] is False
    assert "REDACTED" not in json.dumps(body)


def test_server_redaction_leaves_the_page_fields_readable(tmp_path):
    from http.client import HTTPConnection

    from console_api.server import make_server

    status_for(tmp_path).write("WAITING", D.CONFIG.at(8, 45))
    server = make_server(str(tmp_path), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        link = HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
        link.request("GET", "/api/trial-session")
        text = link.getresponse().read().decode()
    finally:
        server.shutdown()
        server.server_close()
    assert "REDACTED" not in text
    assert json.loads(text)["available"] == ["2026-12-28"]


def test_newest_trading_session_is_chosen_and_bad_names_are_refused(tmp_path):
    with pytest.raises(ApiError) as none:
        shown(tmp_path)
    assert none.value.code == "NO_TRIAL_SESSION"
    for name in ("2026-12-24", "2026-12-28-record", "2026-12-28"):
        status_for(tmp_path, name).write("WAITING", D.CONFIG.at(8, 45))
    assert shown(tmp_path)["chosen"] == "2026-12-28"
    assert shown(tmp_path, session="2026-12-24")["chosen"] == "2026-12-24"
    for bad in ("2026-12-01", "../../etc"):
        with pytest.raises(ApiError):
            shown(tmp_path, session=bad)
    (tmp_path / "trial" / "2026-12-28" / "status.json").write_text("{broken")
    with pytest.raises(ApiError):
        shown(tmp_path)


def test_display_changes_no_decision_and_its_failure_changes_nothing(tmp_path):
    items = list(D.day(until=D.CONFIG.at(10, 0)))
    broken = StatusFile(tmp_path / "missing" / "status.json", D.CONFIG)

    def drive(status):
        engine = cli.build_engine(D.CONFIG, TrialJournal(D.KEY), DataProvenance.REPLAY)
        clock = items[0].at
        for item in items:
            at = item.receive_time if isinstance(item, FeedFrame) else item.at
            while clock + cli.STEP < at:
                clock += cli.STEP
                engine.on_time(clock)
            clock = at
            engine.on_item(item, at)
            if status is not None:
                status.tick(at, engine)
        return engine.journal.records, engine.report()

    plain = drive(None)
    assert plain[1]["open_shares"] == 2
    assert plain == drive(broken) == drive(status_for(tmp_path))
    assert broken.failed


def test_the_live_loop_updates_the_page_even_without_prices(tmp_path):
    status, release = status_for(tmp_path), threading.Event()

    def silent():
        release.wait(10)
        yield from ()

    now = D.CONFIG.at(9, 5)
    writes = []
    status.write = lambda phase, *_, **__: (writes.append(phase), release.set())
    cli.record_and_drive(
        silent(),
        FrameCaptureWriter(tmp_path / "frames.ndjson"),
        None,
        end=D.CONFIG.at(15, 35),
        stop_file=tmp_path / "STOP",
        stopped=threading.Event(),
        now=lambda: now,
        show=lambda *_: None,
        status=status,
    )
    assert writes == ["RUNNING"]


def test_page_that_cannot_start_does_not_stop_the_session():
    def refuse(*_, **__):
        raise OSError

    said = []
    assert cli.start_ui(spawn=refuse, show=said.append) is None
    assert "session is fine" in said[0]


def test_candles_use_finished_upstox_minutes_and_sample_the_current_one(tmp_path):
    from types import SimpleNamespace as Row

    from tools.trial_candles import Candles, new_lines, write

    at = D.CONFIG.at
    candles = Candles(D.CONFIG.session_open)

    def quote(received, ltp, start, close):
        row = Row(interval="I1", ts=start, open=10.0, high=12.0, low=9.0, close=close)
        candles.quote(Row(candles=(row,), event_time=received, ltp=ltp), received)

    quote(at(9, 15), 11.0, at(9, 14), 1.0)  # before the open
    quote(at(9, 16), 13.0, at(9, 15), 11.5)
    quote(at(9, 16), 12.0, at(9, 16), 99.0)  # still forming, so the provider value waits
    assert [r[1:] for r in candles.rows()] == [
        [10.0, 12.0, 9.0, 11.5, True],
        [13.0, 13.0, 12.0, 12.0, False],
    ]
    status_for(tmp_path).write("WAITING", at(8, 45))
    assert shown(tmp_path)["candles"] is None
    write(tmp_path / "trial" / "2026-12-28" / "candles.json", {"SUNPHARMA": candles})
    assert len(shown(tmp_path)["candles"]) == 2

    half = tmp_path / "lines"
    half.write_bytes(b"one\ntw")
    lines, offset = new_lines(half, 0)
    assert (lines, offset) == (["one"], 4)
    half.write_bytes(b"one\ntwo\n")
    assert new_lines(half, offset) == (["two"], 8)
    assert new_lines(half, 8) == ([], 8)
