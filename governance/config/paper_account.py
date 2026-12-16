"""Operator-pinned paper account/root mapping and external receipts (ADR-51).

The operator supplies the signed mapping and retains receipt minima separately.
Runtime has only the public verification key; no reset, rotation or reopening API.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import stat
import threading
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, BinaryIO, TypedDict, cast

from governance.config.paper_authority import OperatorControlStore, canonical_bytes, digest
from governance.config.paper_session import PaperSessionIdentity, SessionOwnershipError
from shared.versioning.atomic_json import write_json_atomic

POLICY = "paper-account-ledger-v1"
MAX_BYTES = 2 * 1024 * 1024
MAX_RECORDS = 1024
MAX_RECORD_BYTES = 16384
ACTIONS = {
    "process",
    "assess",
    "decide",
    "decision_cycle",
    "execute_quote",
    "heartbeat",
    "cancel_all",
    "intraday_cancel_entries",
    "daily_loss_cancel_entries",
    "intraday_close",
}


class _AccountRecordBody(TypedDict):
    sequence: int
    previous: str
    kind: str
    payload: object


class _AccountRecord(TypedDict):
    body: _AccountRecordBody
    digest: str


class AccountBindingError(SessionOwnershipError):
    """Account ownership or retained evidence is unproven; new risk is refused."""


@dataclass(frozen=True)
class AccountHead:
    sequence: int
    digest: str

    def __post_init__(self):
        if (
            type(self.sequence) is not int
            or self.sequence < 0
            or not isinstance(self.digest, str)
            or len(self.digest) != 64
            or any(c not in "0123456789abcdef" for c in self.digest)
        ):
            raise AccountBindingError("invalid account receipt")


@dataclass(frozen=True)
class AccountLedgerPolicy:
    registry_root: Path
    ledger_root: Path
    account_id: str
    operator_id: str
    public_key: bytes
    currency: str = "INR"

    def __post_init__(self):
        registry, ledger = Path(self.registry_root).resolve(), Path(self.ledger_root).resolve()
        if registry.is_relative_to(ledger) or ledger.is_relative_to(registry):
            raise AccountBindingError("account evidence must be outside the ledger tree")
        for value in (self.account_id, self.operator_id):
            if not isinstance(value, str) or not value.strip() or len(value) > 500:
                raise AccountBindingError("explicit account/operator identity required")
        if (
            self.currency != "INR"
            or not isinstance(self.public_key, bytes)
            or not 0 < len(self.public_key) <= 16384
        ):
            raise AccountBindingError("INR and a pinned operator public key required")
        object.__setattr__(self, "registry_root", registry)
        object.__setattr__(self, "ledger_root", ledger)

    def configuration_payload(self):
        return {
            "policy": POLICY,
            "registry_root": str(self.registry_root),
            "ledger_root": str(self.ledger_root),
            "account_id": self.account_id,
            "currency": self.currency,
            "operator_id": self.operator_id,
            "operator_key_sha256": hashlib.sha256(self.public_key).hexdigest(),
        }


def _pairs(values):
    result = {}
    for key, value in values:
        if key in result:
            raise AccountBindingError("duplicate account evidence field")
        result[key] = value
    return result


def _size(value):
    # Match the atomic writer's actual encoding, including indentation.
    return len(json.dumps(value, sort_keys=True, indent=1, allow_nan=False).encode())


def _inode(path):
    value = path.stat(follow_symlinks=False)
    if not stat.S_ISDIR(value.st_mode):
        raise AccountBindingError("account/ledger root must be a real directory")
    return [value.st_dev, value.st_ino]


def _heads(value):
    if not isinstance(value, dict) or set(value) != {"broker", "settlement", "feed", "risk"}:
        raise AccountBindingError("four exact journal receipts required")
    for name, head in value.items():
        if not isinstance(head, dict) or set(head) != {"sequence", "digest"}:
            raise AccountBindingError("invalid journal receipt schema")
        parsed = AccountHead(**head)
        if name != "settlement" and parsed.sequence % 2:
            raise AccountBindingError("unresolved local journal intent")
    return value


class AccountLedgerStore:
    def __init__(self, policy, identity):
        if type(policy) is not AccountLedgerPolicy or type(identity) is not PaperSessionIdentity:
            raise AccountBindingError("concrete account policy and identity required")
        if policy.account_id != identity.account_id or policy.currency != identity.currency:
            raise AccountBindingError("account binding identity mismatch")
        self.policy, self.identity = policy, identity
        # One slot per account/currency, independent of session, root, key or operator.
        slot = digest({"account_id": policy.account_id, "currency": policy.currency})
        self.path = policy.registry_root / f"account-{slot}.json"
        self.lock_path = self.path.with_suffix(".lock")
        self._verifier = OperatorControlStore(
            policy.registry_root, policy.public_key, policy.operator_id
        )
        self._verified = None

    def binding_payload(self):
        return {
            "schema": POLICY,
            "configuration": self.policy.configuration_payload(),
            "identity": asdict(self.identity),
            "ledger_inode": _inode(self.policy.ledger_root),
        }

    def _binding(self, envelope):
        if digest(envelope["body"]) != digest(self.binding_payload()):
            raise AccountBindingError("signed account/root/session mapping mismatch")
        identifier = digest(envelope)
        if self._verified != identifier:
            self._verifier._verify(envelope)
            self._verified = identifier
        return identifier

    def _read(self, minimum):
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
            with os.fdopen(fd, "rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise AccountBindingError("account evidence must be a regular file")
                raw = stream.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise AccountBindingError("account evidence byte capacity exceeded")
            document = json.loads(raw, object_pairs_hook=_pairs)
            if not isinstance(document, dict) or set(document) != {"binding", "records"}:
                raise AccountBindingError("invalid account evidence envelope")
            previous = self._binding(document["binding"])
            anchors = {0: previous}
            heads: dict[str, Any] | None
            records, phase, heads, pending = document["records"], "UNUSED", None, None
            if not isinstance(records, list) or len(records) > MAX_RECORDS:
                raise AccountBindingError("account record capacity exceeded")
            for sequence, record in enumerate(records, 1):
                body = record["body"]
                if (
                    set(record) != {"body", "digest"}
                    or set(body) != {"sequence", "previous", "kind", "payload"}
                    or type(body["sequence"]) is not int
                    or body["sequence"] != sequence
                    or body["previous"] != previous
                    or record["digest"] != digest(body)
                    or _size(record) > MAX_RECORD_BYTES
                ):
                    raise AccountBindingError("account chain/schema mismatch")
                kind, payload = body["kind"], body["payload"]
                if kind == "START" and phase == "UNUSED" and payload == {}:
                    phase = "STARTED"
                elif kind == "BOOTSTRAP" and phase == "STARTED" and set(payload) == {"heads"}:
                    heads = _heads(payload["heads"])
                    if heads["risk"]["sequence"] != 0:
                        raise AccountBindingError("bootstrap cannot adopt prior risk history")
                    phase = "READY"
                elif kind == "INTENT" and phase == "READY" and set(payload) == {"action", "heads"}:
                    # READY follows a validated BOOTSTRAP with retained heads.
                    ready_heads = cast(dict[str, Any], heads)
                    if payload["action"] not in ACTIONS or digest(
                        _heads(payload["heads"])
                    ) != digest(ready_heads):
                        raise AccountBindingError("account action prefix mismatch")
                    pending, phase = record["digest"], "PENDING"
                elif (
                    kind == "EFFECT"
                    and phase == "PENDING"
                    and set(payload) == {"intent_digest", "heads"}
                ):
                    ready_heads = cast(dict[str, Any], heads)
                    after = _heads(payload["heads"])
                    if (
                        payload["intent_digest"] != pending
                        or any(
                            after[k]["sequence"] < ready_heads[k]["sequence"]
                            or (
                                after[k]["sequence"] == ready_heads[k]["sequence"]
                                and after[k] != ready_heads[k]
                            )
                            for k in ready_heads
                        )
                        or after["risk"]["sequence"] != ready_heads["risk"]["sequence"] + 2
                    ):
                        raise AccountBindingError("account effect continuity mismatch")
                    heads, pending, phase = after, None, "READY"
                elif kind == "CLOSE" and phase == "READY" and set(payload) == {"heads"}:
                    if digest(_heads(payload["heads"])) != digest(heads):
                        raise AccountBindingError("account close suffix mismatch")
                    phase = "CLOSED"
                else:
                    raise AccountBindingError("incomplete or invalid account transition")
                previous = record["digest"]
                anchors[sequence] = previous
            if (
                not isinstance(minimum, AccountHead)
                or anchors.get(minimum.sequence) != minimum.digest
            ):
                raise AccountBindingError("account rollback/fork relative to retained receipt")
            return document, AccountHead(len(records), previous), phase, heads
        except AccountBindingError:
            raise
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            RecursionError,
            RuntimeError,
        ) as exc:
            raise AccountBindingError("account evidence missing, corrupt or unverified") from exc

    def _write(self, document):
        if _size(document) > MAX_BYTES:
            raise AccountBindingError("account evidence byte capacity exceeded")
        write_json_atomic(self.path, document)
        fd = os.open(self.policy.registry_root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def initialize(self, envelope):
        """Operator-only provisioning: validate an already signed immutable mapping."""
        envelope = json.loads(canonical_bytes(envelope), object_pairs_hook=_pairs)
        try:
            self._binding(envelope)
            self.policy.registry_root.mkdir(parents=True, exist_ok=True)
            with _AccountLock(self, create=True):
                if self.path.exists() or self.path.is_symlink():
                    raise AccountBindingError("account binding already exists; replacement refused")
                self._write({"binding": envelope, "records": []})
            return AccountHead(0, digest(envelope))
        except AccountBindingError:
            raise
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            raise AccountBindingError("account binding provisioning failed") from exc

    @contextmanager
    def acquire(self, minimum):
        if not isinstance(minimum, AccountHead):
            raise AccountBindingError("external account minimum receipt required")
        with _AccountLock(self) as lock:
            document, head, phase, _ = self._read(minimum)
            if phase != "UNUSED":
                raise AccountBindingError("account was already claimed; reopening remains blocked")
            lease = AccountLedgerLease(self, lock, document, head)
            lease._append("START", {})
            yield lease

    @contextmanager
    def inspect(self, minimum):
        with _AccountLock(self) as lock:
            document, head, phase, heads = self._read(minimum)
            if phase != "CLOSED":
                raise AccountBindingError("account session evidence is incomplete")
            yield document, head, heads
            lock.check()
            after, current, _, _ = self._read(head)
            if current != head or digest(after) != digest(document):
                raise AccountBindingError("account evidence changed during inspection")


class _AccountLock:
    def __init__(self, store, *, create=False):
        self.store, self.create, self.handle = store, create, None
        self.pid, self.thread = os.getpid(), threading.current_thread()

    def __enter__(self):
        try:
            fd = os.open(
                self.store.lock_path,
                os.O_RDWR
                | os.O_NOFOLLOW
                | os.O_CLOEXEC
                | os.O_NONBLOCK
                | (os.O_CREAT if self.create else 0),
                0o600,
            )
            self.handle = os.fdopen(fd, "rb")
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise AccountBindingError("account lock must be a regular file")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.root = _inode(self.store.policy.registry_root)
            self.inode = self._identity(os.fstat(fd))
            self.check()
            return self
        except (OSError, AccountBindingError) as exc:
            if self.handle is not None:
                self.handle.close()
            raise AccountBindingError(
                "account is already owned or lock storage unavailable"
            ) from exc

    @staticmethod
    def _identity(value):
        return value.st_dev, value.st_ino

    def check(self):
        if os.getpid() != self.pid or threading.current_thread() is not self.thread:
            raise AccountBindingError("account lease belongs to its original process/thread")
        if (
            self.handle is None
            or self.handle.closed
            or self._identity(os.fstat(self.handle.fileno())) != self.inode
            or self._identity(self.store.lock_path.stat(follow_symlinks=False)) != self.inode
            or _inode(self.store.policy.registry_root) != self.root
        ):
            raise AccountBindingError("account ownership storage changed")

    def __exit__(self, *args):
        # Closing a forked descriptor must not explicitly unlock the parent's flock.
        # Context-manager exit follows successful __enter__ and lock acquisition.
        cast(BinaryIO, self.handle).close()


class AccountLedgerLease:
    def __init__(self, store, lock, document, head):
        self.store, self.lock, self.document, self.head = store, lock, document, head
        self.failed = False

    def check(self):
        try:
            if self.failed:
                raise AccountBindingError("account evidence is poisoned")
            self.lock.check()
            document, head, _, _ = self.store._read(self.head)
            if head != self.head or digest(document) != digest(self.document):
                raise AccountBindingError("account evidence changed or rolled back")
        except BaseException:
            self.failed = True
            raise

    def _append(self, kind, payload):
        try:
            self.check()
            body: _AccountRecordBody = {
                "sequence": self.head.sequence + 1,
                "previous": self.head.digest,
                "kind": kind,
                "payload": payload,
            }
            record: _AccountRecord = {"body": body, "digest": digest(body)}
            document = {**self.document, "records": [*self.document["records"], record]}
            if len(document["records"]) > MAX_RECORDS or _size(record) > MAX_RECORD_BYTES:
                raise AccountBindingError("account receipt capacity exhausted")
            self.lock.check()
            self.store._write(document)
            self.document = document
            self.head = AccountHead(body["sequence"], record["digest"])
            self.check()
        except BaseException:
            self.failed = True
            raise

    def bootstrap(self, heads):
        self._append("BOOTSTRAP", {"heads": heads})

    def begin(self, action, heads):
        self.check()
        # Reserve intent, effect and final close, including their maximum encoded sizes.
        if (
            self.head.sequence + 3 > MAX_RECORDS
            or _size(self.document) + 3 * MAX_RECORD_BYTES > MAX_BYTES
        ):
            self.failed = True
            raise AccountBindingError("account receipt capacity exhausted; no pruning")
        self._append("INTENT", {"action": action, "heads": heads})

    def commit(self, heads):
        self._append("EFFECT", {"intent_digest": self.head.digest, "heads": heads})

    def finish(self, heads):
        self._append("CLOSE", {"heads": heads})
