"""Single-writer sampled-time dispatcher with independent fail-closed fencing (ADR-48)."""

from copy import deepcopy
from dataclasses import asdict
from datetime import timedelta
from functools import partial
from pathlib import Path
from queue import Empty, Full, Queue
from threading import TIMEOUT_MAX, Event, Lock, Thread, current_thread, local
from time import monotonic as system_monotonic

from risk_execution.broker.startup_authority import (
    authority_clock_view,
    current_preflight_authority,
    current_startup_authority,
    fresh_paper_evidence,
    owned_account_binding,
    owned_dispatch_lease,
    paper_operating_layout,
)
from shared.versioning.runtime_artifact import source_fingerprint
from simulation.fresh_paper_session import FreshPaperSession
from simulation.paper_dispatch_clock import DispatchBlocked as DispatchBlocked
from simulation.paper_dispatch_clock import _SampledClock as _SampledClock
from simulation.paper_intraday import (
    check_intraday_order,
    deadline,
    uncovered_positions,
    validate_intraday_policy,
)
from simulation.paper_operating_limits import (
    OperatingBudget,
    OperatingLimitError,
    storage_headroom,
    validate_operating_policy,
)
from simulation.paper_risk_journal import RiskJournal
from simulation.paper_startup import bind_paper_configuration
from simulation.paper_supervision import SupervisedChannel, SupervisionError, validate_policy


def _seconds(value):
    if not isinstance(value, timedelta) or value <= timedelta(0):
        raise ValueError("positive explicit dispatcher time bounds are required")
    seconds = value.total_seconds()
    if seconds > TIMEOUT_MAX:
        raise ValueError("dispatcher time bound exceeds the platform wait capacity")
    return seconds


def dispatcher_policy(
    action_timeout,
    heartbeat_interval,
    *,
    supervision_policy=None,
    operating_policy=None,
    intraday_policy=None,
):
    timeout, interval = _seconds(action_timeout), _seconds(heartbeat_interval)
    if interval >= timeout:
        raise ValueError("heartbeat interval must be below the action timeout")
    result = {
        "policy": "paper-dispatch-policy-v2",
        "system_clock": "time.monotonic",
        "clock_implementation": source_fingerprint(_SampledClock),
        "action_timeout_us": action_timeout // timedelta(microseconds=1),
        "heartbeat_interval_us": heartbeat_interval // timedelta(microseconds=1),
        "implementation": source_fingerprint(PaperDispatcher),
        "risk_memory_implementation": source_fingerprint(RiskJournal),
        "session_implementation": source_fingerprint(FreshPaperSession),
    }

    if supervision_policy is not None:
        supervised = validate_policy(supervision_policy)
        if not (
            interval < supervised["progress_timeout_us"] / 1000000 <= timeout
            and supervised["response_timeout_us"] / 1000000 < timeout
        ):
            raise ValueError("supervision bounds must fit the dispatcher action budget")
        result.update(policy="paper-dispatch-policy-v3", supervision=supervised)
    if operating_policy is not None:
        if supervision_policy is None:
            raise ValueError("operating limits require independent supervision")
        result["operating"] = validate_operating_policy(operating_policy)
    if intraday_policy is not None:
        result["intraday"] = validate_intraday_policy(intraday_policy)
    return result


class PaperDispatcher:
    ACTIONS = frozenset({"process", "assess", "decide", "execute_quote"})

    def __init__(
        self,
        config,
        model,
        *,
        authority,
        root,
        identity,
        utc_clock,
        monotonic_clock,
        action_timeout,
        heartbeat_interval,
        account_minimum_head=None,
        supervision=None,
        operating_policy=None,
        intraday_policy=None,
        **components,
    ):
        self._timeout, self._interval = _seconds(action_timeout), _seconds(heartbeat_interval)
        if self._interval >= self._timeout:
            raise ValueError("heartbeat interval must be below the action timeout")
        if supervision is not None and type(supervision) is not SupervisedChannel:
            raise ValueError("concrete inherited supervision capability required")
        self._supervision = supervision
        self._intraday = (
            None if intraday_policy is None else validate_intraday_policy(intraday_policy)
        )
        self._intraday_outcome, self._last_exit_token = None, None
        self._dispatch_policy = dispatcher_policy(
            action_timeout,
            heartbeat_interval,
            supervision_policy=supervision.policy if supervision is not None else None,
            operating_policy=operating_policy,
            intraday_policy=self._intraday,
        )
        if components.get("dispatch_policy", self._dispatch_policy) != self._dispatch_policy:
            raise ValueError("dispatch policy differs from actual dispatcher bounds")
        components = {**components, "dispatch_policy": self._dispatch_policy}
        if supervision is not None:
            receipt_root = Path(supervision.policy["receipt_root"])
            protected_roots = [Path(root).resolve(), authority._store.root.resolve()]
            if components.get("account_policy") is not None:
                protected_roots.append(components["account_policy"].registry_root)
            if any(
                receipt_root.is_relative_to(p) or p.is_relative_to(receipt_root)
                for p in protected_roots
            ):
                raise ValueError(
                    "supervision receipts must be separate from execution/control roots"
                )
        self._config, self._model, self._authority = config, model, authority
        self._root, self._identity, self._components = root, identity, components
        self._account_minimum, self._account = account_minimum_head, None
        self._probe_views = local()
        self._bound = bind_paper_configuration(config, model, **components)
        self._state, self._requests, self._pulse_lock = Lock(), Lock(), Lock()
        self._fenced, self._reason, self._closed = Event(), None, False
        self._fenced_at, self._cancel_elapsed = None, None
        self._stop, self._ready, self._boot_error = Event(), Event(), None
        self._queue = Queue(maxsize=1)
        self._active = False
        self._cancelled, self._cancel_error, self._cancel_attempted = False, None, False
        self._last_pulse = None
        self._last_system_pulse = None
        self._clock = _SampledClock(
            utc_clock,
            monotonic_clock,
            self._timeout,
            self._check,
            self._fence,
            self._fenced.is_set,
        )
        if self._intraday is not None:
            self._clock.order_check = partial(check_intraday_order, self._intraday)
        self._clock.fill_limits_required = bool(
            getattr(components.get("feature_policy"), "execution", False)
        )
        self._budget = None
        if operating_policy is not None:
            if components.get("account_policy") is None or components.get("feature_policy") is None:
                raise ValueError("operating limits require bound account and captured features")
            layout = paper_operating_layout(components["account_policy"], root, identity, authority)
            layout["roots"]["monitor"] = supervision.policy["receipt_root"]
            layout["monitor_max_checks"] = supervision.policy["max_checks"]
            self._budget = OperatingBudget(operating_policy, layout, supervision)
            self._clock.operating_budget = self._budget
        if supervision is not None:
            supervision.claim(identity, clock=self._clock)
            self._clock.supervision_receipt = lambda: dict(self._probe_views.supervision_ack)
        self._worker = Thread(target=self._work, name="paper-owner", daemon=True)
        self._worker.start()
        if not self._ready.wait(self._timeout):
            self._fence("BOOTSTRAP_TIMEOUT")
            self._stop.set()
            raise DispatchBlocked("BOOTSTRAP_TIMEOUT", outcome_may_exist=True)
        if self._boot_error is not None:
            raise self._boot_error
        self._last_pulse = self._clock.read()[1]
        self._last_system_pulse = system_monotonic()
        self._watchdog = Thread(target=self._watch, name="paper-stop-watchdog", daemon=True)
        self._watchdog.start()

    def _fence(self, reason):
        with self._state:
            if not self._fenced.is_set():
                self._reason = reason
                self._fenced_at = system_monotonic()
                self._fenced.set()

    def _probe(self, now):
        if (
            dispatcher_policy(
                timedelta(seconds=self._timeout),
                timedelta(seconds=self._interval),
                supervision_policy=(
                    self._supervision.policy if self._supervision is not None else None
                ),
                operating_policy=self._budget.policy if self._budget is not None else None,
                intraday_policy=self._intraday,
            )
            != self._dispatch_policy
        ):
            raise DispatchBlocked("DISPATCH_POLICY_CHANGED")
        if not hasattr(self._probe_views, "authority"):
            self._probe_views.authority = authority_clock_view(self._authority)
        if bind_paper_configuration(self._config, self._model, **self._components) != self._bound:
            raise DispatchBlocked("CONFIGURATION_CHANGED")
        with current_startup_authority(
            self._probe_views.authority,
            self._identity,
            self._config,
            self._model,
            self._bound.hashes,
            now=now,
        ) as current:
            return current

    def _check(self, now, mono):
        if self._intraday is not None and now >= deadline(self._intraday, "flat_by"):
            raise DispatchBlocked("INTRADAY_SESSION_ENDED")
        if self._budget is not None:
            self._budget.check_time()
        if current_thread() is self._worker and self._account is not None:
            self._account.check()
        with self._state:
            last = self._last_pulse
            last_system = self._last_system_pulse
        if (last is not None and mono - last >= self._timeout) or (
            last_system is not None and system_monotonic() - last_system >= self._timeout
        ):
            raise DispatchBlocked("HEARTBEAT_OVERDUE")
        if self._supervision is not None:
            self._probe_views.supervision_ack = self._supervision.exchange(
                "CHECK" if current_thread() is self._worker else "IDLE"
            )
        return self._probe(now)

    def _watch(self):
        while not self._stop.wait(self._interval):
            self.pulse(wait=False)
            if self._supervision is not None and self._fenced.is_set():
                try:
                    self._supervision.exchange("DENY")
                except SupervisionError:
                    pass
                return

    def pulse(self, *, wait=True):
        """Read controls/time independently; only the owner worker may reconcile."""
        if self._stop.is_set():
            return False
        system_start = system_monotonic()
        acquired = (
            self._pulse_lock.acquire(timeout=self._timeout)
            if wait
            else self._pulse_lock.acquire(blocking=False)
        )
        if not acquired:
            if wait:
                self._fence("HEARTBEAT_TIMEOUT")
            return False
        try:
            try:
                now, mono = self._clock.read()
                if self._clock.action_expired(now, mono):
                    raise DispatchBlocked("ACTION_TIMEOUT", outcome_may_exist=True)
                window = self._check(now, mono)
                fresh, completed = self._clock.read()
                system_completed = system_monotonic()
                with self._state:
                    last_system = self._last_system_pulse
                if (
                    completed - mono >= self._timeout
                    or system_completed - system_start >= self._timeout
                    or (last_system is not None and system_completed - last_system >= self._timeout)
                ):
                    raise DispatchBlocked("HEARTBEAT_OVERDUE")
                if not window.valid_from <= fresh < window.expires_at:
                    raise DispatchBlocked("AUTHORITY_DENIED")
                with self._state:
                    self._last_pulse = completed
                    self._last_system_pulse = system_completed
            except BaseException as exc:
                self._fence(getattr(exc, "code", "HEARTBEAT_FAILED"))
            if wait:
                try:
                    self._request("maintenance", ())
                except DispatchBlocked as exc:
                    if exc.code == "CONCURRENT_DISPATCH":
                        return not self._fenced.is_set()
                    return False
            return not self._fenced.is_set()
        finally:
            self._pulse_lock.release()

    def _drain(self):
        try:
            with self._clock.sample(safety=True) as (now, _):
                if self._fenced.is_set():
                    if not self._cancel_attempted:
                        self._cancel_attempted = True
                        self._record("cancel_all", now, self._session.cancel_all, safety=True)
                        with self._state:
                            self._cancelled = True
                            self._cancel_elapsed = system_monotonic() - self._fenced_at
                            if (
                                self._budget is not None
                                and self._cancel_elapsed
                                >= self._budget.policy["max_stop_latency_us"] / 1000000
                            ):
                                self._cancel_error = "STOP_LATENCY_EXCEEDED"
                    if (
                        self._intraday is not None
                        and now >= deadline(self._intraday, "flat_by")
                        and self._intraday_outcome is None
                        and not self._risk.failed
                        and (self._account is None or not self._account.failed)
                    ):
                        result = self._record(
                            "intraday_close", now, self._session.intraday_close, safety=True
                        )
                        with self._state:
                            self._intraday_outcome = result
                elif self._intraday is not None and now >= deadline(self._intraday, "entry_cutoff"):
                    if self._session.pending_entries():
                        self._record(
                            "intraday_cancel_entries",
                            now,
                            self._session.cancel_entries,
                            safety=True,
                        )
                    if self._session._broker.heartbeat_due(now):
                        self._record("heartbeat", now, self._session.reconcile_if_due, safety=True)
                elif self._session._broker.heartbeat_due(now):
                    self._record("heartbeat", now, self._session.reconcile_if_due, safety=True)
            orb_trigger = None
            if not self._fenced.is_set() and self._clock.fill_limits_required:
                execution = self._session.orb_execution_state(now)
                orb_trigger = execution["trigger"]
                if (
                    execution.get("daily_loss", {}).get("latched")
                    and self._session.pending_entries()
                ):
                    with self._clock.sample(safety=True) as (sample, _):
                        self._record(
                            "daily_loss_cancel_entries",
                            sample,
                            self._session.cancel_entries,
                            safety=True,
                        )
            if (
                self._intraday is not None
                and not self._fenced.is_set()
                and (now >= deadline(self._intraday, "liquidate_at") or orb_trigger is not None)
            ):
                token = (self._session._feed.head, self._session._broker.journal_head)
                if token != self._last_exit_token and uncovered_positions(
                    self._session._settlement.portfolio_snapshot(),
                    self._session._settlement.lifecycle_snapshot(),
                ):
                    with self._state:
                        previous_active, self._active = self._active, True
                    try:
                        with self._clock.sample() as (sample, _):
                            self._record("decide", sample, self._session.decide)
                    finally:
                        with self._state:
                            self._active = previous_active
                    self._last_exit_token = (
                        self._session._feed.head,
                        self._session._broker.journal_head,
                    )
        except BaseException as exc:
            self._fence("RECONCILIATION_FAILED")
            with self._state:
                self._cancel_error = type(exc).__name__

    def _record(self, action, now, operation, *, safety=False):
        if not safety and self._budget is not None:
            self._budget.begin()
        if not safety and self._supervision is not None:
            self._supervision.exchange("BEGIN")
        if safety and self._risk.failed:
            return operation()
        account = self._account
        if account is not None:
            try:
                account.begin(action, self._account_heads())
            except BaseException:
                account.failed = True
                if not safety:
                    raise
                account = None
        try:
            self._risk.begin(action, now)
        except BaseException:
            self._risk.failed = True
            if account is not None:
                account.failed = True
            if safety:
                return operation()
            raise
        try:
            result = operation()
            self._risk.commit()
            if account is not None:
                account.commit(self._account_heads())
            if not safety:
                # Evidence commits can stall after execution. Keep those effects,
                # but do not acknowledge success after the action/authority expires.
                try:
                    if self._budget is not None:
                        self._budget.resources()
                    self._clock.check_dispatch(record_receipt=False)
                    if self._supervision is not None:
                        self._supervision.exchange("END")
                        self._clock.check_dispatch(record_receipt=False)
                except (DispatchBlocked, SupervisionError, OperatingLimitError) as exc:
                    # Admission refusals default to no possible outcome. This
                    # check follows committed action effects, so preserve doubt.
                    raise DispatchBlocked(exc.code, outcome_may_exist=True) from exc
            return result
        except BaseException:
            self._risk.failed = True
            if account is not None:
                account.failed = True
            raise

    def _account_heads(self):
        return {**self._risk.anchors(), "risk": asdict(self._risk.head)}

    def _work(self):
        try:
            if self._budget is not None:
                self._budget.claim(self._clock)
                storage_headroom(self._budget.policy, self._budget.layout, fresh=True)
                with fresh_paper_evidence(
                    self._components["account_policy"],
                    self._root,
                    self._identity,
                    self._authority,
                    self._account_minimum,
                ):
                    with current_preflight_authority(
                        self._authority,
                        self._identity,
                        self._config,
                        self._model,
                        self._bound.hashes,
                        now=self._clock.wall(),
                    ):
                        storage_headroom(self._budget.policy, self._budget.layout, fresh=True)
                self._budget.check_time()
                if self._stop.is_set() or self._fenced.is_set():
                    return
            with (
                owned_account_binding(
                    self._components.get("account_policy"),
                    self._root,
                    self._identity,
                    self._authority,
                    self._account_minimum,
                ) as account,
                owned_dispatch_lease(self._root, self._identity) as lease,
            ):
                self._account = account
                if self._stop.is_set():
                    return
                with self._clock.sample():
                    self._session = FreshPaperSession(
                        self._config,
                        self._model,
                        authority=self._authority,
                        lease=lease,
                        account_lease=account,
                        clock=self._clock,
                        **self._components,
                    )
                self._clock.market_check = self._session.check_dispatch_quote
                self._risk = RiskJournal(self._session, self._dispatch_policy)
                if account is not None:
                    account.bootstrap(self._account_heads())
                self._session._risk_observer = self._risk.event
                self._clock.receipt_sink = self._risk.event
                self._ready.set()
                try:
                    while not self._stop.is_set():
                        try:
                            action, args, done, box = self._queue.get(timeout=self._interval)
                        except Empty:
                            self._drain()
                            continue
                        risk_action = action in self.ACTIONS or action == "decision_cycle"
                        with self._state:
                            self._active = risk_action
                        try:
                            if action == "maintenance":
                                pass
                            elif action == "snapshot":
                                if not self._risk.failed:
                                    self._risk.check()
                                box["value"] = self._session.snapshot()
                                box["value"]["risk_head"] = self._risk.head
                                box["value"]["risk_evidence_complete"] = not self._risk.failed
                                if self._account is not None:
                                    self._account.check()
                                    box["value"]["account_head"] = self._account.head
                            else:
                                with self._clock.sample() as (now, _):

                                    def operation(action=action, args=args):
                                        self._clock.check_dispatch()
                                        if action == "decision_cycle":
                                            snapshots = args[0](self._clock())
                                            self._clock.check_dispatch()
                                            return self._session.decide(snapshots)
                                        return getattr(self._session, action)(*args)

                                    box["value"] = self._record(action, now, operation)
                                # Do not return success after the watchdog fenced this action.
                                if self._fenced.is_set():
                                    raise DispatchBlocked(
                                        "DISPATCHER_FENCED", outcome_may_exist=True
                                    )
                        except BaseException as exc:
                            self._fence(getattr(exc, "code", "ACTION_FAILED"))
                            box["error"] = exc
                        finally:
                            self._drain()
                            with self._state:
                                self._active = False
                            done.set()
                finally:
                    self._drain()
                    final_heads = self._account_heads() if account is not None else None
                    with self._clock.sample(safety=True):
                        self._session.close()
                    if account is not None and not account.failed and not self._risk.failed:
                        account.finish(final_heads)
        except BaseException as exc:
            self._boot_error = exc
            self._fence("WRITER_FAILED")
        finally:
            if self._supervision is not None:
                self._supervision.close()
            self._ready.set()

    def _request(self, action, args):
        if not self._requests.acquire(blocking=False):
            raise DispatchBlocked("CONCURRENT_DISPATCH")
        try:
            done, box = Event(), {}
            try:
                self._queue.put_nowait((action, args, done, box))
            except Full as exc:
                raise DispatchBlocked("WRITER_BUSY") from exc
            if not done.wait(self._timeout):
                self._fence("ACTION_TIMEOUT")
                raise DispatchBlocked("ACTION_TIMEOUT", outcome_may_exist=True)
            if "error" in box:
                raise box["error"]
            return box.get("value")
        finally:
            self._requests.release()

    def dispatch(self, action, *args):
        if action not in self.ACTIONS:
            raise DispatchBlocked("UNKNOWN_ACTION")
        if self._fenced.is_set() or self._closed or not self._watchdog.is_alive():
            raise DispatchBlocked("DISPATCHER_FENCED")
        return self._request(action, args)

    def decide(self, snapshot_factory):
        """Build trusted features for the owner's exact sample, then invoke the bound strategy."""
        if self._components.get("feature_policy") is not None:
            raise DispatchBlocked("CALLER_FEATURES_FORBIDDEN")
        if not callable(snapshot_factory):
            raise DispatchBlocked("INVALID_SNAPSHOT_FACTORY")
        if self._fenced.is_set() or self._closed or not self._watchdog.is_alive():
            raise DispatchBlocked("DISPATCHER_FENCED")
        return self._request("decision_cycle", (snapshot_factory,))

    def decide_captured(self):
        """Build features internally from the checked captured-observation prefix."""
        if self._components.get("feature_policy") is None:
            raise DispatchBlocked("CAPTURED_FEATURE_POLICY_REQUIRED")
        return self.dispatch("decide")

    def status(self):
        with self._state:
            return {
                "supervision_bound": self._supervision is not None,
                "intraday_bound": self._intraday is not None,
                "daily_loss_state": deepcopy(
                    getattr(getattr(self, "_session", None), "_daily_loss", None)
                ),
                "orb_execution_state": deepcopy(
                    getattr(getattr(self, "_session", None), "_orb_state", None)
                ),
                "intraday_outcome": None
                if self._intraday_outcome is None
                else {
                    **self._intraday_outcome,
                    "positions": dict(self._intraday_outcome["positions"]),
                    "pending_orders": list(self._intraday_outcome["pending_orders"]),
                },
                "operating_limits_bound": self._budget is not None,
                "operating_actions_started": self._budget.actions
                if self._budget is not None
                else None,
                "fenced": self._fenced.is_set(),
                "reason": self._reason,
                "active": self._active,
                "cancellation_confirmed": self._cancelled,
                "cancellation_elapsed_seconds": self._cancel_elapsed,
                "cancellation_within_budget": (self._cancelled and self._cancel_error is None)
                if self._budget is not None
                else None,
                "cancellation_error": self._cancel_error,
                "watchdog_alive": self._watchdog.is_alive(),
                "writer_alive": self._worker.is_alive(),
                "closed": self._closed,
                "risk_evidence_complete": hasattr(self, "_risk") and not self._risk.failed,
                "account_binding_qualified": self._account is not None and not self._account.failed,
                "account_head": self._account.head if self._account is not None else None,
            }

    def snapshot(self):
        if self._closed or not self._worker.is_alive():
            raise DispatchBlocked("WRITER_UNAVAILABLE")
        return self._request("snapshot", ())

    def close(self):
        self._closed = True
        self._fence("DISPATCHER_CLOSED")
        self._stop.set()
        self._watchdog.join(timeout=self._timeout)
        self._worker.join(timeout=self._timeout)
        return not self._worker.is_alive()
