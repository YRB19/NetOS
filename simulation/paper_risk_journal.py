"""Bounded action-pair evidence for observed risk memory (ADR-49)."""

import json
import os
import stat
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

from risk_execution.broker.paper_journal import JournalHead
from simulation.paper_feed_journal import sync_write
from simulation.paper_settlement import canonical_bytes, digest

POLICY = "paper-observed-risk-memory-v1"
FILENAME = "paper-risk-memory.json"
MAX_BYTES = 16 * 1024 * 1024
MAX_RECORD_BYTES = 1024 * 1024
MAX_RECORDS = 512
MAX_EVENTS = 256


class RiskMemoryError(RuntimeError):
    """Complete observed-risk evidence is unproven; no execution follows from recovery."""


def _pairs(values):
    result = {}
    for key, value in values:
        if key in result:
            raise RiskMemoryError("duplicate risk evidence field")
        result[key] = value
    return result


def read_risk_journal(root, header):
    try:
        fd = os.open(Path(root) / FILENAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise RiskMemoryError("risk evidence is not a regular file")
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise RiskMemoryError("risk evidence capacity exceeded")
        document = json.loads(raw, object_pairs_hook=_pairs)
        if (
            set(document) != {"header", "records"}
            or digest(document["header"]) != digest(header)
            or len(canonical_bytes(header)) > MAX_RECORD_BYTES
            or not isinstance(document["records"], list)
            or len(document["records"]) > MAX_RECORDS
        ):
            raise RiskMemoryError("risk header/configuration/schema mismatch")
        previous = digest(header)
        for seq, record in enumerate(document["records"], 1):
            body = record["body"]
            if (
                set(record) != {"body", "digest"}
                or set(body) != {"sequence", "previous", "kind", "payload"}
                or type(body["sequence"]) is not int
                or body["sequence"] != seq
                or body["previous"] != previous
                or record["digest"] != digest(body)
                or body["kind"] != ("INTENT" if seq % 2 else "EFFECT")
                or len(canonical_bytes(record)) > MAX_RECORD_BYTES
            ):
                raise RiskMemoryError("risk chain/schema/capacity mismatch")
            previous = record["digest"]
        return document, JournalHead(len(document["records"]), previous)
    except RiskMemoryError:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        raise RiskMemoryError("risk evidence is missing, corrupt or unavailable") from exc


class RiskJournal:
    def __init__(self, session, dispatch_policy):
        self.session = session
        broker = session._broker
        self.path = broker.ledger_root / FILENAME
        self.header = {
            "policy": POLICY,
            "identity": asdict(broker.ledger_identity),
            "configuration": session._bound.hashes,
            "broker_hash": session._bound.broker_hash,
            "dispatch_policy": deepcopy(dispatch_policy),
        }
        self.document = {"header": self.header, "records": []}
        self.head = JournalHead(0, digest(self.header))
        self.failed = False
        self.events = None
        broker.admit_composition_mutation()
        if self.path.exists() or self.path.is_symlink():
            raise RiskMemoryError("existing risk evidence cannot be adopted")
        try:
            if len(canonical_bytes(self.header)) > MAX_RECORD_BYTES:
                raise RiskMemoryError("risk header capacity exceeded")
            sync_write(self.path, self.document)
        except BaseException:
            self.failed = True
            raise

    def check(self):
        if self.failed:
            raise RiskMemoryError("risk evidence is poisoned; inspect accounting separately")
        try:
            self.session._broker.require_execution_owner()
            document, head = read_risk_journal(self.path.parent, self.header)
            if digest(document) != digest(self.document) or head != self.head:
                raise RiskMemoryError("risk evidence changed or rolled back")
        except BaseException:
            self.failed = True
            raise

    def anchors(self):
        return {
            "broker": asdict(self.session._broker.journal_head),
            "settlement": asdict(self.session._settlement.head),
            # During a broker intent, the feed may intentionally have a pending intent too.
            "feed": asdict(self.session._feed._journal.head),
        }

    def _append(self, kind, payload):
        self.check()
        body = {
            "sequence": self.head.sequence + 1,
            "previous": self.head.digest,
            "kind": kind,
            "payload": payload,
        }
        record = {"body": body, "digest": digest(body)}
        document = {**self.document, "records": [*self.document["records"], record]}
        try:
            if (
                len(canonical_bytes(record)) > MAX_RECORD_BYTES
                or len(json.dumps(document, indent=1).encode()) > MAX_BYTES
            ):
                raise RiskMemoryError("risk capacity exhausted; no pruning")
            sync_write(self.path, document)
        except BaseException:
            self.failed = True
            raise
        self.document, self.head = document, JournalHead(body["sequence"], record["digest"])
        return self.head

    def begin(self, action, now):
        self.check()
        if (
            self.events is not None
            or self.head.sequence + 2 > MAX_RECORDS
            or len(json.dumps(self.document, indent=1).encode()) + 2 * MAX_RECORD_BYTES > MAX_BYTES
        ):
            self.failed = True
            raise RiskMemoryError("risk action/capacity requires offline inspection")
        self.intent = self._append(
            "INTENT",
            {
                "action": action,
                "logical_time": now.isoformat(),
                "memory": self.session.risk_memory(),
                "heads": self.anchors(),
            },
        )
        self.events = []

    def event(self, kind, payload):
        if self.events is None:
            raise RiskMemoryError("risk mutation has no durable action intent")
        event = {"kind": kind, "payload": deepcopy(payload), "heads": self.anchors()}
        if (
            len(self.events) >= MAX_EVENTS
            or len(canonical_bytes([*self.events, event])) > MAX_RECORD_BYTES // 2
        ):
            self.failed = True
            raise RiskMemoryError("risk event capacity exhausted")
        self.events.append(event)

    def commit(self):
        self._append(
            "EFFECT",
            {
                "intent_digest": self.intent.digest,
                "events": self.events,
                "memory": self.session.risk_memory(),
                "heads": self.anchors(),
            },
        )
        self.events = None
