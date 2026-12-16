"""Append-only, hash-chained raw-frame capture and replay (Slice 13B).

Raw provider bytes are stored BEFORE any mapping so a captured session can be re-mapped later and\
 must
reproduce identical observations (raw/replay parity). Tamper-EVIDENT, not tamper-proof; single\
 writer.
Capture never stores credentials: transport event details are checked and refused if they look\
 like a
one-time URL, token query parameter or bearer token.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from data.live.feed_contract import FeedFrame, TransportEvent, TransportEventKind
from data.live.reader import StoreError, line_hash

_SECRET_RE = re.compile(r"(?i)(wss?://|[?&](code|token|access_token|session\w*)=|bearer\s+\S)")


class CaptureError(StoreError):
    pass


def _check_clean(text: str) -> None:
    if _SECRET_RE.search(text):
        raise CaptureError("refusing to capture credential-like text")


@dataclass(frozen=True)
class CaptureVerification:
    ok: bool
    count: int
    head_hash: str
    errors: tuple[str, ...]


def verify_capture(path: Path | str) -> CaptureVerification:
    p, prev, n, errs = Path(path), "GENESIS", 0, []
    if not p.exists():
        return CaptureVerification(True, 0, prev, ())
    for i, raw in enumerate(p.read_text(encoding="utf-8").splitlines()):
        try:
            rec = json.loads(raw)
            if rec["prev"] != prev:
                errs.append(f"line {i}: broken chain")
            if rec["hash"] != line_hash(rec["prev"], rec["body"]):
                errs.append(f"line {i}: hash mismatch")
            if (
                rec["body"]["kind"] == "frame"
                and hashlib.sha256(base64.b64decode(rec["body"]["payload_b64"])).hexdigest()
                != rec["body"]["payload_sha256"]
            ):
                errs.append(f"line {i}: payload digest mismatch")
            prev = rec["hash"]
        except (ValueError, KeyError) as exc:
            errs.append(f"line {i}: unreadable ({type(exc).__name__})")
            break
        n += 1
    return CaptureVerification(not errs, n, prev, tuple(errs))


class FrameCaptureWriter:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rep = verify_capture(self.path)
        if not rep.ok:
            raise CaptureError(f"existing capture failed verification: {rep.errors}")
        self._head, self._n = rep.head_hash, rep.count

    def _append(self, body: dict) -> None:
        h = line_hash(self._head, body)
        line = json.dumps({"prev": self._head, "hash": h, "body": body}, sort_keys=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())
        self._head, self._n = h, self._n + 1

    def write_frame(self, fr: FeedFrame) -> None:
        self._append(
            {
                "kind": "frame",
                "run_id": fr.run_id,
                "seq": fr.seq,
                "receive_time": fr.receive_time.isoformat(),
                "payload_b64": base64.b64encode(fr.payload).decode(),
                "payload_sha256": hashlib.sha256(fr.payload).hexdigest(),
            }
        )

    def write_event(self, ev: TransportEvent) -> None:
        _check_clean(ev.detail)
        self._append(
            {
                "kind": "event",
                "run_id": ev.run_id,
                "event": ev.kind.value,
                "at": ev.at.isoformat(),
                "detail": ev.detail,
            }
        )


def read_capture(path: Path | str) -> Iterator[FeedFrame | TransportEvent]:
    """Verified read. Raises CaptureError on any chain/digest failure before yielding anything."""
    rep = verify_capture(path)
    if not rep.ok:
        raise CaptureError(f"capture failed verification: {rep.errors}")
    p = Path(path)
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        b = json.loads(raw)["body"]
        if b["kind"] == "frame":
            yield FeedFrame(
                datetime.fromisoformat(b["receive_time"]),
                base64.b64decode(b["payload_b64"]),
                b["run_id"],
                b["seq"],
            )
        else:
            yield TransportEvent(
                TransportEventKind(b["event"]),
                datetime.fromisoformat(b["at"]),
                b["run_id"],
                b["detail"],
            )
