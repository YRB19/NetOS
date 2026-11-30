"""One exposure store for trial evaluations and per-market confirmatory protocols.

Legacy files are immutable migration inputs, never alternate write targets. Unknown
legacy scope contaminates every window; a new declaration cannot resolve it by guessing.
Transactions use a POSIX advisory lock and atomic replacement on a local filesystem.
All writers must use this implementation. This is not independent time attestation.
"""

from __future__ import annotations

import copy
import fcntl
import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from markets.lane import MarketLane
from shared.time.clock import is_utc
from shared.versioning.atomic_json import write_json_atomic

SCHEMA = "holdout-store-v1"
UNTOUCHED = "UNTOUCHED"
REUSED = "REUSED_NON_CONFIRMATORY"


class HoldoutStoreError(ValueError):
    """Invalid, conflicting or unverifiable exposure evidence; fail closed."""


class HoldoutReuseError(HoldoutStoreError, RuntimeError):
    """The requested holdout is already exposed and the policy rejects reuse."""


def validate_window(start: datetime, end: datetime) -> None:
    if (
        not isinstance(start, datetime)
        or not isinstance(end, datetime)
        or not is_utc(start)
        or not is_utc(end)
        or end <= start
    ):
        raise HoldoutStoreError("holdout requires UTC start < end")


def _identifier(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise HoldoutStoreError("holdout id must be non-empty")


def _lane(lane: MarketLane) -> None:
    if not isinstance(lane, MarketLane):
        raise HoldoutStoreError("holdout requires a market lane")


def _scope(row: dict) -> tuple[MarketLane, datetime, datetime] | None:
    values = [row.get(k) for k in ("lane", "start", "end")]
    if all(v is None for v in values):
        return None
    try:
        lane = MarketLane(values[0])
        start, end = (datetime.fromisoformat(v) for v in values[1:])
        validate_window(start, end)
        return lane, start, end
    except (ValueError, TypeError) as exc:
        raise HoldoutStoreError("invalid exposure scope") from exc


def _validate_rows(holdout_id: str, rows: list) -> None:
    _identifier(holdout_id)
    if not isinstance(rows, list) or not rows:
        raise HoldoutStoreError("exposure history must be a non-empty list")
    known_scope = None
    for number, row in enumerate(rows, 1):
        if (
            not isinstance(row, dict)
            or row.get("holdout_id") != holdout_id
            or type(row.get("exposure_number")) is not int
            or row["exposure_number"] != number
            or row.get("status_at_exposure") not in (UNTOUCHED, REUSED)
            or (number > 1 and row["status_at_exposure"] != REUSED)
            or not isinstance(row.get("protocol_id"), str)
            or not row["protocol_id"].strip()
            or row.get("mode") not in ("EXPLORATORY", "CONFIRMATORY")
            or "run_id" not in row
            or "protocol_hash" not in row
            or not (row["run_id"] is None or isinstance(row["run_id"], str))
            or not (row["protocol_hash"] is None or isinstance(row["protocol_hash"], str))
        ):
            raise HoldoutStoreError("invalid exposure history identity, numbering or status")
        try:
            if not is_utc(datetime.fromisoformat(row["recorded_at"])):
                raise ValueError("not UTC")
        except (KeyError, ValueError, TypeError) as exc:
            raise HoldoutStoreError("invalid exposure recorded_at") from exc
        scope = _scope(row)
        if scope is not None:
            if known_scope is not None and scope != known_scope:
                raise HoldoutStoreError("holdout exposure scope changed")
            known_scope = scope


def _validate_windows(windows: dict) -> None:
    if not isinstance(windows, dict):
        raise HoldoutStoreError("invalid holdout declarations")
    for holdout_id, row in windows.items():
        _identifier(holdout_id)
        try:
            validate_window(
                datetime.fromisoformat(row["start"]), datetime.fromisoformat(row["end"])
            )
            if type(row["exposed"]) is not bool or not isinstance(row["why"], str):
                raise ValueError("invalid exposure flag or reason")
            if row["exposed"] and not row["why"].strip():
                raise ValueError("missing exposure reason")
        except (KeyError, ValueError, TypeError) as exc:
            raise HoldoutStoreError("invalid holdout declaration") from exc


def _validate(data: dict) -> None:
    if not isinstance(data, dict) or set(data) != {"schema", "windows", "exposures", "legacy"}:
        raise HoldoutStoreError("invalid holdout store document")
    if data["schema"] != SCHEMA or not isinstance(data["legacy"], dict):
        raise HoldoutStoreError("unsupported holdout store schema")
    if not isinstance(data["windows"], dict) or set(data["windows"]) != {
        lane.value for lane in MarketLane
    }:
        raise HoldoutStoreError("invalid holdout market lanes")
    for windows in data["windows"].values():
        _validate_windows(windows)
    if not isinstance(data["exposures"], dict):
        raise HoldoutStoreError("invalid exposure histories")
    for holdout_id, rows in data["exposures"].items():
        _validate_rows(holdout_id, rows)
    for name, value in data["legacy"].items():
        parts = Path(name).parts
        if len(parts) == 2 and parts[0] == "holdouts" and parts[1].endswith(".jsonl"):
            _validate_rows(Path(parts[1]).stem, value)
        elif name in {f"{lane.value}/holdouts.json" for lane in MarketLane}:
            _validate_windows(value)
        else:
            raise HoldoutStoreError("invalid legacy holdout source identity")


def _overlaps(data: dict, lane: MarketLane | None, start=None, end=None) -> bool:
    for market, windows in data["windows"].items():
        for window in windows.values():
            if window["exposed"] and (
                lane is None
                or (
                    market == lane.value
                    and datetime.fromisoformat(window["start"]) <= end
                    and start <= datetime.fromisoformat(window["end"])
                )
            ):
                return True
    for rows in data["exposures"].values():
        for row in rows:
            scope = _scope(row)
            if scope is None or lane is None:
                return True
            market, first, last = scope
            if market is lane and first <= end and start <= last:
                return True
    return False


class HoldoutStore:
    def __init__(self, root: Path | str):
        self.root = Path(root).resolve()
        self.path = self.root / "holdouts" / "registry.json"
        self.lock_path = self.path.with_suffix(".lock")

    def _load(self) -> dict:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except (ValueError, UnicodeError) as exc:
                raise HoldoutStoreError("unreadable holdout store") from exc
        else:
            data = {
                "schema": SCHEMA,
                "windows": {lane.value: {} for lane in MarketLane},
                "exposures": {},
                "legacy": {},
            }
        _validate(data)
        return data

    def _import_legacy(self, data: dict) -> None:
        sources = sorted((self.root / "holdouts").glob("*.jsonl"))
        sources += [
            self.root / lane.value / "holdouts.json"
            for lane in MarketLane
            if (self.root / lane.value / "holdouts.json").exists()
        ]
        present = {p.relative_to(self.root).as_posix() for p in sources}
        if set(data["legacy"]) - present:
            raise HoldoutStoreError("a migrated legacy holdout source is missing")
        for path in sources:
            name = path.relative_to(self.root).as_posix()
            try:
                content = path.read_text(encoding="utf-8")
                value = (
                    [json.loads(line) for line in content.splitlines() if line.strip()]
                    if path.suffix == ".jsonl"
                    else json.loads(content)
                )
            except (ValueError, UnicodeError) as exc:
                raise HoldoutStoreError(f"invalid legacy holdout source: {name}") from exc
            prior = data["legacy"].get(name)
            if path.suffix == ".jsonl":
                if not value:
                    if prior:
                        raise HoldoutStoreError("legacy exposure history was truncated")
                    continue  # an empty file does not record exposure
                _validate_rows(path.stem, value)
                if prior is not None and value[: len(prior)] != prior:
                    raise HoldoutStoreError("legacy exposure history was changed or truncated")
                current = data["exposures"].get(path.stem, [])
                common = min(len(value), len(current))
                if current[:common] != value[:common]:
                    raise HoldoutStoreError("legacy and canonical exposure histories conflict")
                if len(value) > len(current):
                    data["exposures"][path.stem] = value
            else:
                _validate_windows(value)
                if prior is not None:
                    self._merge_windows(copy.deepcopy(prior), value, allow_removal=False)
                market = path.parent.name
                self._merge_windows(data["windows"][market], value)
            data["legacy"][name] = value

    @staticmethod
    def _merge_windows(current: dict, incoming: dict, *, allow_removal=True) -> None:
        if not allow_removal and set(current) - set(incoming):
            raise HoldoutStoreError("legacy holdout declaration was removed")
        for holdout_id, row in incoming.items():
            if holdout_id in current:
                old = current[holdout_id]
                if old["start"] != row["start"] or old["end"] != row["end"]:
                    raise HoldoutStoreError("legacy holdout boundaries changed")
                if (
                    not allow_removal
                    and old["exposed"]
                    and (not row["exposed"] or old["why"] != row["why"])
                ):
                    raise HoldoutStoreError("legacy holdout exposure was reset or changed")
                if old["exposed"]:
                    continue  # a legacy false flag never clears a canonical exposure
            current[holdout_id] = copy.deepcopy(row)

    @contextmanager
    def transaction(self) -> Iterator[dict]:
        """Serialize read/import/check/write, including failed operations and restarts."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock_path.open("a", encoding="utf-8") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                data = self._load()
                before = copy.deepcopy(data)
                self._import_legacy(data)
                yield data
                if data != before:
                    _validate(data)
                    write_json_atomic(self.path, data)
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def declarations(self, lane: MarketLane) -> dict:
        _lane(lane)
        with self.transaction() as data:
            return copy.deepcopy(data["windows"][lane.value])

    @contextmanager
    def snapshot(self) -> Iterator[dict]:
        """Read without creating/migrating files, for read-only evidence verification.

        Once a writer has created the stable lock file, share its lock. With no lock
        yet, a concurrent first write can only reveal an old or new atomic snapshot;
        missing exposure evidence cannot grant verification of a new evaluation.
        """
        if self.lock_path.exists():
            with self.lock_path.open("r", encoding="utf-8") as lock:
                fcntl.flock(lock.fileno(), fcntl.LOCK_SH)
                try:
                    data = self._load()
                    self._import_legacy(data)
                    yield data
                finally:
                    fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        else:
            data = self._load()
            self._import_legacy(data)
            yield data

    def declare(self, lane: MarketLane, holdout_id: str, start: datetime, end: datetime):
        _lane(lane)
        _identifier(holdout_id)
        validate_window(start, end)
        with self.transaction() as data:
            windows = data["windows"][lane.value]
            if holdout_id in windows:
                old = windows[holdout_id]
                if (
                    datetime.fromisoformat(old["start"]) != start
                    or datetime.fromisoformat(old["end"]) != end
                ):
                    raise HoldoutStoreError("holdout already declared with different boundaries")
                return
            windows[holdout_id] = {
                "start": start.isoformat(),
                "end": end.isoformat(),
                "exposed": False,
                "why": "",
            }

    def mark_exposed(self, lane: MarketLane, holdout_id: str, why: str) -> None:
        _lane(lane)
        if not isinstance(why, str) or not why.strip():
            raise HoldoutStoreError("exposure requires a reason")
        with self.transaction() as data:
            windows = data["windows"][lane.value]
            if holdout_id not in windows:
                raise HoldoutStoreError("cannot expose an undeclared holdout")
            if not windows[holdout_id]["exposed"]:
                windows[holdout_id].update(exposed=True, why=why)

    def exposures(self, holdout_id: str) -> list[dict]:
        _identifier(holdout_id)
        with self.snapshot() as data:
            return copy.deepcopy(data["exposures"].get(holdout_id, []))

    def is_exposed(self, holdout_id: str) -> bool:
        _identifier(holdout_id)
        with self.snapshot() as data:
            return bool(data["exposures"].get(holdout_id)) or any(
                windows.get(holdout_id, {}).get("exposed", False)
                for windows in data["windows"].values()
            )

    def overlaps_exposed(self, lane: MarketLane, start: datetime, end: datetime) -> bool:
        _lane(lane)
        validate_window(start, end)
        with self.transaction() as data:
            return _overlaps(data, lane, start, end)

    @contextmanager
    def guard_unexposed(self, lane: MarketLane, start: datetime, end: datetime) -> Iterator:
        _lane(lane)
        validate_window(start, end)
        with self.transaction() as data:
            if _overlaps(data, lane, start, end):
                raise HoldoutStoreError(
                    "confirmatory window overlaps an EXPOSED holdout or unresolved legacy exposure"
                )
            yield

    def expose(self, record: dict, *, reject: bool, lane=None, start=None, end=None) -> str:
        _identifier(record["holdout_id"])
        scope = None
        if any(v is not None for v in (lane, start, end)):
            _lane(lane)
            validate_window(start, end)
            scope = lane, start, end
        with self.transaction() as data:
            holdout_id = record["holdout_id"]
            rows = data["exposures"].get(holdout_id, [])
            for row in rows:
                prior_scope = _scope(row)
                if prior_scope is not None and prior_scope != scope:
                    raise HoldoutStoreError("holdout exposure scope cannot change")
            reused = bool(rows) or _overlaps(data, lane, start, end)
            if reused and reject:
                raise HoldoutReuseError(
                    f"holdout {holdout_id} overlaps already exposed data or unresolved legacy "
                    "exposure; the frozen protocol policy REJECTs reuse"
                )
            status = REUSED if reused else UNTOUCHED
            record = {**record, "exposure_number": len(rows) + 1, "status_at_exposure": status}
            if scope is not None:
                record.update(lane=lane.value, start=start.isoformat(), end=end.isoformat())
            data["exposures"][holdout_id] = [*rows, record]
            return status
