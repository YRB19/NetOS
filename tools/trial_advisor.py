"""Asks Claude, through the Claude Code login already on this Mac, and hands back its answer.

Claude runs with no tools, no project files and no saved chat. A failure or a slow answer
returns nothing, and the session then follows its fixed rule.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from simulation.trial_paper.advice import Advice, Question, read_answer

MODEL = "claude-sonnet-5-6"
TIMEOUT = 25
PLACES = (Path.home() / ".local/bin/claude", Path("/opt/homebrew/bin/claude"))


def find_claude() -> str | None:
    return shutil.which("claude") or next((str(p) for p in PLACES if p.is_file()), None)


class ClaudeAdvisor:
    def __init__(self, *, run=subprocess.run, program: str | None = None, model: str = MODEL):
        self._run, self._program, self._model = run, program or find_claude(), model
        self._pool = ThreadPoolExecutor(8, thread_name_prefix="advisor")
        self.deliver = lambda advice: None
        self.asked = self.failed = 0

    def ask(self, question: Question) -> None:
        self.asked += 1
        self._pool.submit(self._work, question)

    def _work(self, question: Question) -> None:
        answers = self.answer(question)
        self.failed += not answers
        for advice in answers:
            self.deliver(advice)

    def answer(self, question: Question) -> list[Advice]:
        if self._program is None:
            return []
        command = [self._program, "-p", "--model", self._model, "--tools", ""]
        command += ["--setting-sources", "", "--strict-mcp-config", "--no-session-persistence"]
        command += ["--output-format", "json"]
        # Not a child of whichever Claude session started this program.
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        began = time.monotonic()
        try:
            with tempfile.TemporaryDirectory() as empty:
                done = self._run(
                    command,
                    input=question.text,
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT,
                    cwd=empty,
                    env=env,
                )
            body = json.loads(done.stdout)
            if done.returncode != 0 or body.get("is_error"):
                return []
            took = round(time.monotonic() - began, 1)
            return read_answer(question, str(body["result"]), self._model, took)
        except Exception:  # noqa: BLE001 - no answer is a normal, handled outcome
            return []

    def close(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
