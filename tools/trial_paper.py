"""Trial paper session on the live Upstox feed: virtual money only, no order route exists.

    python -m tools.trial_paper check                     # token, power, disk and clock
    python -m tools.trial_paper run --date 2026-12-28     # waits for 09:00, records, trades
    python -m tools.trial_paper run --date 2026-12-28 --record-only
    python -m tools.trial_paper replay --date 2026-12-28 --capture PATH/frames.ndjson
    python -m tools.trial_paper verify --date 2026-12-28
    python -m tools.trial_paper ui                        # look at saved sessions

Raw frames are saved before anything reads them. Each date can be run once. Ctrl-C, or
creating a file called STOP in the session folder, stops trading and leaves holdings open.
"""

from __future__ import annotations

import argparse
import heapq
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from data.live.capture import FrameCaptureWriter, read_capture
from data.live.feed_contract import FeedFrame, ReconnectPolicy
from data.live.upstox_trial_gate import UpstoxTrialGate
from data.live.upstox_v3 import InstrumentRef
from markets.lane import DataProvenance
from risk_execution.broker.quote_policy import TRIAL_RECEIPT_BASIS
from simulation.trial_paper.advice import Advice
from simulation.trial_paper.book import TrialBook
from simulation.trial_paper.config import (
    IST,
    LABEL,
    TEST_STOCK,
    VENUE,
    BookConfig,
    Stock,
    TrialConfig,
)
from simulation.trial_paper.engine import TrialEngine
from simulation.trial_paper.journal import (
    TrialJournal,
    _encode,
    load_or_create_key,
    verify_journal,
)
from simulation.trial_paper.status import StatusFile
from tools.local_credentials import upstox_token
from tools.trial_advisor import ClaudeAdvisor, find_claude

ROOT = Path.home() / "Library/Application Support/NetOS/trial"
STEP = timedelta(milliseconds=250)
MIN_FREE_BYTES = 2 * 1024**3
UI_PORT = 8765
RECONNECT = ReconnectPolicy(60, (1, 2, 5, 10, 30))


def utc_now() -> datetime:
    return datetime.now(UTC)


def load_config(day: date) -> TrialConfig | BookConfig:
    """The researched stocks for this date. Only the first test day had a fixed stock."""
    if day == date(2026, 12, 28):
        return TrialConfig(day, TEST_STOCK)
    path = ROOT / "stocks" / f"{day.isoformat()}.json"
    if not path.is_file():
        raise SystemExit(f"No stock is chosen for {day}. Run: python -m tools.trial_research")
    chosen = json.loads(path.read_text(encoding="utf-8"))
    if chosen["date"] != day.isoformat():
        raise SystemExit(f"{path} is for another date.")
    stocks = [Stock(s["symbol"], s["key"], Decimal(s["tick_size"])) for s in chosen["stocks"]]
    # A day's file may set its own account; anything it leaves out keeps the usual limit.
    limits = {n: Decimal(str(chosen[n])) for n in ("capital", "daily_loss_limit") if n in chosen}
    if "max_shares" in chosen:
        limits["max_shares"] = chosen["max_shares"]
    return BookConfig(day, tuple(stocks), chosen["max_buys"], ai=chosen["ai"], **limits)


def build_gate(clock: TrialConfig, stocks, provenance: DataProvenance) -> UpstoxTrialGate:
    policy = clock.broker().quote_policy
    assert policy is not None
    return UpstoxTrialGate(
        {stock.key: InstrumentRef(stock.symbol, VENUE) for stock in stocks},
        provenance,
        opens_at=clock.session_open,
        closes_at=clock.continuous_close,
        max_lag=policy.max_book_delivery_lag,
        book_time_basis=TRIAL_RECEIPT_BASIS,
    )


def build_engine(
    config: TrialConfig | BookConfig, journal: TrialJournal, provenance: DataProvenance, ask=None
) -> TrialEngine | TrialBook:
    if isinstance(config, BookConfig):
        gate = build_gate(config.clock, config.stocks, provenance)
        return TrialBook(config, journal, provenance, gate, ask)
    gate = build_gate(config, [config.stock], provenance)
    return TrialEngine(config, journal, provenance, gate.stocks[config.stock.symbol])


def recorded_advice(records: list[dict]) -> list[tuple[datetime, Advice]]:
    """The AI's answers from a journal, so that a replay needs no AI and decides the same."""
    rows = [r for r in records if r["kind"] == "AI_ANSWER"]
    return [
        (
            datetime.fromisoformat(r["at"]),
            Advice(
                r["data"]["question"],
                r["data"]["stock"],
                *(r["data"][name] for name in ("verdict", "reason", "model", "seconds", "score")),
            ),
        )
        for r in rows
    ]


def drive_replay(engine, items, end: datetime, advice=()) -> None:
    """Replay with the same quarter-second timer the live loop uses."""
    clock = None
    timed = ((i.receive_time if isinstance(i, FeedFrame) else i.at, i) for i in items)
    for at, item in heapq.merge(timed, advice, key=lambda pair: pair[0]):
        clock = at if clock is None else clock
        while clock + STEP < at:
            clock += STEP
            engine.on_time(clock)
        clock = max(clock, at)
        engine.on_item(item, clock)
    while clock is not None and clock < end:
        clock += STEP
        engine.on_time(clock)


def start_ui(*, port: int = UI_PORT, spawn=subprocess.Popen, show=print):
    """The read-only console, as a separate process so that it cannot disturb the session."""
    command = [sys.executable, "-m", "console_api", "--root", str(ROOT.parent), "--port", str(port)]
    quiet = subprocess.DEVNULL
    try:
        # Its own session, so Ctrl-C ends the recording first and the page can show the report.
        page = spawn(command, stdout=quiet, stderr=quiet, start_new_session=True)
        time.sleep(1.5)
        if page.poll() is not None:
            show(f"The page could not start: port {port} is in use. The session is fine.")
            show(
                f"If a page from an earlier run is still open, try http://127.0.0.1:{port}/#/paper"
            )
            return None
        spawn(["/usr/bin/open", f"http://127.0.0.1:{port}/#/paper"], stdout=quiet, stderr=quiet)
    except OSError:
        show("The page could not start. The session is fine without it.")
        return None
    show(f"Live page: http://127.0.0.1:{port}/#/paper")
    return page


def start_candles(day: date, record_only: bool, *, spawn=subprocess.Popen, show=print):
    """Chart candles, built from the recording by a separate process."""
    command = [sys.executable, "-m", "tools.trial_candles", "--date", day.isoformat()]
    command += ["--record-only"] if record_only else []
    quiet = subprocess.DEVNULL
    try:
        spawn(command, stdout=quiet, stderr=quiet, start_new_session=True)
    except OSError:
        show("The chart candles could not start. The session is fine without them.")


def hold_ui(page) -> None:
    if page is None:
        return
    print("The page stays open. Press Ctrl-C to close it.")
    try:
        page.wait()
    except KeyboardInterrupt:
        pass
    finally:
        page.terminate()


def record_and_drive(
    items,
    writer,
    engine,
    *,
    end,
    stop_file,
    stopped,
    now=utc_now,
    show=print,
    status=None,
    advisor=None,
):
    """Reader thread: save, then queue. This thread: trade. A trading fault never stops saving."""
    inbox: queue.Queue = queue.Queue()
    failure: list[str] = []
    if advisor is not None:
        advisor.deliver = inbox.put

    def read() -> None:
        try:
            for item in items:
                if isinstance(item, FeedFrame):
                    writer.write_frame(item)
                else:
                    writer.write_event(item)
                    show(f"{now().astimezone(IST):%H:%M:%S} feed {item.kind.value}")
                inbox.put(item)
        except Exception as error:  # noqa: BLE001 - reported below without its message
            failure.append(f"RECORDING_FAILED:{type(error).__name__}")
        finally:
            inbox.put(None)

    reader = threading.Thread(target=read, name="trial-recorder", daemon=True)
    reader.start()
    shown, fault = 0, None
    try:
        while True:
            try:
                item = inbox.get(timeout=STEP.total_seconds())
            except queue.Empty:
                item = False
            if item is None:
                break
            if engine is not None and fault is None:
                try:
                    if stop_file.exists():
                        engine.stop(now(), "OPERATOR_STOP")
                    if item:
                        engine.on_item(item, now())
                    else:
                        engine.on_time(now())
                except Exception as error:  # noqa: BLE001 - e.g. the journal cannot be written
                    fault = f"TRADING_FAULT:{type(error).__name__}"
                    show(f"{fault}. Trading is off; recording continues.")
                for row in engine.journal.records[shown:]:
                    if row["kind"] != "FEED":
                        show(f"{now().astimezone(IST):%H:%M:%S} {row['kind']} {row['data']}")
                shown = len(engine.journal.records)
            if status is not None:
                status.tick(now(), engine, fault)
            if now() >= end:
                stopped.set()
    except KeyboardInterrupt:
        show("Stopping.")
    stopped.set()
    reader.join(timeout=15)
    if engine is not None and fault is None and now() < end:
        engine.stop(now(), failure[0] if failure else "SESSION_ENDED_EARLY")
    return (failure[0] if failure else None), fault


def checks(token: str | None) -> list[tuple[str, bool, str]]:
    import requests

    rows = [("Upstox token saved", bool(token), "")]
    if token:
        try:
            before = time.time()
            reply = requests.get(
                "https://api.upstox.com/v2/market/status/NSE",
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                timeout=15,
                allow_redirects=False,
            )
            after = time.time()
            rows.append(("Upstox accepts the token", reply.status_code == 200, ""))
            sent = datetime.strptime(reply.headers["Date"], "%a, %d %b %Y %H:%M:%S GMT")
            server = sent.replace(tzinfo=UTC).timestamp()
            # The header has whole seconds, so allow one on top of the request time.
            rows.append(("Mac clock agrees", before - 2 <= server + 0.5 <= after + 1.5, ""))
        except (requests.RequestException, KeyError, ValueError) as error:
            rows.append(("Upstox reachable", False, type(error).__name__))
    existing = next(p for p in (ROOT, *ROOT.parents) if p.exists())
    free = shutil.disk_usage(existing).free
    rows.append(("Disk space", free >= MIN_FREE_BYTES, f"{free / 1024**3:.0f} GB free"))
    power = subprocess.run(["/usr/bin/pmset", "-g", "batt"], capture_output=True, text=True)
    charge = re.search(r"(\d+)%", power.stdout)
    level = int(charge[1]) if charge else 0
    # A nearly full battery outlasts the session, so a morning power cut need not lose the day.
    plugged = "AC Power" in power.stdout
    # Not a reason to refuse: without Claude the session follows its fixed rule.
    rows.append(("Claude found", True, "yes" if find_claude() else "NO, fixed rule only"))
    rows.append(("Power", plugged or level >= 80, "plugged in" if plugged else f"battery {level}%"))
    return rows


def show_checks(token: str | None) -> bool:
    rows = checks(token)
    for name, passed, detail in rows:
        print(f"{'ok  ' if passed else 'FAIL'} {name}{': ' + detail if detail else ''}")
    return all(passed for _, passed, _ in rows)


def run(day: date, record_only: bool) -> int:
    config, token = load_config(day), upstox_token()
    end = config.at(15, 35)
    if utc_now() >= end:
        print("That session is already over.")
        return 2
    if not show_checks(token):
        print("Not started. Fix the lines marked FAIL and run it again.")
        return 2
    folder = ROOT / (day.isoformat() + ("-record" if record_only else ""))
    key = load_or_create_key(ROOT / "local.key")
    try:
        folder.mkdir(mode=0o700)
    except FileExistsError:
        print(f"{folder} already exists: each date runs once. --record-only uses its own folder.")
        return 2
    subprocess.Popen(["/usr/bin/caffeinate", "-is", "-w", str(os.getpid())])
    names = config.stocks if isinstance(config, BookConfig) else [config.stock]
    print(f"{LABEL}: {', '.join(s.symbol for s in names)}, virtual money only. Saving to {folder}")
    status = StatusFile(folder / "status.json", config, record_only=record_only)
    status.write("WAITING", utc_now())
    page = start_ui()
    start_candles(day, record_only)
    try:
        return _session(config, token, key, folder, status, record_only)
    finally:
        hold_ui(page)


def _session(config, token, key, folder, status, record_only) -> int:
    from feed_transports.upstox_v3 import UpstoxV3Transport

    end, start = config.at(15, 35), config.at(9, 0)
    if utc_now() < start:
        print(f"Waiting until {start.astimezone(IST):%d %b %H:%M} IST. Keep the lid open.")
    try:
        while (left := (start - utc_now()).total_seconds()) > 0:
            time.sleep(min(left, 5))
            status.write("WAITING", utc_now())
    except KeyboardInterrupt:
        (folder / "status.json").unlink(missing_ok=True)
        folder.rmdir()
        print("Cancelled before the session started.")
        return 1
    engine = advisor = None
    if isinstance(config, BookConfig):
        clock, stocks = config.clock, config.stocks
        advisor = ClaudeAdvisor() if config.ai and not record_only else None
    else:
        clock, stocks = config, (config.stock,)
    if not record_only:
        journal = TrialJournal(key, folder / "journal.ndjson")
        engine = build_engine(
            config, journal, DataProvenance.LIVE, advisor.ask if advisor else None
        )
        journal.write("START", utc_now(), config=config.payload())
        if utc_now() > clock.at(9, 16):
            print("Started after 09:16, so no entry is possible today. Recording anyway.")
    stopped = threading.Event()
    transport = UpstoxV3Transport(
        lambda: token, [s.key for s in stocks], RECONNECT, should_stop=stopped.is_set
    )
    writer = FrameCaptureWriter(folder / "frames.ndjson")
    os.chmod(folder, 0o700)
    failure, fault = record_and_drive(
        transport.items(),
        writer,
        engine,
        end=end,
        stop_file=folder / "STOP",
        stopped=stopped,
        status=status,
        advisor=advisor,
    )
    if advisor is not None:
        advisor.close()
        print(f"Claude was asked {advisor.asked} times; {advisor.failed} gave no usable answer.")
    ended = {"recording_failure": failure, "trading_fault": fault}
    status.write("ENDED", utc_now(), engine, **ended)
    if engine is not None:
        report = {**engine.report(), **ended}
        if fault is None:
            engine.journal.write("REPORT", utc_now(), report=report)
        print(json.dumps(json.loads(_encode(report)), indent=2))
    print(f"Finished. Recording: {'FAILED ' + failure if failure else folder / 'frames.ndjson'}")
    return 2 if failure or fault else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("check")
    modes.add_parser("ui")
    for name in ("run", "replay", "verify"):
        mode = modes.add_parser(name)
        mode.add_argument("--date", type=date.fromisoformat, required=True)
        if name == "run":
            mode.add_argument("--record-only", action="store_true")
        if name == "replay":
            mode.add_argument("--capture", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.mode == "check":
        return 0 if show_checks(upstox_token()) else 2
    if args.mode == "ui":
        ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
        page = start_ui()
        hold_ui(page)
        return 0 if page else 2
    if args.mode == "run":
        return run(args.date, args.record_only)
    if args.mode == "verify":
        key = load_or_create_key(ROOT / "local.key")
        rows = verify_journal(ROOT / args.date.isoformat() / "journal.ndjson", key)
        print(f"{len(rows)} journal records verified.")
        return 0
    if not args.capture.is_file():
        parser.error("--capture must be an existing recording")
    config = load_config(args.date)
    engine = build_engine(config, TrialJournal(b"replay" * 6), DataProvenance.REPLAY)
    saved = ROOT / args.date.isoformat() / "journal.ndjson"
    records = verify_journal(saved, load_or_create_key(ROOT / "local.key"))
    drive_replay(engine, read_capture(args.capture), config.at(15, 35), recorded_advice(records))
    print(json.dumps(json.loads(_encode(engine.report())), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
