"""Signed operator controls for one private internal-paper session (ADR-40).

The runtime has a pinned public key only. Signing keys, trusted clocks, current
restart-head receipts and OS ownership must be provided by the operator boundary.
"""

from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import os
import subprocess
import tempfile
from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from shared.versioning.atomic_json import write_json_atomic

SCHEMA = "paper-operator-command-v1"
STORE_SCHEMA = "paper-operator-controls-v1"
MAX_BYTES = 1048576
MAX_EVENTS = 256
STOP_RESERVE_BYTES = 8192
HASH_NAMES = {"strategy", "risk", "sizing", "data", "broker"}
ZERO_HASH = "0" * 64


class AuthorityError(RuntimeError):
    """Missing, invalid or inapplicable operator evidence: no execution permission."""


def canonical_bytes(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise AuthorityError("an aware processing clock is required")
    return value.astimezone(UTC)


def _text(value) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise AuthorityError("invalid operator text field")
    return value


def _hash(value) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(c not in "0123456789abcdef" for c in value)
    ):
        raise AuthorityError("invalid SHA256")
    return value


def _time(value) -> datetime:
    try:
        if not isinstance(value, str) or len(value) > 64:
            raise AuthorityError("invalid control timestamp")
        return utc(datetime.fromisoformat(value))
    except (ValueError, TypeError) as exc:
        raise AuthorityError("invalid control timestamp") from exc


def _unique_pairs(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise AuthorityError("duplicate JSON field")
        result[name] = value
    return result


@dataclass(frozen=True)
class ControlHead:
    sequence: int
    digest: str

    def __post_init__(self):
        if type(self.sequence) is not int or self.sequence < 0:
            raise AuthorityError("invalid control sequence")
        _hash(self.digest)
        if self.sequence == 0 and self.digest != ZERO_HASH:
            raise AuthorityError("invalid genesis head")


@dataclass(frozen=True)
class SessionGrant:
    authorization_id: str
    session_id: str
    instruments: tuple[str, ...]
    hashes: tuple[tuple[str, str], ...]
    valid_from: datetime
    expires_at: datetime
    max_order_quantity: int

    @classmethod
    def parse(cls, payload):
        fields = {
            "authorization_id",
            "session_id",
            "mode",
            "currency",
            "instruments",
            "configuration_hashes",
            "valid_from",
            "expires_at",
            "max_order_quantity",
        }
        if not isinstance(payload, dict) or set(payload) != fields:
            raise AuthorityError("invalid authorization schema")
        if payload["mode"] != "INTERNAL_PAPER" or payload["currency"] != "INR":
            raise AuthorityError("only private internal INR paper execution is supported")
        instruments, hashes = payload["instruments"], payload["configuration_hashes"]
        if (
            not isinstance(instruments, list)
            or not instruments
            or len(instruments) > 1000
            or any(not isinstance(i, str) for i in instruments)
            or len(set(instruments)) != len(instruments)
        ):
            raise AuthorityError("invalid instrument scope")
        for instrument in instruments:
            _text(instrument)
        if not isinstance(hashes, dict) or set(hashes) != HASH_NAMES:
            raise AuthorityError("all configuration hashes are required")
        for value in hashes.values():
            _hash(value)
        start, end = _time(payload["valid_from"]), _time(payload["expires_at"])
        quantity = payload["max_order_quantity"]
        if start >= end or type(quantity) is not int or quantity <= 0:
            raise AuthorityError("invalid authorization window or quantity limit")
        return cls(
            _text(payload["authorization_id"]),
            _text(payload["session_id"]),
            tuple(instruments),
            tuple(sorted(hashes.items())),
            start,
            end,
            quantity,
        )


@dataclass(frozen=True)
class ControlState:
    head: ControlHead
    grant: SessionGrant | None
    issued_at: datetime | None


@dataclass(frozen=True)
class SessionPermit:
    grant: SessionGrant
    head: ControlHead
    operator_key_sha256: str


class OperatorControlStore:
    """Verified signed history. Readers never create, initialize or repair files.

    Append accepts already signed commands; it has no signing API/private key.
    Advisory locks linearize a permission check plus execution against append.
    """

    def __init__(
        self, root: Path, public_key: bytes, operator_id: str, *, executable: str = "openssl"
    ):
        self.root = Path(root)
        self.path = self.root / "operator-controls.json"
        self.lock_path = self.root / "operator-controls.lock"
        if not isinstance(public_key, bytes) or not 0 < len(public_key) <= 16384:
            raise AuthorityError("a pinned operator public key is required")
        self._key, self._operator, self._executable = public_key, _text(operator_id), executable
        self._observed = ControlHead(0, ZERO_HASH)

    def _verify(self, envelope):
        if not isinstance(envelope, dict) or set(envelope) != {"body", "signature"}:
            raise AuthorityError("invalid signed command envelope")
        try:
            signature = base64.b64decode(envelope["signature"], validate=True)
            body = canonical_bytes(envelope["body"])
            if not signature or len(signature) > 2048:
                raise AuthorityError("invalid signature length")
            with tempfile.TemporaryDirectory(prefix="netos-public-verification-") as directory:
                root = Path(directory)
                (root / "operator.pub").write_bytes(self._key)
                (root / "signature").write_bytes(signature)
                result = subprocess.run(
                    [
                        self._executable,
                        "dgst",
                        "-sha256",
                        "-verify",
                        str(root / "operator.pub"),
                        "-signature",
                        str(root / "signature"),
                        "-sigopt",
                        "rsa_padding_mode:pkcs1",
                    ],
                    input=body,
                    capture_output=True,
                    timeout=5,
                )
            if result.returncode != 0:
                raise AuthorityError("operator signature did not verify")
        except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
            raise AuthorityError("operator signature could not be verified") from exc

    def _state(self, events, minimum: ControlHead):
        if not isinstance(events, list) or len(events) > MAX_EVENTS:
            raise AuthorityError("control history capacity exceeded or invalid")
        head, active, issued, used, revoked = ControlHead(0, ZERO_HASH), None, None, set(), set()
        anchors = {0: ZERO_HASH}
        for envelope in events:
            self._verify(envelope)
            body = envelope["body"]
            fields = {
                "schema",
                "sequence",
                "previous",
                "operator_id",
                "issued_at",
                "action",
                "payload",
            }
            if not isinstance(body, dict) or set(body) != fields:
                raise AuthorityError("invalid operator command schema")
            if (
                body["schema"] != SCHEMA
                or body["operator_id"] != self._operator
                or type(body["sequence"]) is not int
                or body["sequence"] != head.sequence + 1
                or body["previous"] != head.digest
            ):
                raise AuthorityError("operator command identity/chain mismatch")
            timestamp = _time(body["issued_at"])
            if issued is not None and timestamp < issued:
                raise AuthorityError("operator chronology moved backward")
            action, payload = body["action"], body["payload"]
            if action == "AUTHORIZE":
                grant = SessionGrant.parse(payload)
                if grant.authorization_id in used or grant.authorization_id in revoked:
                    raise AuthorityError("authorization identity cannot be reused")
                if timestamp >= grant.expires_at:
                    raise AuthorityError("authorization issued after its expiry")
                used.add(grant.authorization_id)
                active = grant
            elif action in ("STOP", "REVOKE"):
                fields = {"reason"} if action == "STOP" else {"reason", "authorization_id"}
                if not isinstance(payload, dict) or set(payload) != fields:
                    raise AuthorityError("invalid stop/revocation schema")
                _text(payload["reason"])
                if action == "STOP":
                    active = None
                else:
                    target = _text(payload["authorization_id"])
                    revoked.add(target)
                    if active is not None and active.authorization_id == target:
                        active = None
            else:
                raise AuthorityError("unknown operator action")
            head, issued = ControlHead(body["sequence"], digest(envelope)), timestamp
            anchors[head.sequence] = head.digest
        for anchor in (minimum, self._observed):
            if anchors.get(anchor.sequence) != anchor.digest:
                raise AuthorityError("control history is missing a required head (rollback/fork)")
        if len(events) == MAX_EVENTS and active is not None:
            raise AuthorityError("final control-history capacity is reserved for a stop")
        return ControlState(head, active, issued)

    @contextmanager
    def _lock(self, exclusive=False):
        try:
            handle = self.lock_path.open("rb")
        except OSError as exc:
            raise AuthorityError("operator control storage/lock unavailable") from exc
        with handle:
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
            except OSError as exc:
                raise AuthorityError("operator control lock unavailable") from exc
            try:
                yield
            finally:
                # Errors AFTER a broker action must retain ambiguous-outcome semantics;
                # never relabel them as a structural authorization refusal/no order.
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _load(self, minimum):
        try:
            with self.path.open("rb") as handle:
                raw = handle.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise AuthorityError("control history byte capacity exceeded")
            document = json.loads(raw, object_pairs_hook=_unique_pairs)
            if (
                not isinstance(document, dict)
                or set(document) != {"schema", "events"}
                or document["schema"] != STORE_SCHEMA
            ):
                raise AuthorityError("invalid control store schema")
            state = self._state(document["events"], minimum)
            self._observed = state.head
            return document, state
        except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
            raise AuthorityError("operator control history is unavailable or invalid") from exc

    @contextmanager
    def read(self, minimum: ControlHead):
        with self._lock():
            _, state = self._load(minimum)
            yield state  # shared lock remains held through the caller's broker action

    def initialize(self):
        self.root.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(self.lock_path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(descriptor)
        with self._lock(exclusive=True):
            if self.path.exists():
                raise AuthorityError("existing operator controls cannot be initialized again")
            write_json_atomic(self.path, {"schema": STORE_SCHEMA, "events": []})

    def append(self, envelope) -> ControlHead:
        # Detach caller-owned dictionaries before verification and writing.
        envelope = json.loads(canonical_bytes(envelope), object_pairs_hook=_unique_pairs)
        with self._lock(exclusive=True):
            document, _ = self._load(ControlHead(0, ZERO_HASH))
            document["events"].append(envelope)
            state = self._state(document["events"], self._observed)
            size = len(json.dumps(document, sort_keys=True, indent=1, allow_nan=False).encode())
            limit = MAX_BYTES - STOP_RESERVE_BYTES if state.grant is not None else MAX_BYTES
            if size > limit:
                raise AuthorityError("control history byte capacity exceeded")
            write_json_atomic(self.path, document)
            self._observed = state.head
            return state.head


class PaperSessionAuthority:
    """Read-only runtime authority pinned to one grant, session and configuration."""

    def __init__(
        self,
        store: OperatorControlStore,
        authorization_id: str,
        session_id: str,
        configuration_hashes: Mapping[str, str],
        minimum_head: ControlHead,
    ):
        hashes = dict(configuration_hashes)
        if set(hashes) != HASH_NAMES - {"broker"}:
            raise AuthorityError("strategy/risk/sizing/data configuration hashes are required")
        for value in hashes.values():
            _hash(value)
        if not isinstance(minimum_head, ControlHead):
            raise AuthorityError("a restart control-head receipt is required")
        self._store, self._hashes, self._minimum = store, hashes, minimum_head
        self._authorization, self._session = _text(authorization_id), _text(session_id)
        self._now = None

    def identity_payload(self):
        return {
            "authorization_id": self._authorization,
            "session_id": self._session,
            "operator_id": self._store._operator,
            "operator_key_sha256": hashlib.sha256(self._store._key).hexdigest(),
            "configuration_hashes": dict(self._hashes),
            "minimum_control_sequence": self._minimum.sequence,
            "minimum_control_digest": self._minimum.digest,
        }

    @contextmanager
    def permit(self, now, broker_hash, request=None):
        now = utc(now)
        if self._now is not None and now < self._now:
            raise AuthorityError("processing clock moved backward")
        self._now = now
        with self._store.read(self._minimum) as state:
            grant = state.grant
            if (
                grant is None
                or grant.authorization_id != self._authorization
                or grant.session_id != self._session
            ):
                raise AuthorityError("session is stopped, revoked or not authorized")
            if state.issued_at > now or not grant.valid_from <= now < grant.expires_at:
                raise AuthorityError("session authorization is not currently valid")
            if dict(grant.hashes) != {**self._hashes, "broker": _hash(broker_hash)}:
                raise AuthorityError("session configuration does not match operator authorization")
            if request is not None:
                quantity = request.quantity
                if (
                    request.instrument_id not in grant.instruments
                    or isinstance(quantity, bool)
                    or quantity <= 0
                    or quantity > grant.max_order_quantity
                    or int(quantity) != quantity
                ):
                    raise AuthorityError(
                        "order is outside the authorized instrument/quantity scope"
                    )
            yield SessionPermit(grant, state.head, hashlib.sha256(self._store._key).hexdigest())
