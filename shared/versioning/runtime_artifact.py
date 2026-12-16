"""Bounded configuration/source fingerprints, not software or OS attestation."""

from __future__ import annotations

import inspect
import json
import os
import stat

from shared.versioning.content_hash import hash_bytes

MAX_SOURCE_BYTES = 2 * 1024 * 1024
MAX_CONFIGURATION_BYTES = 128 * 1024


class ArtifactError(ValueError):
    """A configured component has no trustworthy bounded local artifact description."""


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def source_fingerprint(component):
    target = (
        component
        if inspect.isclass(component) or inspect.isfunction(component)
        else type(component)
    )
    module = inspect.getmodule(target)
    path = getattr(module, "__file__", None)
    if module is None or not isinstance(path, str) or not path.endswith(".py"):
        raise ArtifactError("a local Python source artifact is required")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ArtifactError("source artifact must be a regular file")
            data = stream.read(MAX_SOURCE_BYTES + 1)
            after = os.fstat(stream.fileno())
        current = os.stat(path, follow_symlinks=False)

        def identity(s):
            return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns

        if (
            len(data) > MAX_SOURCE_BYTES
            or identity(before) != identity(after)
            or identity(after) != identity(current)
        ):
            raise ArtifactError("source artifact changed or exceeded capacity")
        return {"module": module.__name__, "source_sha256": hash_bytes(data)}
    except (OSError, TypeError) as exc:
        raise ArtifactError("source artifact is unavailable") from exc


def runtime_artifact(component, payload):
    target = type(component)
    result = {
        "schema": "runtime-configuration-artifact-v1",
        "type": f"{target.__module__}.{target.__qualname__}",
        "configuration": payload,
        "implementation": source_fingerprint(component),
    }
    if len(canonical(result)) > MAX_CONFIGURATION_BYTES:
        raise ArtifactError("configuration artifact capacity exceeded")
    return result
