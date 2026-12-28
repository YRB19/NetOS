import json
import os
import subprocess
import threading
from datetime import timedelta
from types import SimpleNamespace

import pytest

from data.live.capture import FrameCaptureWriter, read_capture
from data.live.feed_contract import FeedFrame
from markets.lane import DataProvenance
from risk_execution.broker.adapters.governed_paper import GovernedPaperBroker
from risk_execution.broker.quote_policy import TRIAL_RECEIPT_BASIS
from simulation.trial_paper.journal import TrialJournal, load_or_create_key, verify_journal
from tests.trial_paper.day import CONFIG, KEY, day, run
from tools import local_credentials
from tools.trial_paper import build_engine, record_and_drive


def test_governed_sessions_refuse_the_trial_clock():
    from governance.config.paper_authority import PaperSessionAuthority

    authority = object.__new__(PaperSessionAuthority)
    with pytest.raises(ValueError, match="refuse the trial receipt clock"):
        GovernedPaperBroker(CONFIG.broker(), None, authority=authority, clock=lambda: None)


def test_trial_clock_cannot_be_mixed_with_a_source_clock():
    from dataclasses import replace

    policy = CONFIG.broker().quote_policy
    with pytest.raises(ValueError, match="cannot be mixed"):
        replace(
            policy,
            allowed_book_time_bases=frozenset({TRIAL_RECEIPT_BASIS, "SOURCE_BOOK_UPDATE"}),
        )


def test_journal_detects_edits_and_refuses_reuse(tmp_path):
    path = tmp_path / "journal.ndjson"
    engine = run(day(until=CONFIG.at(9, 50)), path=path)
    assert verify_journal(path, KEY) == engine.journal.records
    with pytest.raises(FileExistsError):
        TrialJournal(KEY, path)
    with pytest.raises(ValueError, match="line 1 fails"):
        verify_journal(path, b"x" * 32)
    path.write_text(path.read_text().replace('"quantity": 2', '"quantity": 3', 1))
    with pytest.raises(ValueError, match="fails verification"):
        verify_journal(path, KEY)


def test_local_key_is_private_and_stable(tmp_path):
    path = tmp_path / "trial" / "local.key"
    key = load_or_create_key(path)
    assert len(key) == 32 and load_or_create_key(path) == key
    os.chmod(path, 0o644)
    with pytest.raises(ValueError):
        load_or_create_key(path)


def test_recording_replays_to_the_same_decisions(tmp_path):
    items = list(day(until=CONFIG.at(9, 50)))
    writer = FrameCaptureWriter(tmp_path / "frames.ndjson")
    for item in items[:400]:
        (writer.write_frame if isinstance(item, FeedFrame) else writer.write_event)(item)
    replayed = run(read_capture(tmp_path / "frames.ndjson"))
    assert json.dumps(replayed.journal.records) == json.dumps(run(items[:400]).journal.records)


def test_trading_fault_never_stops_the_recording(tmp_path):
    items = list(day(until=CONFIG.at(9, 20)))
    saved = []
    writer = SimpleNamespace(write_frame=saved.append, write_event=saved.append)
    engine = build_engine(CONFIG, TrialJournal(KEY), DataProvenance.REPLAY)

    def broken(*args, **kwargs):
        raise OSError("disk full")

    engine.on_item = broken
    failure, fault = record_and_drive(
        iter(items),
        writer,
        engine,
        end=CONFIG.at(15, 35),
        stop_file=tmp_path / "STOP",
        stopped=threading.Event(),
        now=lambda: CONFIG.at(9, 20),
        show=lambda text: None,
    )
    assert len(saved) == len(items) and failure is None and fault == "TRADING_FAULT:OSError"


def test_stop_file_and_recording_failure_are_reported(tmp_path):
    (tmp_path / "STOP").touch()
    engine = build_engine(CONFIG, TrialJournal(KEY), DataProvenance.REPLAY)

    def refuse(item):
        raise OSError("disk full")

    failure, _ = record_and_drive(
        day(until=CONFIG.at(9, 16)),
        SimpleNamespace(write_frame=refuse, write_event=lambda e: None),
        engine,
        end=CONFIG.at(15, 35),
        stop_file=tmp_path / "STOP",
        stopped=threading.Event(),
        now=lambda: CONFIG.at(9, 15) + timedelta(seconds=1),
        show=lambda text: None,
    )
    assert failure == "RECORDING_FAILED:OSError" and engine.halted == "OPERATOR_STOP"


def test_token_lookup_prefers_environment_and_fails_closed(monkeypatch):
    calls = []

    def fake(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, "from-keychain\n", "")

    monkeypatch.setenv(local_credentials.ENV_NAME, "from-env")
    assert local_credentials.upstox_token(run=fake) == "from-env" and not calls
    monkeypatch.delenv(local_credentials.ENV_NAME)
    assert local_credentials.upstox_token(run=fake) == "from-keychain"
    missing = subprocess.CompletedProcess([], 44, "", "not found")
    assert local_credentials.upstox_token(run=lambda *a, **k: missing) is None
    spaced = subprocess.CompletedProcess([], 0, "two words\n", "")
    assert local_credentials.upstox_token(run=lambda *a, **k: spaced) is None
