"""Atomic single-file JSON replacement; no multi-writer or external-attestation claim."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def write_json_atomic(path: Path, value: dict) -> None:
    """Readers see the old complete document or the new one, never a partial write.

    Flush file contents before replacement and fsync the directory where supported,
    matching the existing checkpoint stores. Callers must serialize concurrent writers.
    """
    payload = json.dumps(value, sort_keys=True, indent=1, allow_nan=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        try:
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        except OSError:
            pass  # not every platform/filesystem supports directory fsync
    finally:
        Path(temporary).unlink(missing_ok=True)
