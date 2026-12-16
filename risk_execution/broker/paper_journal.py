"""Bounded write-ahead paper-action evidence (ADR-42), with no reset/recovery grant.

The held session lease supplies writer exclusion. Each action has an fsynced INTENT
before execution and an fsynced EFFECT before acknowledgement. A dangling intent is
uncertain, even for an entirely local simulator. Hashes require an external head
receipt to detect a known tail rollback; they are not filesystem authentication.
"""

from __future__ import annotations

import json
import math
import os
import stat
from dataclasses import asdict, dataclass, fields, is_dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import TypedDict

from domain.models.enums import Action
from domain.models.order_request import OrderRequest, OrderType
from governance.config.paper_authority import AuthorityError, canonical_bytes, digest, utc
from governance.config.paper_session import PaperSessionIdentity, PaperSessionLease
from risk_execution.broker.adapters.paper_internal import BookLevel, MarketTick
from risk_execution.broker.interface import BrokerError
from shared.versioning.atomic_json import write_json_atomic

JOURNAL_POLICY = "paper-intent-effect-journal-v1"
SCHEMA = "paper-execution-journal-v1"
FILENAME = "paper-execution.json"
MAX_BYTES = 16 * 1024 * 1024
MAX_RECORD_BYTES = 1024 * 1024
MAX_RECORDS = 2048


class ExecutionDurabilityError(BrokerError):
    """Execution must halt; this is NOT a promise that no broker effect exists."""

    def __init__(self, message, *, outcome_may_exist=True):
        super().__init__(message)
        self.outcome_may_exist = outcome_may_exist


class _ExecutionRecordBody(TypedDict):
    sequence: int
    previous: str
    kind: str
    payload: object


class _ExecutionRecord(TypedDict):
    body: _ExecutionRecordBody
    digest: str


class PaperRecoveryError(RuntimeError):
    """No recovery verdict is available; retain evidence and keep execution blocked."""


@dataclass(frozen=True)
class JournalHead:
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
            raise PaperRecoveryError("invalid execution journal head receipt")


def pack(value):
    """Exact tagged values; never pickle, import runtime types, or coerce money to float."""
    if isinstance(value, Enum):
        return {"enum": type(value).__name__, "value": value.value}
    if value is None or type(value) in (str, bool, int):
        return value
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("nonfinite journal decimal")
        return {"decimal": str(value)}
    if isinstance(value, datetime):
        return {"datetime": utc(value).isoformat()}
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("nonfinite journal number")
        return {"float": value.hex()}
    if is_dataclass(value) and not isinstance(value, type):
        return {
            "dataclass": type(value).__name__,
            "fields": {field.name: pack(getattr(value, field.name)) for field in fields(value)},
        }
    if isinstance(value, dict):
        entries = [[pack(k), pack(v)] for k, v in value.items()]
        return {"map": sorted(entries, key=lambda entry: canonical_bytes(entry[0]))}
    if isinstance(value, (set, frozenset)):
        return {"set": sorted((pack(item) for item in value), key=canonical_bytes)}
    if isinstance(value, (list, tuple)):
        return {"tuple" if isinstance(value, tuple) else "list": [pack(item) for item in value]}
    raise ValueError("unsupported execution journal value type")


def unpack_input(value):
    """Only whitelisted input types can be constructed during offline replay."""
    if value is None or type(value) in (str, bool, int):
        return value
    if not isinstance(value, dict):
        raise PaperRecoveryError("invalid tagged execution input")
    if set(value) == {"decimal"}:
        result = Decimal(value["decimal"])
        if not result.is_finite():
            raise PaperRecoveryError("nonfinite execution input")
        return result
    if set(value) == {"datetime"}:
        return utc(datetime.fromisoformat(value["datetime"]))
    if set(value) == {"float"}:
        number = float.fromhex(value["float"])
        if not math.isfinite(number):
            raise PaperRecoveryError("nonfinite execution input")
        return number
    if set(value) == {"enum", "value"}:
        return {"Action": Action, "OrderType": OrderType}[value["enum"]](value["value"])
    if set(value) == {"tuple"}:
        return tuple(unpack_input(item) for item in value["tuple"])
    if set(value) == {"map"}:
        entries = [(unpack_input(k), unpack_input(v)) for k, v in value["map"]]
        mapping = dict(entries)
        if len(mapping) != len(entries):
            raise PaperRecoveryError("duplicate execution input key")
        return mapping
    if set(value) == {"dataclass", "fields"}:
        cls = {"OrderRequest": OrderRequest, "BookLevel": BookLevel, "MarketTick": MarketTick}[
            value["dataclass"]
        ]
        if set(value["fields"]) != {field.name for field in fields(cls)}:
            raise PaperRecoveryError("execution input schema mismatch")
        return cls(**{key: unpack_input(item) for key, item in value["fields"].items()})
    raise PaperRecoveryError("unknown execution input schema")


def broker_state_hash(paper):
    """Versioned replay contract, including replay guards and cumulative order costs."""
    return digest(
        pack(
            {
                name: getattr(paper, name)
                for name in (
                    "_orders",
                    "_by_key",
                    "_cash",
                    "_qty",
                    "_cost_basis",
                    "_now",
                    "_seq",
                    "duplicate_submissions",
                    "conflicting_submissions",
                    "paper_fills",
                    "rejected_ticks",
                    "_seen_ticks",
                    "_tick_aliases",
                    "_latest_book_time",
                    "duplicate_ticks",
                )
            }
        )
    )


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PaperRecoveryError("duplicate execution journal field")
        result[key] = value
    return result


def _sync_write(path, document):
    write_json_atomic(path, document)
    _sync_directory(path.parent)


def _sync_directory(root):
    descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _header(identity):
    return {"schema": SCHEMA, "identity": asdict(identity)}


def read_execution_journal(root, identity):
    """Bounded strict reader; caller supplies a held session/recovery guard."""
    path = Path(root) / FILENAME
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise PaperRecoveryError("execution journal must be a regular file")
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise PaperRecoveryError("execution journal byte capacity exceeded")
        document = json.loads(raw, object_pairs_hook=_pairs)
        if (
            not isinstance(document, dict)
            or set(document) != {"schema", "identity", "records"}
            or {k: document[k] for k in ("schema", "identity")} != _header(identity)
            or not isinstance(document["records"], list)
            or len(document["records"]) > MAX_RECORDS
        ):
            raise PaperRecoveryError("execution journal identity/schema/capacity mismatch")
        head = JournalHead(0, digest(_header(identity)))
        for index, record in enumerate(document["records"], 1):
            if not isinstance(record, dict) or set(record) != {"body", "digest"}:
                raise PaperRecoveryError("invalid execution record envelope")
            body = record["body"]
            if (
                not isinstance(body, dict)
                or set(body) != {"sequence", "previous", "kind", "payload"}
                or type(body["sequence"]) is not int
                or body["sequence"] != index
                or body["previous"] != head.digest
                or body["kind"] != ("INTENT" if index % 2 else "EFFECT")
                or not isinstance(body["payload"], dict)
                or len(canonical_bytes(record)) > MAX_RECORD_BYTES
                or record["digest"] != digest(body)
            ):
                raise PaperRecoveryError("execution journal chain/schema mismatch")
            head = JournalHead(index, record["digest"])
        return document, head
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        raise PaperRecoveryError("execution journal is missing, corrupt or unavailable") from exc


class PaperExecutionJournal:
    """A new durable broker may attach only to an explicitly initialized empty journal."""

    @classmethod
    def initialize(cls, root, identity: PaperSessionIdentity):
        path = Path(root).resolve() / FILENAME
        with PaperSessionLease.recovery_guard(root, identity) as marker:
            if marker["phase"] != "FRESH" or path.exists() or path.is_symlink():
                raise PaperRecoveryError(
                    "cannot initialize over used or existing execution evidence"
                )
            try:
                _sync_write(path, {**_header(identity), "records": []})
            except OSError as exc:
                raise PaperRecoveryError(
                    "execution journal initialization was not durable"
                ) from exc

    def __init__(self, root, identity, guard):
        self.root, self.identity, self._guard = Path(root).resolve(), identity, guard
        self.path = self.root / FILENAME
        self._failed = False
        guard()
        try:
            self._document, self.head = read_execution_journal(self.root, identity)
            if self.head.sequence:
                raise PaperRecoveryError("used execution evidence requires offline reconstruction")
        except PaperRecoveryError as exc:
            raise ExecutionDurabilityError(str(exc), outcome_may_exist=False) from exc

    def poison(self):
        self._failed = True

    def require_current(self):
        if self._failed:
            raise ExecutionDurabilityError("execution journal is poisoned; recovery required")
        try:
            self._guard()
            document, head = read_execution_journal(self.root, self.identity)
            if head != self.head or document != self._document:
                raise PaperRecoveryError("execution evidence changed or rolled back")
        except (PaperRecoveryError, AuthorityError) as exc:
            self.poison()
            raise ExecutionDurabilityError(str(exc)) from exc

    def _append(self, kind, payload, *, may_exist):
        self.require_current()
        try:
            body: _ExecutionRecordBody = {
                "sequence": self.head.sequence + 1,
                "previous": self.head.digest,
                "kind": kind,
                "payload": payload,
            }
            record: _ExecutionRecord = {"body": body, "digest": digest(body)}
            document = {**self._document, "records": [*self._document["records"], record]}
            size = len(canonical_bytes(document))
            if len(json.dumps(record, sort_keys=True, indent=1).encode()) > MAX_RECORD_BYTES:
                raise ValueError("execution record byte capacity exceeded")
            reserve = MAX_RECORD_BYTES + 1024 if kind == "INTENT" else 0
            slots = 1 if kind == "INTENT" else 0
            if len(document["records"]) + slots > MAX_RECORDS or size + reserve > MAX_BYTES:
                raise ValueError("execution journal capacity exhausted; no automatic pruning")
            # The shared writer uses pretty JSON. Bound the actual serialized bytes too.
            encoded = json.dumps(document, sort_keys=True, indent=1, allow_nan=False).encode()
            if len(encoded) + reserve > MAX_BYTES:
                raise ValueError("execution journal byte capacity exhausted")
            _sync_write(self.path, document)
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            self.poison()
            raise ExecutionDurabilityError(
                "execution evidence was not durable; session halted", outcome_may_exist=may_exist
            ) from exc
        self._document, self.head = document, JournalHead(body["sequence"], record["digest"])

    def begin(self, payload):
        if self.head.sequence % 2:
            self.poison()
            raise ExecutionDurabilityError("unresolved execution intent")
        self._append("INTENT", payload, may_exist=False)

    def complete(self, payload):
        if not self.head.sequence % 2:
            self.poison()
            raise ExecutionDurabilityError("no execution intent to complete")
        self._append("EFFECT", {"intent_digest": self.head.digest, **payload}, may_exist=True)
