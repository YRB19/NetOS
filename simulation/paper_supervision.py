"""Operator-bound, deny-only POSIX process monitor (ADR-53).

Inherited pipe capabilities carry no key, broker or account lease. Acknowledgments
only add a necessary check; they never replace operator authority or grant execution.
"""

from __future__ import annotations

import json
import math
import os
import secrets
import select
import stat
import struct
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path
from threading import Lock
from time import monotonic

from risk_execution.broker.startup_authority import paper_session_identity_payload
from shared.versioning.content_hash import hash_bytes
from shared.versioning.runtime_artifact import canonical, source_fingerprint

MAX_FRAME = 16384
POLICY = "deny-only-paper-supervision-v1"
KINDS = frozenset({"BEGIN", "CHECK", "IDLE", "END", "CLOSE", "DENY"})
REASONS = frozenset(
    {
        "PROGRESS_TIMEOUT",
        "ACTION_TIMEOUT",
        "OWNER_DISCONNECTED",
        "OWNER_CLOSED",
        "OWNER_DENIED",
        "INVALID_PROGRESS",
        "CAPACITY",
        "MONITOR_FAILURE",
    }
)


class SupervisionError(RuntimeError):
    code = "SUPERVISION_DENIED"


def _require(condition, message):
    if not condition:
        raise SupervisionError(message)


def _positive(value):
    _require(isinstance(value, timedelta) and value > timedelta(0), "explicit time bound required")
    result = value // timedelta(microseconds=1)
    _require(result <= 86400 * 1000000, "supervision bound exceeds one day")
    return result


def _root(path):
    path = Path(path)
    _require(path.is_absolute() and path == path.resolve(), "canonical supervision root required")
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    return fd


def supervisor_policy(receipt_root, *, progress_timeout, response_timeout, max_checks, channel_id):
    progress, response = _positive(progress_timeout), _positive(response_timeout)
    _require(response < progress, "response bound must be below progress bound")
    _require(type(max_checks) is int and 1 <= max_checks <= 1000000, "invalid check capacity")
    _require(
        isinstance(channel_id, str) and 0 < len(channel_id) <= 128,
        "explicit channel identity required",
    )
    directory = _root(receipt_root)
    try:
        info = os.fstat(directory)
    finally:
        os.close(directory)
    return {
        "policy": POLICY,
        "receipt_root": str(receipt_root),
        "root_device": info.st_dev,
        "root_inode": info.st_ino,
        "progress_timeout_us": progress,
        "response_timeout_us": response,
        "max_checks": max_checks,
        "channel_id": channel_id,
        "implementation": source_fingerprint(SupervisedChannel),
    }


def validate_policy(policy):
    try:
        _require(isinstance(policy, dict), "concrete supervision policy required")
        for name in (
            "progress_timeout_us",
            "response_timeout_us",
            "max_checks",
            "root_device",
            "root_inode",
        ):
            _require(type(policy[name]) is int, "integer policy bounds required")
        expected = supervisor_policy(
            policy["receipt_root"],
            progress_timeout=timedelta(microseconds=policy["progress_timeout_us"]),
            response_timeout=timedelta(microseconds=policy["response_timeout_us"]),
            max_checks=policy["max_checks"],
            channel_id=policy["channel_id"],
        )
        _require(policy == expected, "supervision policy/source/root differs")
        return expected
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        raise SupervisionError("invalid supervision policy") from exc


def _binding(identity, policy):
    return {
        "schema": POLICY,
        "identity": paper_session_identity_payload(identity),
        "policy": validate_policy(policy),
    }


def _digest(value):
    return hash_bytes(canonical(value))


def _pairs(values):
    result = {}
    for key, value in values:
        _require(key not in result, "duplicate protocol field")
        result[key] = value
    return result


def _decode(raw):
    try:
        return json.loads(raw, object_pairs_hook=_pairs)
    except (ValueError, TypeError, RecursionError) as exc:
        raise SupervisionError("invalid protocol document") from exc


class _Pipe:
    """Two anonymous nonblocking pipes, with no network/listener capability."""

    def __init__(self, read_fd, write_fd):
        self.read_fd, self.write_fd = read_fd, write_fd
        os.set_blocking(read_fd, False)
        os.set_blocking(write_fd, False)
        self.timeout = 0.0
        self.closed = False

    def settimeout(self, timeout):
        self.timeout = timeout

    def recv(self, size):
        deadline = monotonic() + self.timeout
        while True:
            remaining = deadline - monotonic()
            if remaining <= 0 or not select.select([self.read_fd], [], [], remaining)[0]:
                raise TimeoutError("supervision pipe read deadline")
            try:
                return os.read(self.read_fd, size)
            except BlockingIOError:
                continue

    def sendall(self, raw):
        deadline, offset = monotonic() + self.timeout, 0
        while offset < len(raw):
            remaining = deadline - monotonic()
            if remaining <= 0 or not select.select([], [self.write_fd], [], remaining)[1]:
                raise TimeoutError("supervision pipe write deadline")
            try:
                offset += os.write(self.write_fd, raw[offset:])
            except BlockingIOError:
                continue

    def close(self):
        if not self.closed:
            self.closed = True
            os.close(self.read_fd)
            os.close(self.write_fd)


def _pipe_pair():
    owner_read, peer_write = os.pipe()
    try:
        peer_read, owner_write = os.pipe()
    except BaseException:
        os.close(owner_read)
        os.close(peer_write)
        raise
    return _Pipe(owner_read, owner_write), _Pipe(peer_read, peer_write)


def _receive(sock, deadline):
    def read(size):
        result = bytearray()
        while len(result) < size:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError("supervision read deadline")
            sock.settimeout(remaining)
            part = sock.recv(size - len(result))
            if not part:
                raise EOFError("supervision peer disconnected")
            result.extend(part)
        return bytes(result)

    size = struct.unpack("!I", read(4))[0]
    _require(0 < size <= MAX_FRAME, "supervision frame exceeds capacity")
    return _decode(read(size))


def _send(sock, value, deadline):
    raw = canonical(value)
    _require(0 < len(raw) <= MAX_FRAME, "supervision frame exceeds capacity")
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError("supervision write deadline")
    sock.settimeout(remaining)
    sock.sendall(struct.pack("!I", len(raw)) + raw)


def _write_once(directory, name, body):
    raw = canonical({"body": body, "digest": _digest(body)})
    _require(len(raw) <= MAX_FRAME, "receipt exceeds capacity")
    fd = os.open(
        name,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
        dir_fd=directory,
    )
    with os.fdopen(fd, "wb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    os.fsync(directory)


def _read_receipt(directory, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(fd, "rb") as handle:
        _require(stat.S_ISREG(os.fstat(handle.fileno()).st_mode), "receipt is not regular")
        raw = handle.read(MAX_FRAME + 1)
    _require(len(raw) <= MAX_FRAME, "receipt exceeds capacity")
    value = _decode(raw)
    _require(
        isinstance(value, dict)
        and set(value) == {"body", "digest"}
        and value["digest"] == _digest(value["body"]),
        "receipt integrity differs",
    )
    return value["body"]


@dataclass(frozen=True)
class SupervisionDenial:
    binding_hash: str
    reason: str
    last_sequence: int
    last_progress_digest: str
    observed_monotonic: str
    cancellation_confirmed: bool = False
    execution_reopen_allowed: bool = False


def inspect_denial(policy, identity):
    """Inspect terminal monitor observations, never cancellation or execution permission."""
    directory = None
    try:
        binding = _binding(identity, policy)
        directory = _root(policy["receipt_root"])
        _require(_read_receipt(directory, "start.json") == binding, "monitor binding differs")
        body = _read_receipt(directory, "denial.json")
        _require(
            isinstance(body, dict)
            and set(body)
            == {
                "binding_hash",
                "reason",
                "last_sequence",
                "last_progress_digest",
                "observed_monotonic",
                "cancellation_confirmed",
                "execution_reopen_allowed",
            },
            "denial schema differs",
        )
        _require(
            body["binding_hash"] == _digest(binding)
            and body["reason"] in REASONS
            and type(body["last_sequence"]) is int
            and 0 <= body["last_sequence"] <= policy["max_checks"]
            and isinstance(body["last_progress_digest"], str)
            and len(body["last_progress_digest"]) == 64
            and all(c in "0123456789abcdef" for c in body["last_progress_digest"])
            and body["cancellation_confirmed"] is False
            and body["execution_reopen_allowed"] is False,
            "invalid denial observations",
        )
        observed = float.fromhex(body["observed_monotonic"])
        _require(
            math.isfinite(observed)
            and observed >= 0
            and observed.hex() == body["observed_monotonic"],
            "invalid monitor time",
        )
        return SupervisionDenial(**body)
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        raise SupervisionError("denial receipt missing, corrupt or unavailable") from exc
    finally:
        if directory is not None:
            os.close(directory)


class SupervisedChannel:
    def __init__(self, sock, binding):
        self._transport, self._binding = sock, binding
        self.policy = binding["policy"]
        self._pid, self._sequence = os.getpid(), 0
        self._claimed, self._failed, self._lock = False, False, Lock()
        self.last_ack = None

    def claim(self, identity, *, clock=None):
        _require(os.getpid() == self._pid, "forked supervision capability is unavailable")
        with self._lock:
            _require(
                os.getpid() == self._pid
                and not self._claimed
                and not self._failed
                and _binding(identity, self.policy) == self._binding,
                "supervision capability already used or belongs to another session",
            )
            self._claimed = True
            self._clock = clock
            if clock is not None:
                clock._supervision_channel = self

    def exchange(self, kind):
        deadline = monotonic() + self.policy["response_timeout_us"] / 1000000
        _require(
            os.getpid() == self._pid and not self._failed and kind in KINDS,
            "supervision capability unavailable",
        )
        if not self._lock.acquire(timeout=max(0, deadline - monotonic())):
            self._failed = True
            raise SupervisionError("supervision channel busy beyond response bound")
        try:
            _require(not self._failed, "supervision capability is poisoned")
            self._sequence += 1
            request = {
                "binding_hash": _digest(self._binding),
                "sequence": self._sequence,
                "nonce": secrets.token_hex(32),
                "kind": kind,
            }
            _send(self._transport, request, deadline)
            response = _receive(self._transport, deadline)
            _require(
                response == {"ack": _digest(request)} and monotonic() < deadline,
                "stale or invalid supervision acknowledgment",
            )
            _require(not self._failed, "concurrent supervision failure")
            self.last_ack = {**request, "ack": response["ack"]}
            return dict(self.last_ack)
        except BaseException as exc:
            self._failed = True
            self._transport.close()
            if isinstance(exc, SupervisionError):
                raise
            raise SupervisionError("supervision exchange failed") from exc
        finally:
            self._lock.release()

    def close(self):
        if not self._failed and os.getpid() == self._pid:
            try:
                self.exchange("CLOSE")
            except SupervisionError:
                pass
        self._failed = True
        self._transport.close()


def require_supervised_clock(policy, clock, identity):
    if policy is None or "supervision" not in policy:
        return
    channel = getattr(clock, "_supervision_channel", None)
    _require(
        type(channel) is SupervisedChannel
        and channel._claimed
        and not channel._failed
        and channel._pid == os.getpid()
        and channel._clock is clock
        and channel.policy == policy["supervision"]
        and channel._binding == _binding(identity, channel.policy),
        "SUPERVISION_CAPABILITY_REQUIRED",
    )


class SupervisorProcess:
    def __init__(self, process, channel):
        self.process, self.channel = process, channel

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self.channel.close()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            # Only reap our own monitor. This says nothing about owner cleanup.
            self.process.kill()
            self.process.wait(timeout=2)


def launch_supervisor(identity, policy):
    """Launch a fresh monitor with public binding and one inherited pipe capability."""
    binding = _binding(identity, policy)
    owner, peer = _pipe_pair()
    process = None
    try:
        process = subprocess.Popen(
            [
                sys.executable,
                "-c",
                "from simulation.paper_supervision import _main; _main()",
                str(peer.read_fd),
                str(peer.write_fd),
                canonical(binding).decode(),
            ],
            pass_fds=(peer.read_fd, peer.write_fd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        peer.close()
        result = SupervisorProcess(process, SupervisedChannel(owner, binding))
        result.channel.exchange("IDLE")
        return result
    except BaseException as exc:
        owner.close()
        peer.close()
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=2)
        raise SupervisionError("monitor bootstrap failed; no permission") from exc


def _monitor(sock, binding):
    policy = validate_policy(binding["policy"])
    directory = _root(policy["receipt_root"])
    try:
        # Exclusive creation makes a receipt root single-use, including failed bootstrap.
        _write_once(directory, "start.json", binding)
        _require(
            not os.path.lexists(Path(policy["receipt_root"]) / "denial.json"),
            "existing denial cannot be adopted",
        )
        progress = policy["progress_timeout_us"] / 1000000
        response = policy["response_timeout_us"] / 1000000
        deadline, active, sequence = monotonic() + progress, None, 0
        last_digest, reason = _digest(binding), "MONITOR_FAILURE"
        while True:
            limit = min(deadline, active) if active is not None else deadline
            try:
                request = _receive(sock, limit)
                if monotonic() >= limit:
                    raise TimeoutError("late progress")
                _require(
                    isinstance(request, dict)
                    and set(request)
                    == {
                        "binding_hash",
                        "sequence",
                        "nonce",
                        "kind",
                    }
                    and request["binding_hash"] == _digest(binding)
                    and type(request["sequence"]) is int
                    and request["sequence"] == sequence + 1
                    and isinstance(request["nonce"], str)
                    and len(request["nonce"]) == 64
                    and all(c in "0123456789abcdef" for c in request["nonce"])
                    and request["kind"] in KINDS,
                    "invalid or replayed progress",
                )
                if sequence >= policy["max_checks"]:
                    reason = "CAPACITY"
                    break
                kind = request["kind"]
                if kind in {"DENY", "CLOSE"}:
                    reason = "OWNER_DENIED" if kind == "DENY" else "OWNER_CLOSED"
                    break
                _require(kind != "BEGIN" or active is None, "overlapping owner action")
                _require(kind != "END" or active is not None, "no owner action to end")
                now = monotonic()
                if kind == "BEGIN":
                    active = now + progress
                elif kind == "END":
                    active = None
                deadline = now + progress
                _send(sock, {"ack": _digest(request)}, min(limit, now + response))
                sequence, last_digest = request["sequence"], _digest(request)
            except TimeoutError:
                reason = (
                    "ACTION_TIMEOUT"
                    if active is not None and active <= deadline
                    else "PROGRESS_TIMEOUT"
                )
                break
            except (EOFError, ConnectionError):
                reason = "OWNER_DISCONNECTED"
                break
            except (SupervisionError, ValueError, TypeError, KeyError):
                reason = "INVALID_PROGRESS"
                break
            except OSError:
                reason = "MONITOR_FAILURE"
                break
        _write_once(
            directory,
            "denial.json",
            asdict(
                SupervisionDenial(
                    _digest(binding),
                    reason,
                    sequence,
                    last_digest,
                    monotonic().hex(),
                )
            ),
        )
    finally:
        os.close(directory)
        sock.close()


def _main():
    pipe = _Pipe(int(sys.argv[1]), int(sys.argv[2]))
    _monitor(pipe, _decode(sys.argv[3]))
