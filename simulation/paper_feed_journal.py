"""Bounded typed feed evidence for offline reconstruction (ADR-45)."""

from __future__ import annotations

import json
import os
import stat
from dataclasses import asdict, fields, is_dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

from data.live.feed_contract import FeedFrame, TransportEvent, TransportEventKind
from data.live.finalized_bar import FinalizedMinuteBar
from data.live.observation import LiveObservation, _utc
from markets.lane import DataProvenance, MarketLane, SessionPhase
from risk_execution.broker.paper_journal import JournalHead
from shared.versioning.atomic_json import write_json_atomic
from simulation.paper_settlement import canonical_bytes, digest

POLICY = "paper-feed-evidence-v1"
FILENAME = "paper-feed.json"
MAX_BYTES = 16 * 1024 * 1024
MAX_RECORD_BYTES = 1024 * 1024
MAX_RECORDS = 512


class FeedStateError(RuntimeError):
    """Feed processing is poisoned; preserve evidence and require inspection."""


class FeedRecoveryError(FeedStateError):
    """Complete feed reconstruction could not be established."""


def encode(value):
    """Exact tags; nonfinite source prices remain recordable quality rejections."""
    if isinstance(value, Enum):
        return {"enum": type(value).__name__, "value": value.value}
    if value is None or type(value) in (str, int, bool):
        return value
    if isinstance(value, datetime):
        _utc("feed time", value)
        return {"datetime": value.isoformat()}
    if isinstance(value, timedelta):
        return {"microseconds": (value.days * 86400 + value.seconds) * 1000000 + value.microseconds}
    if type(value) is float:
        return {"float": value.hex()}
    if isinstance(value, bytes):
        return {"bytes": value.hex()}
    if is_dataclass(value) and not isinstance(value, type):
        return {
            "dataclass": type(value).__name__,
            "fields": {field.name: encode(getattr(value, field.name)) for field in fields(value)},
        }
    if isinstance(value, dict):
        return {
            "map": sorted(
                [[encode(k), encode(v)] for k, v in value.items()],
                key=lambda pair: canonical_bytes(pair[0]),
            )
        }
    if isinstance(value, (set, frozenset)):
        return {"set": sorted((encode(v) for v in value), key=canonical_bytes)}
    if isinstance(value, (tuple, list)):
        return {"tuple" if isinstance(value, tuple) else "list": [encode(v) for v in value]}
    # Broker results use the execution journal's exact Decimal tagging.
    from decimal import Decimal

    if isinstance(value, Decimal) and value.is_finite():
        return {"decimal": str(value)}
    raise FeedStateError("unsupported feed evidence value")


def decode_input(value):
    """Only feed input types can be instantiated; no pickle or dynamic imports."""
    if value is None or type(value) in (str, int, bool):
        return value
    if not isinstance(value, dict) or not value:
        raise FeedRecoveryError("invalid feed input")
    if set(value) == {"decimal"}:
        from decimal import Decimal

        result = Decimal(value["decimal"])
        if not result.is_finite():
            raise FeedRecoveryError("nonfinite feed decimal")
        return result
    if set(value) == {"datetime"}:
        result = datetime.fromisoformat(value["datetime"])
        _utc("feed time", result)
        return result
    if set(value) == {"bytes"}:
        return bytes.fromhex(value["bytes"])
    if set(value) == {"float"}:
        return float.fromhex(value["float"])
    if set(value) in ({"tuple"}, {"list"}):
        key = next(iter(value))
        result = [decode_input(v) for v in value[key]]
        return tuple(result) if key == "tuple" else result
    if set(value) == {"map"}:
        entries = [(decode_input(k), decode_input(v)) for k, v in value["map"]]
        result = dict(entries)
        if len(result) != len(entries):
            raise FeedRecoveryError("duplicate feed input field")
        return result
    if set(value) == {"enum", "value"}:
        cls = {
            "TransportEventKind": TransportEventKind,
            "MarketLane": MarketLane,
            "DataProvenance": DataProvenance,
            "SessionPhase": SessionPhase,
        }[value["enum"]]
        return cls(value["value"])
    if set(value) == {"dataclass", "fields"}:
        cls = {
            "FeedFrame": FeedFrame,
            "TransportEvent": TransportEvent,
            "LiveObservation": LiveObservation,
            "FinalizedMinuteBar": FinalizedMinuteBar,
        }[value["dataclass"]]
        if set(value["fields"]) != {f.name for f in fields(cls)}:
            raise FeedRecoveryError("feed input schema mismatch")
        return cls(**{k: decode_input(v) for k, v in value["fields"].items()})
    raise FeedRecoveryError("unknown feed input tag")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FeedRecoveryError("duplicate feed JSON field")
        result[key] = value
    return result


def read_feed_journal(root, header):
    try:
        fd = os.open(Path(root) / FILENAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise FeedRecoveryError("feed evidence must be a regular file")
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise FeedRecoveryError("feed byte capacity exceeded")
        document = json.loads(raw, object_pairs_hook=_pairs)
        if (
            not isinstance(document, dict)
            or set(document) != {"header", "records"}
            or digest(document["header"]) != digest(header)
            or len(canonical_bytes(document["header"])) > MAX_RECORD_BYTES
            or not isinstance(document["records"], list)
            or len(document["records"]) > MAX_RECORDS
        ):
            raise FeedRecoveryError("feed schema/identity/configuration mismatch")
        previous = digest(header)
        for seq, record in enumerate(document["records"], 1):
            if not isinstance(record, dict) or set(record) != {"body", "digest"}:
                raise FeedRecoveryError("invalid feed record")
            body = record["body"]
            if (
                set(body) != {"sequence", "previous", "kind", "payload"}
                or type(body["sequence"]) is not int
                or body["sequence"] != seq
                or body["previous"] != previous
                or record["digest"] != digest(body)
                or body["kind"] != ("INTENT" if seq % 2 else "EFFECT")
                or len(canonical_bytes(record)) > MAX_RECORD_BYTES
            ):
                raise FeedRecoveryError("feed chain/schema/capacity mismatch")
            previous = record["digest"]
        return document, JournalHead(len(document["records"]), previous)
    except FeedRecoveryError:
        raise
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        raise FeedRecoveryError("feed evidence is missing, corrupt or unavailable") from exc


def sync_write(path, document):
    write_json_atomic(path, document)
    sync_directory(path.parent)


def sync_directory(root):
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class FeedJournal:
    def __init__(self, root, identity, configuration, guard):
        self.path, self.guard = Path(root) / FILENAME, guard
        self.document = {
            "header": {
                "policy": POLICY,
                "identity": asdict(identity),
                "configuration": configuration,
            },
            "records": [],
        }
        self.head = JournalHead(0, digest(self.document["header"]))
        self.failed = False
        self.guard()
        if self.path.exists() or self.path.is_symlink():
            raise FeedStateError("existing feed evidence requires offline recovery")
        try:
            if len(canonical_bytes(self.document)) > MAX_RECORD_BYTES:
                raise FeedStateError("feed configuration capacity exceeded")
            sync_write(self.path, self.document)
        except Exception as exc:
            self.failed = True
            raise FeedStateError("initial feed evidence was not durable") from exc

    def check(self):
        if self.failed:
            raise FeedStateError("feed coordinator is poisoned; recovery required")
        try:
            self.guard()
            document, head = read_feed_journal(self.path.parent, self.document["header"])
            if document != self.document or head != self.head:
                raise FeedStateError("feed evidence changed or rolled back")
        except BaseException:
            self.failed = True
            raise

    def append(self, kind, payload):
        self.check()
        try:
            if kind == "INTENT" and (
                self.head.sequence + 2 > MAX_RECORDS
                or len(json.dumps(self.document, indent=1).encode()) + 2 * MAX_RECORD_BYTES
                > MAX_BYTES
            ):
                raise FeedStateError("feed evidence capacity exhausted; no pruning")
            body = {
                "sequence": self.head.sequence + 1,
                "previous": self.head.digest,
                "kind": kind,
                "payload": payload,
            }
            record = {"body": body, "digest": digest(body)}
            document = {**self.document, "records": [*self.document["records"], record]}
            if (
                kind != ("INTENT" if body["sequence"] % 2 else "EFFECT")
                or len(canonical_bytes(record)) > MAX_RECORD_BYTES
                or len(json.dumps(document, indent=1).encode()) > MAX_BYTES
            ):
                raise FeedStateError("feed record capacity/schema mismatch")
            sync_write(self.path, document)
        except BaseException as exc:
            self.failed = True
            if not isinstance(exc, Exception):
                raise
            raise FeedStateError("feed step was not durably acknowledged") from exc
        self.document, self.head = document, JournalHead(body["sequence"], record["digest"])
        return self.head
