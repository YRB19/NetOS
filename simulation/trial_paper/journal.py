"""Hash-chained trial journal sealed with a local key.

The seal shows later edits by anyone without the key file. It is not operator authority,
and anyone who can read the key can forge it.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def _plain(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"unsupported journal value {type(value).__name__}")


def _encode(value) -> str:
    return json.dumps(value, sort_keys=True, default=_plain, allow_nan=False)


def load_or_create_key(path: Path) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "wb") as stream:
            stream.write(secrets.token_bytes(32))
            stream.flush()
            os.fsync(stream.fileno())
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        mode, key = os.fstat(stream.fileno()).st_mode, stream.read()
    if len(key) != 32 or mode & 0o077:
        raise ValueError("trial key must be 32 bytes and readable only by its owner")
    return key


def _seal(key: bytes, prev: str, body) -> str:
    return hmac.new(key, (prev + _encode(body)).encode(), hashlib.sha256).hexdigest()


class TrialJournal:
    """Append-only. With no path it stays in memory, which is what a replay uses."""

    def __init__(self, key: bytes, path: Path | None = None):
        self._key, self._path, self._prev = key, path, "GENESIS"
        self.records: list[dict] = []
        if path is not None:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600))

    def write(self, kind: str, at: datetime, **data) -> dict:
        body = json.loads(_encode({"kind": kind, "at": at, "data": data}))
        seal = _seal(self._key, self._prev, body)
        if self._path is not None:
            with open(self._path, "a", encoding="utf-8") as stream:
                stream.write(_encode({"prev": self._prev, "seal": seal, "body": body}) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
        self._prev = seal
        self.records.append(body)
        return body


def verify_journal(path: Path, key: bytes) -> list[dict]:
    prev, bodies = "GENESIS", []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            row = json.loads(line)
            valid = row["prev"] == prev and hmac.compare_digest(
                row["seal"], _seal(key, prev, row["body"])
            )
        except (ValueError, KeyError, TypeError):
            valid = False
        if not valid:
            raise ValueError(f"trial journal line {number} fails verification")
        prev = row["seal"]
        bodies.append(row["body"])
    return bodies
