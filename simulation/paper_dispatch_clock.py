"""Sampled owner clock and shared dispatch denial; no governance or execution grants."""

import math
from contextlib import contextmanager
from dataclasses import asdict
from threading import Lock, local
from time import monotonic as system_monotonic

from data.live.observation import _utc


class DispatchBlocked(RuntimeError):
    def __init__(self, code, *, outcome_may_exist=False):
        super().__init__(code)
        self.code = code
        self.outcome_may_exist = outcome_may_exist


class _SampledClock:
    def __init__(self, wall, monotonic, timeout, check, fence, fenced):
        self.wall, self.monotonic = wall, monotonic
        self.timeout, self.check, self.fence, self.fenced = timeout, check, fence, fenced
        self.local, self.lock = local(), Lock()
        self.last = None
        self.active = None
        self.market_check = None
        self.receipt_sink = None
        self.supervision_receipt = None
        self.operating_budget = None
        self.order_check = None
        self.fill_limits_required = False

    def read(self):
        with self.lock:
            now, mono = self.wall(), self.monotonic()
            _utc("dispatcher wall time", now)
            if type(mono) not in (float, int) or not math.isfinite(mono):
                raise DispatchBlocked("INVALID_MONOTONIC_CLOCK")
            if self.last is not None and (now < self.last[0] or mono < self.last[1]):
                raise DispatchBlocked("CLOCK_REGRESSION")
            self.last = now, mono
            return now, mono

    @contextmanager
    def sample(self, *, safety=False):
        system_start = system_monotonic()
        now, mono = self.read()
        self.local.sample = (now, mono, safety, system_start)
        if not safety:
            with self.lock:
                self.active = now, mono, system_start
        try:
            yield now, mono
        finally:
            if not safety:
                with self.lock:
                    self.active = None
            del self.local.sample

    def action_expired(self, now, mono):
        with self.lock:
            active = self.active
        return active is not None and (
            mono - active[1] >= self.timeout
            or (now - active[0]).total_seconds() >= self.timeout
            or system_monotonic() - active[2] >= self.timeout
        )

    def _require_budget(self, sample, now, mono, system_now):
        if self.operating_budget is not None:
            self.operating_budget.check_time()
        if (
            mono - sample[1] >= self.timeout
            or (now - sample[0]).total_seconds() >= self.timeout
            or system_now - sample[3] >= self.timeout
        ):
            self.fence("ACTION_TIMEOUT")
            raise DispatchBlocked("ACTION_TIMEOUT", outcome_may_exist=True)

    def __call__(self):
        sample = getattr(self.local, "sample", None)
        if sample is None:
            raise DispatchBlocked("NO_ACTIVE_DISPATCH_SAMPLE")
        return sample[0]

    def check_dispatch(self, *, instrument_id=None, record_receipt=True, request=None):
        sample = getattr(self.local, "sample", None)
        if sample is None or sample[2]:
            raise DispatchBlocked("NO_RISK_DISPATCH_SAMPLE")
        if self.fenced():
            raise DispatchBlocked("DISPATCHER_FENCED")
        now, mono = self.read()
        checked_system = system_monotonic()
        self._require_budget(sample, now, mono, checked_system)
        try:
            window = self.check(now, mono)
            # Recheck after potentially slow source/control I/O, before returning permission.
            fresh, current_mono = self.read()
            if self.fenced():
                raise DispatchBlocked("DISPATCHER_FENCED", outcome_may_exist=True)
            self._require_budget(sample, fresh, current_mono, system_monotonic())
            if not window.valid_from <= fresh < window.expires_at:
                raise DispatchBlocked("AUTHORITY_DENIED")
            if instrument_id is not None:
                self.market_check(fresh, instrument_id)
                fresh, current_mono = self.read()
            completed_system = system_monotonic()
            if request is not None and self.order_check is not None:
                self.order_check(fresh, request)
            self._require_budget(sample, fresh, current_mono, completed_system)
            if not window.valid_from <= fresh < window.expires_at:
                raise DispatchBlocked("AUTHORITY_DENIED")
            if self.fenced():
                raise DispatchBlocked("DISPATCHER_FENCED", outcome_may_exist=True)
            if record_receipt and self.receipt_sink is not None:
                window_payload = asdict(window)
                window_payload["instruments"] = sorted(window.instruments)
                for key in ("valid_from", "expires_at"):
                    window_payload[key] = window_payload[key].isoformat()
                self.receipt_sink(
                    "DISPATCH",
                    {
                        "logical_time": sample[0].isoformat(),
                        "sample_monotonic": float(sample[1]).hex(),
                        "checked_at": now.isoformat(),
                        "checked_monotonic": float(mono).hex(),
                        "completed_at": fresh.isoformat(),
                        "completed_monotonic": float(current_mono).hex(),
                        "sample_system_monotonic": float(sample[3]).hex(),
                        "checked_system_monotonic": float(checked_system).hex(),
                        "completed_system_monotonic": float(completed_system).hex(),
                        "instrument_id": instrument_id,
                        "window": window_payload,
                        **(
                            {
                                "intraday_order": {
                                    "key": request.idempotency_key,
                                    "instrument_id": request.instrument_id,
                                    "side": request.side.value,
                                }
                            }
                            if request is not None and self.order_check is not None
                            else {}
                        ),
                        **(
                            {"operating": self.operating_budget.receipt()}
                            if self.operating_budget is not None
                            else {}
                        ),
                        **(
                            {"supervision": self.supervision_receipt()}
                            if self.supervision_receipt is not None
                            else {}
                        ),
                    },
                )
            # The receipt sink is bounded by policy, but may still be descheduled.
            # No caller/watchdog scheduling is needed for the owner's final refusal.
            final, final_mono = self.read()
            self._require_budget(sample, final, final_mono, system_monotonic())
            if self.fenced():
                raise DispatchBlocked("DISPATCHER_FENCED", outcome_may_exist=True)
            if not window.valid_from <= final < window.expires_at:
                raise DispatchBlocked("AUTHORITY_DENIED")
            if request is not None and self.order_check is not None:
                self.order_check(final, request)
        except BaseException as exc:
            self.fence(getattr(exc, "code", "DISPATCH_CHECK_FAILED"))
            raise
