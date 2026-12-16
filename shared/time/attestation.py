"""Offline RFC 3161 evidence. No default authority, network calls or local-time proof.

Trust is supplied by the operator, outside the evidence directory. Tests use a local
test CA; that exercises cryptography but is never independent market evidence.
"""

from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from shared.time.clock import is_utc
from shared.versioning.atomic_json import write_json_atomic
from shared.versioning.content_hash import hash_json_stable

MAX_RECEIPT_BYTES = 1024 * 1024


class AttestationError(ValueError):
    pass


@dataclass(frozen=True)
class Commitment:
    kind: str
    lane: str
    subject: str
    content_hash: str

    def __post_init__(self) -> None:
        if not all(isinstance(v, str) and v.strip() for v in asdict(self).values()):
            raise AttestationError("commitment fields must be non-empty strings")
        if not re.fullmatch(r"[0-9a-f]{64}", self.content_hash):
            raise AttestationError("commitment requires a SHA-256 content hash")

    def digest(self) -> str:
        return hash_json_stable({"schema": "netos-commitment-v1", **asdict(self)})


@dataclass(frozen=True)
class TimeVerification:
    verified: bool
    reason: str
    commitment_digest: str
    timestamp: datetime | None = None
    latest: datetime | None = None
    receipt_hash: str | None = None
    trust_hash: str | None = None
    policy_oid: str | None = None

    def to_dict(self) -> dict:
        return {k: v.isoformat() if isinstance(v, datetime) else v for k, v in asdict(self).items()}


def _field(text: str, name: str) -> str:
    values = re.findall(rf"^{re.escape(name)}: (.+)$", text, re.MULTILINE)
    if len(values) != 1:
        raise AttestationError(f"unrecognized RFC 3161 {name}")
    return values[0]


def _signed_time(text: str) -> tuple[datetime, timedelta]:
    value = _field(text, "Time stamp")
    match = re.fullmatch(
        r"([A-Z][a-z]{2})\s+(\d{1,2}) (\d\d):(\d\d):(\d\d)(\.\d{1,6})? (\d{4}) GMT", value
    )
    if match is None:
        raise AttestationError("unrecognized RFC 3161 UTC timestamp")
    month, day, hour, minute, second, fraction, year = match.groups()
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    microsecond = int((fraction or ".")[1:].ljust(6, "0"))
    at = datetime(
        int(year),
        months.index(month) + 1,
        int(day),
        int(hour),
        int(minute),
        int(second),
        microsecond,
        tzinfo=UTC,
    )
    # Missing token accuracy is not interpreted as perfect precision. A provider's
    # policy-defined accuracy requires a separate reviewed implementation/contract.
    accuracy = _field(text, "Accuracy")
    match = re.fullmatch(
        r"(0x[0-9A-Fa-f]+|unspecified) seconds, "
        r"(0x[0-9A-Fa-f]+|unspecified) millis, (0x[0-9A-Fa-f]+|unspecified) micros",
        accuracy,
    )
    if match is None or all(v == "unspecified" for v in match.groups()):
        raise AttestationError("RFC 3161 receipt must declare accuracy")
    seconds, millis, micros = [0 if v == "unspecified" else int(v, 16) for v in match.groups()]
    if millis > 999 or micros > 999:
        raise AttestationError("invalid RFC 3161 accuracy")
    return at, timedelta(seconds=seconds, milliseconds=millis, microseconds=micros)


class RFC3161Verifier:
    """Verify against a pinned operator-selected CA bundle and allowed TSA policies.

    Requires an OpenSSL CLI with `ts` and `-CAstore` support. No executable, trust
    anchor, policy or time assertion is accepted from the receipt document itself.
    """

    def __init__(
        self,
        ca_file: Path | str,
        ca_sha256: str,
        policy_oids: frozenset[str],
        *,
        executable: str = "openssl",
        timeout: float = 10,
    ):
        if not re.fullmatch(r"[0-9a-f]{64}", ca_sha256) or not policy_oids:
            raise AttestationError("explicit pinned trust and TSA policy OIDs are required")
        if not all(re.fullmatch(r"\d+(\.\d+)+", oid) for oid in policy_oids):
            raise AttestationError("TSA policy OIDs must be numeric")
        self.ca_file = Path(ca_file)
        self.ca_sha256 = ca_sha256
        self.policy_oids = frozenset(policy_oids)
        self.executable = shutil.which(executable) or executable
        if not math.isfinite(timeout) or timeout <= 0 or timeout > 60:
            raise AttestationError("verification timeout must be in (0,60]")
        self.timeout = timeout

    def _run(self, args: list[str], work: Path) -> bytes:
        env = {
            **os.environ,
            "LC_ALL": "C",
            "OPENSSL_CONF": str(work / "empty.cnf"),
            "SSL_CERT_FILE": str(work / "ca.pem"),
            "SSL_CERT_DIR": str(work / "empty"),
        }
        try:
            result = subprocess.run(
                [self.executable, "ts", *args],
                capture_output=True,
                env=env,
                timeout=self.timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise AttestationError(f"timestamp verifier unavailable: {type(exc).__name__}") from exc
        if result.returncode:
            raise AttestationError("RFC 3161 cryptographic verification/decoding failed")
        return result.stdout

    def query(self, commitment: Commitment) -> bytes:
        """Build a TSQ for manual delivery to the approved TSA; sends nothing."""
        with tempfile.TemporaryDirectory(prefix="netos-tsq-") as directory:
            work = Path(directory)
            (work / "empty.cnf").write_text("")
            # This proves existence of content, not freshness of a particular
            # request. Omit nonce rather than generate a nonce we do not verify.
            return self._run(
                ["-query", "-digest", commitment.digest(), "-sha256", "-cert", "-no_nonce"], work
            )

    def verify(self, commitment: Commitment, response: bytes, before: datetime) -> TimeVerification:
        if not is_utc(before):
            raise AttestationError("timestamp deadline must be UTC")
        try:
            if not response or len(response) > MAX_RECEIPT_BYTES:
                raise AttestationError("timestamp receipt is empty or too large")
            trust = self.ca_file.read_bytes()
            if hashlib.sha256(trust).hexdigest() != self.ca_sha256:
                raise AttestationError("timestamp trust bundle pin mismatch")
            with tempfile.TemporaryDirectory(prefix="netos-ts-verify-") as directory:
                work = Path(directory)
                (work / "empty").mkdir()
                (work / "empty.cnf").write_text("")
                (work / "ca.pem").write_bytes(trust)
                (work / "response.tsr").write_bytes(response)
                self._run(
                    [
                        "-verify",
                        "-digest",
                        commitment.digest(),
                        "-in",
                        str(work / "response.tsr"),
                        "-CAfile",
                        str(work / "ca.pem"),
                        "-CApath",
                        str(work / "empty"),
                        "-CAstore",
                        str(work / "empty"),
                    ],
                    work,
                )
                text = self._run(
                    [
                        "-reply",
                        "-in",
                        str(work / "response.tsr"),
                        "-text",
                    ],
                    work,
                ).decode("ascii")
            if _field(text, "Hash Algorithm") != "sha256":
                raise AttestationError("timestamp message imprint must use SHA-256")
            policy = _field(text, "Policy OID")
            if policy not in self.policy_oids:
                raise AttestationError("timestamp TSA policy is not allowed")
            at, accuracy = _signed_time(text)
            latest = at + accuracy
            if latest >= before:
                raise AttestationError("timestamp plus accuracy is not before the outcome window")
            return TimeVerification(
                True,
                "RFC3161_VERIFIED_BEFORE_WINDOW",
                commitment.digest(),
                at,
                latest,
                hashlib.sha256(response).hexdigest(),
                self.ca_sha256,
                policy,
            )
        except AttestationError as exc:
            return TimeVerification(False, str(exc), commitment.digest())
        except (OSError, ValueError, OverflowError) as exc:
            return TimeVerification(
                False, f"timestamp verification failed: {type(exc).__name__}", commitment.digest()
            )


class TimestampEvidence:
    """Atomic receipt attachment; verification is read-only and repeats cryptography."""

    def __init__(self, root: Path | str, verifier: RFC3161Verifier):
        self.root = Path(root) / "commit-time"
        self.verifier = verifier

    def path_for(self, commitment: Commitment) -> Path:
        return self.root / f"{commitment.digest()}.json"

    def attach(self, commitment: Commitment, response: bytes, before: datetime) -> TimeVerification:
        result = self.verifier.verify(commitment, response, before)
        if not result.verified:
            raise AttestationError(result.reason)
        document = {
            "schema": "netos-timestamp-receipt-v1",
            "commitment": asdict(commitment),
            "response_base64": base64.b64encode(response).decode("ascii"),
        }
        path = self.path_for(commitment)
        path.parent.mkdir(parents=True, exist_ok=True)
        with (self.root / "attachments.lock").open("a", encoding="utf-8") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                if path.exists():
                    if json.loads(path.read_text()) != document:
                        raise AttestationError("a different timestamp receipt is already attached")
                else:
                    write_json_atomic(path, document)
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        return result

    def verify(self, commitment: Commitment, before: datetime) -> TimeVerification:
        try:
            path = self.path_for(commitment)
            with path.open("rb") as stream:
                payload = stream.read(MAX_RECEIPT_BYTES * 2 + 1)
            if len(payload) > MAX_RECEIPT_BYTES * 2:
                raise AttestationError("timestamp evidence file is too large")
            document = json.loads(payload)
            if document["schema"] != "netos-timestamp-receipt-v1" or document[
                "commitment"
            ] != asdict(commitment):
                raise AttestationError("timestamp commitment descriptor mismatch")
            response = base64.b64decode(document["response_base64"], validate=True)
            return self.verifier.verify(commitment, response, before)
        except AttestationError as exc:
            return TimeVerification(False, str(exc), commitment.digest())
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return TimeVerification(
                False,
                f"timestamp evidence unavailable/invalid: {type(exc).__name__}",
                commitment.digest(),
            )


def verify_commit_time(
    evidence: TimestampEvidence | None, commitment: Commitment, before: datetime
) -> TimeVerification:
    if evidence is None:
        return TimeVerification(
            False, "no independent timestamp trust configured", commitment.digest()
        )
    return evidence.verify(commitment, before)
