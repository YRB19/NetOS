"""Signed local operating bounds; observations are not host isolation or capacity forecasts."""

from __future__ import annotations

import json
import os
import stat
from datetime import timedelta
from pathlib import Path
from threading import current_thread
from time import monotonic

from risk_execution.broker import paper_journal
from risk_execution.broker.startup_authority import fresh_paper_evidence
from shared.versioning.runtime_artifact import source_fingerprint
from simulation import paper_feed_journal, paper_risk_journal, paper_settlement

ROLES = {"ledger", "controls", "account", "monitor"}


class OperatingLimitError(RuntimeError):
    def __init__(self, code, *, outcome_may_exist=False):
        super().__init__(code)
        self.code, self.outcome_may_exist = code, outcome_may_exist


def _require(condition, code):
    if not condition:
        raise OperatingLimitError(code)


def _pin(path):
    path = Path(path)
    _require(path.is_absolute() and path == path.resolve(), "CANONICAL_OPERATING_ROOT_REQUIRED")
    info = path.stat(follow_symlinks=False)
    _require(
        stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o022,
        "UNSAFE_OPERATING_ROOT",
    )
    return {"path": str(path), "device": info.st_dev, "inode": info.st_ino, "uid": info.st_uid}


def operating_policy(
    roots,
    *,
    max_duration,
    max_actions,
    max_stop_latency,
    reserve_records,
    reserve_bytes,
    min_free_bytes,
):
    _require(isinstance(roots, dict) and set(roots) == ROLES, "EXACT_OPERATING_ROOTS_REQUIRED")
    _require(
        isinstance(max_duration, timedelta) and timedelta(0) < max_duration <= timedelta(days=1),
        "INVALID_SESSION_DURATION",
    )
    _require(
        isinstance(max_stop_latency, timedelta)
        and timedelta(0) < max_stop_latency <= timedelta(days=1),
        "INVALID_STOP_LATENCY",
    )
    for value, maximum in (
        (max_actions, 1000000),
        (reserve_records, 511),
        (reserve_bytes, 2 * 1024 * 1024 - 1),
        (min_free_bytes, 2**50),
    ):
        _require(type(value) is int and 0 < value <= maximum, "INVALID_OPERATING_BOUND")
    pins = {role: _pin(path) for role, path in sorted(roots.items())}
    paths = [Path(p["path"]) for p in pins.values()]
    _require(
        not any(
            a.is_relative_to(b) or b.is_relative_to(a)
            for i, a in enumerate(paths)
            for b in paths[i + 1 :]
        ),
        "OVERLAPPING_OPERATING_ROOTS",
    )
    return {
        "policy": "paper-operating-limits-v1",
        "roots": pins,
        "max_duration_us": max_duration // timedelta(microseconds=1),
        "max_actions": max_actions,
        "max_stop_latency_us": max_stop_latency // timedelta(microseconds=1),
        "reserve_records": reserve_records,
        "reserve_bytes": reserve_bytes,
        "min_free_bytes": min_free_bytes,
        "implementation": source_fingerprint(OperatingBudget),
        "fresh_evidence_implementation": source_fingerprint(fresh_paper_evidence),
    }


def validate_operating_policy(policy):
    try:
        _require(
            type(policy) is dict
            and type(policy["max_duration_us"]) is int
            and type(policy["max_stop_latency_us"]) is int,
            "INVALID_OPERATING_POLICY",
        )
        _require(
            all(
                type(pin[k]) is int
                for pin in policy["roots"].values()
                for k in ("device", "inode", "uid")
            ),
            "INVALID_ROOT_PIN",
        )
        expected = operating_policy(
            {role: pin["path"] for role, pin in policy["roots"].items()},
            max_duration=timedelta(microseconds=policy["max_duration_us"]),
            max_actions=policy["max_actions"],
            max_stop_latency=timedelta(microseconds=policy["max_stop_latency_us"]),
            reserve_records=policy["reserve_records"],
            reserve_bytes=policy["reserve_bytes"],
            min_free_bytes=policy["min_free_bytes"],
        )
        _require(policy == expected, "OPERATING_POLICY_OR_ROOT_CHANGED")
        return expected
    except OperatingLimitError:
        raise
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise OperatingLimitError("INVALID_OPERATING_POLICY") from exc


def _pairs(values):
    result = {}
    for key, value in values:
        _require(key not in result, "DUPLICATE_STORAGE_FIELD")
        result[key] = value
    return result


def _safe_file(path):
    info = path.stat(follow_symlinks=False)
    _require(
        stat.S_ISREG(info.st_mode)
        and info.st_nlink == 1
        and info.st_uid == os.getuid()
        and not info.st_mode & 0o022,
        "UNSAFE_OPERATING_FILE",
    )
    return info


def storage_headroom(policy, layout, *, fresh=False):
    validate_operating_policy(policy)
    _require(
        {k: str(Path(v)) for k, v in layout["roots"].items()}
        == {k: v["path"] for k, v in policy["roots"].items()},
        "OPERATING_LAYOUT_MISMATCH",
    )
    free = {}
    for role, pin in policy["roots"].items():
        value = os.statvfs(pin["path"])
        free[role] = value.f_bavail * value.f_frsize
        _require(free[role] >= policy["min_free_bytes"], "FREE_SPACE_HEADROOM_EXHAUSTED")
    for path in layout["protected_files"]:
        _safe_file(Path(path))
    journals = [
        (
            "account",
            Path(layout["account_path"]),
            layout["account_max_records"],
            layout["account_max_bytes"],
        )
    ]
    journals.append(
        (
            "controls",
            Path(layout["control_path"]),
            layout["control_max_events"],
            layout["control_max_bytes"],
        )
    )
    root = Path(layout["roots"]["ledger"])
    journals += [
        (name, root / module.FILENAME, module.MAX_RECORDS, module.MAX_BYTES)
        for name, module in (
            ("broker", paper_journal),
            ("settlement", paper_settlement),
            ("feed", paper_feed_journal),
            ("risk", paper_risk_journal),
        )
    ]
    measured = {}
    for name, path, max_records, max_bytes in journals:
        if fresh and name in {"settlement", "feed", "risk"}:
            _require(not path.exists() and not path.is_symlink(), "PRIOR_LOCAL_EVIDENCE_PRESENT")
            size, count = 0, 0
        else:
            before = _safe_file(path)
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
            with os.fdopen(fd, "rb") as stream:
                opened = os.fstat(stream.fileno())
                _require(
                    (before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino),
                    "STORAGE_CHANGED_DURING_CHECK",
                )
                raw = stream.read(max_bytes + 1)
                after = os.fstat(stream.fileno())
            current = _safe_file(path)
            _require(
                (opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns)
                == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
                == (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns),
                "STORAGE_CHANGED_DURING_CHECK",
            )
            document = json.loads(raw, object_pairs_hook=_pairs)
            _require(
                type(document) is dict
                and type(document.get("events" if name == "controls" else "records")) is list,
                "INVALID_STORAGE_RECORDS",
            )
            size, count = len(raw), len(document["events" if name == "controls" else "records"])
        _require(
            max_bytes - size
            >= max(
                policy["reserve_bytes"],
                layout["control_stop_reserve_bytes"] if name == "controls" else 0,
            )
            and max_records - count >= policy["reserve_records"],
            "JOURNAL_HEADROOM_EXHAUSTED",
        )
        measured[name] = {
            "bytes": size,
            "records": count,
            "max_bytes": max_bytes,
            "max_records": max_records,
        }
    remaining = layout["monitor_max_checks"] - layout.get("monitor_used_checks", 0)
    _require(remaining >= policy["reserve_records"], "MONITOR_HEADROOM_EXHAUSTED")
    return {"free_bytes": free, "journals": measured, "monitor_checks_remaining": remaining}


class OperatingBudget:
    def __init__(self, policy, layout, channel):
        self.policy = validate_operating_policy(policy)
        self.channel = channel
        self.layout, self.started, self.actions = layout, monotonic(), 0
        self.pid, self.owner, self.clock = os.getpid(), None, None

    def claim(self, clock):
        _require(os.getpid() == self.pid and self.owner is None, "OPERATING_BUDGET_ALREADY_CLAIMED")
        self.owner, self.clock = current_thread(), clock

    def check_time(self):
        _require(os.getpid() == self.pid, "OPERATING_BUDGET_PROCESS_MISMATCH")
        _require(
            monotonic() - self.started < self.policy["max_duration_us"] / 1000000,
            "SESSION_DURATION_EXCEEDED",
        )

    def require_owner(self, clock):
        _require(
            os.getpid() == self.pid and current_thread() is self.owner and clock is self.clock,
            "OPERATING_OWNER_REQUIRED",
        )
        self.check_time()

    def begin(self):
        self.require_owner(self.clock)
        _require(self.actions < self.policy["max_actions"], "SESSION_ACTION_LIMIT")
        self.resources()
        self.check_time()
        self.actions += 1

    def resources(self):
        return storage_headroom(
            self.policy, {**self.layout, "monitor_used_checks": self.channel._sequence}
        )

    def receipt(self):
        self.require_owner(self.clock)
        return {"started_system_monotonic": float(self.started).hex(), "action_index": self.actions}


def require_operating_clock(policy, clock):
    if policy is None or "operating" not in policy:
        return
    from simulation.paper_dispatch_clock import _SampledClock

    _require(
        type(clock) is _SampledClock
        and type(getattr(clock, "operating_budget", None)) is OperatingBudget,
        "OPERATING_CLOCK_CAPABILITY_REQUIRED",
    )
    budget = clock.operating_budget
    _require(budget.policy == policy["operating"], "OPERATING_POLICY_MISMATCH")
    budget.require_owner(clock)
