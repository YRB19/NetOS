"""Exclusive paper-session ownership and a fail-closed recovery preflight (ADR-41).

This marker is not a broker checkpoint. Any possible broker-state mutation makes a
later fresh process require recovery, which is deliberately not implemented here.
"""

from __future__ import annotations

import fcntl
import json
import os
import secrets
import stat
import threading
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, BinaryIO, cast

from governance.config.paper_authority import AuthorityError, digest
from shared.versioning.atomic_json import write_json_atomic

SESSION_OWNERSHIP_POLICY = "exclusive-paper-session-v1"
SCHEMA = "paper-session-ownership-v1"
MAX_MARKER_BYTES = 16384


class SessionOwnershipError(AuthorityError):
    """No action may use this absent, stale or invalid ownership capability."""


class SessionRecoveryRequired(SessionOwnershipError):
    """A prior owner may have changed execution state; an empty ledger is unsafe."""


@dataclass(frozen=True)
class PaperSessionIdentity:
    account_id: str
    session_id: str
    configuration_hash: str
    currency: str = "INR"

    def __post_init__(self):
        for value in (self.account_id, self.session_id):
            if not isinstance(value, str) or not value.strip() or len(value) > 500:
                raise SessionOwnershipError("invalid paper account/session identity")
        value = self.configuration_hash
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(character not in "0123456789abcdef" for character in value)
        ):
            raise SessionOwnershipError("session configuration hash is required")
        if self.currency != "INR":
            raise SessionOwnershipError("only internal INR paper ownership is supported")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SessionOwnershipError("duplicate ownership marker field")
        result[key] = value
    return result


class PaperSessionLease:
    """One held POSIX lock and one durable marker for a canonical ledger root.

    Initialization is explicit. Lock acquisition is nonblocking and never resets a
    previous owner's evidence. One lease binds exactly one broker object.
    """

    def __init__(self, root: Path, identity: PaperSessionIdentity):
        if not isinstance(identity, PaperSessionIdentity):
            raise SessionOwnershipError("an explicit paper-session identity is required")
        self.root = Path(root).resolve()
        self.identity = identity
        self.lock_path = self.root / "session-owner.lock"
        self.path = self.root / "session-owner.json"
        self._handle: BinaryIO | None = None
        self._pid = os.getpid()
        self._thread = threading.current_thread()
        self._owner = {"pid": self._pid, "nonce": secrets.token_hex(32)}
        self._lock_identity: tuple[int, int] | None = None
        self._root_identity: tuple[int, int] | None = None
        self._body: dict[str, Any] | None = None
        self._binding: object | None = None
        self._dirty = False
        self._poisoned = False

    def _open_lock(self, *, create=False):
        try:
            flags = os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC
            if create:
                flags |= os.O_CREAT
            descriptor = os.open(self.lock_path, flags, 0o600)
            self._handle = os.fdopen(descriptor, "rb")
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            lock_stat = os.fstat(descriptor)
            root_stat = self.root.stat()
            if not stat.S_ISREG(lock_stat.st_mode):
                raise SessionOwnershipError("ownership lock must be a regular file")
            self._lock_identity = (lock_stat.st_dev, lock_stat.st_ino)
            self._root_identity = (root_stat.st_dev, root_stat.st_ino)
        except (OSError, SessionOwnershipError) as exc:
            if self._handle is not None:
                self._handle.close()
                self._handle = None
            raise SessionOwnershipError(
                "paper session is already owned or storage is unavailable"
            ) from exc

    def _read(self):
        try:
            descriptor = os.open(
                self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
            )
            with os.fdopen(descriptor, "rb") as handle:
                if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                    raise SessionOwnershipError("ownership marker must be a regular file")
                raw = handle.read(MAX_MARKER_BYTES + 1)
            if len(raw) > MAX_MARKER_BYTES:
                raise SessionOwnershipError("ownership marker exceeds byte capacity")
            document = json.loads(raw, object_pairs_hook=_pairs)
            if not isinstance(document, dict) or set(document) != {"body", "checksum"}:
                raise SessionOwnershipError("invalid ownership marker envelope")
            body = document["body"]
            if (
                not isinstance(body, dict)
                or set(body) != {"schema", "identity", "phase", "revision", "owner"}
                or document["checksum"] != digest(body)
                or body["schema"] != SCHEMA
                or body["identity"] != asdict(self.identity)
                or type(body["revision"]) is not int
                or body["revision"] < 0
                or body["phase"] not in {"FRESH", "OPEN", "DIRTY", "RECOVERY_REQUIRED"}
            ):
                raise SessionOwnershipError("ownership marker identity/integrity mismatch")
            owner = body["owner"]
            if body["phase"] == "FRESH":
                if owner is not None:
                    raise SessionOwnershipError("a fresh marker cannot retain an owner")
            elif (
                not isinstance(owner, dict)
                or set(owner) != {"pid", "nonce"}
                or type(owner["pid"]) is not int
                or owner["pid"] <= 0
                or not isinstance(owner["nonce"], str)
                or len(owner["nonce"]) != 64
                or any(character not in "0123456789abcdef" for character in owner["nonce"])
            ):
                raise SessionOwnershipError("invalid ownership nonce/process identity")
            return body
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            raise SessionOwnershipError(
                "ownership marker is missing, corrupt or unavailable"
            ) from exc

    def _write(self, body):
        try:
            write_json_atomic(self.path, {"body": body, "checksum": digest(body)})
            # Ownership acknowledgement requires directory durability, not the
            # shared helper's best-effort directory sync.
            descriptor = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        except OSError as exc:
            self._poisoned = True
            raise SessionOwnershipError("ownership state is not durable; action refused") from exc
        self._body = body

    @classmethod
    def initialize(cls, root: Path, identity: PaperSessionIdentity):
        """Explicitly create an unused ledger marker. Never erase prior evidence."""
        Path(root).mkdir(parents=True, exist_ok=True)
        lease = cls(root, identity)
        lease._open_lock(create=True)
        assert lease._handle is not None
        try:
            if lease.path.exists() or lease.path.is_symlink():
                raise SessionOwnershipError(
                    "existing ownership evidence cannot be initialized again"
                )
            lease._write(
                {
                    "schema": SCHEMA,
                    "identity": asdict(identity),
                    "phase": "FRESH",
                    "revision": 0,
                    "owner": None,
                }
            )
        finally:
            lease._handle.close()
            lease._handle = None

    @classmethod
    def acquire(cls, root: Path, identity: PaperSessionIdentity):
        lease = cls(root, identity)
        lease._open_lock()
        assert lease._handle is not None
        try:
            body = lease._read()
            if body["phase"] != "FRESH":
                raise SessionRecoveryRequired(
                    "prior paper state requires recovery and reconciliation"
                )
            lease._write(
                {
                    **body,
                    "phase": "OPEN",
                    "revision": body["revision"] + 1,
                    "owner": dict(lease._owner),
                }
            )
            return lease
        except BaseException:
            lease._handle.close()
            lease._handle = None
            raise

    @classmethod
    @contextmanager
    def recovery_guard(cls, root: Path, identity: PaperSessionIdentity):
        """Exclude live owners during inspection; never grant execution or reset state."""
        lease = cls(root, identity)
        lease._open_lock()
        assert lease._handle is not None
        try:
            before = lease._read()
            yield dict(before)
            lock_stat = lease.lock_path.stat(follow_symlinks=False)
            root_stat = lease.root.stat()
            if (
                (lock_stat.st_dev, lock_stat.st_ino) != lease._lock_identity
                or (root_stat.st_dev, root_stat.st_ino) != lease._root_identity
                or lease._read() != before
            ):
                raise SessionOwnershipError("recovery ownership evidence changed during inspection")
        finally:
            lease._handle.close()
            lease._handle = None

    def _require_live(self):
        if os.getpid() != self._pid:
            raise SessionOwnershipError("an inherited lease cannot authorize a forked process")
        if threading.current_thread() is not self._thread:
            raise SessionOwnershipError("only the owning execution thread may use this lease")
        try:
            if self._handle is None or self._handle.closed or self._poisoned:
                raise SessionOwnershipError("paper-session ownership is absent, closed or poisoned")
            lock_stat = os.fstat(self._handle.fileno())
            path_stat = self.lock_path.stat(follow_symlinks=False)
            root_stat = self.root.stat()
            if (
                (lock_stat.st_dev, lock_stat.st_ino) != self._lock_identity
                or (path_stat.st_dev, path_stat.st_ino) != self._lock_identity
                or (root_stat.st_dev, root_stat.st_ino) != self._root_identity
            ):
                raise SessionOwnershipError("paper-session lock or root was replaced")
            body = self._read()
            if (
                body != self._body
                or body["phase"] not in {"OPEN", "DIRTY"}
                or body["owner"] != self._owner
            ):
                raise SessionOwnershipError("paper-session owner evidence changed or rolled back")
        except (OSError, ValueError, SessionOwnershipError) as exc:
            self._poisoned = True
            raise SessionOwnershipError(
                "current paper-session ownership could not be verified"
            ) from exc

    def bind(self, identity: PaperSessionIdentity):
        self._require_live()
        if identity != self.identity or self._binding is not None:
            raise SessionOwnershipError("one matching broker may bind each paper-session lease")
        self._binding = object()
        return self._binding

    def require_owner(self, binding):
        self._require_live()
        if binding is None or binding is not self._binding:
            raise SessionOwnershipError("broker does not own this paper-session lease")

    def admit(self, binding):
        """Durably record possible state mutation BEFORE the broker may act."""
        self.require_owner(binding)
        if not self._dirty:
            # require_owner already verifies the stored body against the live marker.
            body = cast(dict[str, Any], self._body)
            self._write({**body, "phase": "DIRTY", "revision": body["revision"] + 1})
            self._dirty = True

    def close(self):
        if self._handle is None:
            return
        if os.getpid() != self._pid:
            # Closing the child's duplicate must not unlock the parent's lease.
            self._handle.close()
            self._handle = None
            return
        if threading.current_thread() is not self._thread:
            raise SessionOwnershipError("only the owning execution thread may close this lease")
        try:
            self._require_live()
            # _require_live above rejects absent or mismatching stored marker state.
            current = cast(dict[str, Any], self._body)
            body = {**current, "revision": current["revision"] + 1}
            if self._dirty:
                body["phase"] = "RECOVERY_REQUIRED"
            else:
                body.update(phase="FRESH", owner=None)
            self._write(body)
        finally:
            try:
                fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
            finally:
                self._handle.close()
                self._handle = None

    def __enter__(self):
        self._require_live()
        return self

    def __exit__(self, *exc):
        self.close()
