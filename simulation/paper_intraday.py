"""Explicit signed intraday session schedule; candidates confer no execution authority."""

from datetime import UTC, datetime
from functools import partial
from uuid import UUID
from zoneinfo import ZoneInfo

from domain.models.candidate_trade import CandidateTrade
from domain.models.enums import Action
from shared.versioning.content_hash import hash_json_stable
from shared.versioning.runtime_artifact import source_fingerprint
from simulation.paper_dispatch_clock import DispatchBlocked, _SampledClock

POLICY = "governed-paper-intraday-v1"
_FIELDS = ("opens_at", "entry_cutoff", "liquidate_at", "flat_by")
_TERMINAL = {"FILLED", "CANCELLED", "REJECTED"}


def intraday_policy(*, opens_at, entry_cutoff, liquidate_at, flat_by):
    times = (opens_at, entry_cutoff, liquidate_at, flat_by)
    if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in times):
        raise ValueError("explicit aware intraday times are required")
    times = tuple(t.astimezone(UTC) for t in times)
    if (
        not all(a < b for a, b in zip(times, times[1:], strict=False))
        or len({t.astimezone(ZoneInfo("Asia/Kolkata")).date() for t in times}) != 1
    ):
        raise ValueError("intraday times must strictly increase within one India-local date")
    return {
        "policy": POLICY,
        **{name: t.isoformat() for name, t in zip(_FIELDS, times, strict=True)},
        "implementation": source_fingerprint(intraday_policy),
    }


def validate_intraday_policy(value):
    if not isinstance(value, dict) or set(value) != {"policy", "implementation", *_FIELDS}:
        raise ValueError("invalid explicit intraday policy")
    try:
        actual = intraday_policy(**{name: datetime.fromisoformat(value[name]) for name in _FIELDS})
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid intraday policy times") from exc
    if actual != value:
        raise ValueError("intraday policy source or canonical representation differs")
    return actual


def deadline(policy, field):
    return datetime.fromisoformat(policy[field])


def require_intraday_clock(policy, clock):
    if policy is not None and "intraday" in policy:
        callback = getattr(clock, "order_check", None)
        if (
            type(clock) is not _SampledClock
            or not isinstance(callback, partial)
            or callback.func is not check_intraday_order
            or callback.args != (policy["intraday"],)
            or callback.keywords
        ):
            raise DispatchBlocked("INTRADAY_DISPATCH_CLOCK_REQUIRED")


def check_intraday_order(policy, now, request):
    if now < deadline(policy, "opens_at") or now >= deadline(policy, "flat_by"):
        raise DispatchBlocked("INTRADAY_ORDER_OUTSIDE_SESSION")
    if request.side is Action.BUY and now >= deadline(policy, "entry_cutoff"):
        raise DispatchBlocked("INTRADAY_ENTRY_CUTOFF")


def pending_rows(lifecycle):
    return [r for r in lifecycle["body"]["records"] if r["history"][-1]["to"] not in _TERMINAL]


def uncovered_positions(portfolio, lifecycle):
    sells = {}
    for row in pending_rows(lifecycle):
        request = row["request"]
        if request["side"] == "SELL":
            sells[request["instrument_id"]] = sells.get(request["instrument_id"], 0) + (
                request["quantity"] - sum(f["quantity"] for f in row["applied_fills"])
            )
    return {
        i: h["quantity"] - sells.get(i, 0)
        for i, h in portfolio["body"]["holdings"].items()
        if h["quantity"] > sells.get(i, 0)
    }


def intraday_candidates(
    policy,
    now,
    snapshots,
    universe,
    previous,
    strategy,
    portfolio,
    lifecycle,
    *,
    feature_policy=None,
    execution_state=None,
):
    """Only size hints: risk and sizing still derive every approved executable share."""
    if policy is None:
        return tuple(strategy.generate_candidate_trades(list(snapshots), universe, previous))
    if now >= deadline(policy, "flat_by"):
        raise DispatchBlocked("INTRADAY_SESSION_ENDED")
    trigger = (execution_state or {}).get("trigger")
    if getattr(feature_policy, "execution", False) and execution_state is None:
        raise DispatchBlocked("ORB_EXECUTION_CONTEXT_REQUIRED")
    liquidating = now >= deadline(policy, "liquidate_at") or trigger is not None
    if liquidating:
        remaining = uncovered_positions(portfolio, lifecycle)
        return tuple(
            CandidateTrade(
                s.instrument_id,
                now,
                Action.SELL,
                1.0,
                ("Governed ORB " + trigger["kind"] + ": risk/sizing required.")
                if trigger
                else (
                    "Signed intraday liquidation policy: target allocation zero; "
                    "risk/sizing required."
                ),
                s.snapshot_id,
                strategy.strategy_version_id,
                size_hint=0.0,
                candidate_id=str(
                    UUID(
                        hash_json_stable(
                            [
                                POLICY,
                                policy,
                                s.snapshot_id,
                                strategy.strategy_version_id,
                                remaining[s.instrument_id],
                                *([trigger] if trigger is not None else []),
                            ]
                        )[:32]
                    )
                ),
            )
            for s in snapshots
            if s.instrument_id in remaining
        )
    candidates = tuple(strategy.generate_candidate_trades(list(snapshots), universe, previous))
    qualify = getattr(feature_policy, "qualify_candidates", None)
    if qualify is not None:
        candidates = qualify(candidates, snapshots, lifecycle)
    if deadline(policy, "opens_at") <= now < deadline(policy, "entry_cutoff"):
        return candidates
    from dataclasses import replace

    return tuple(
        replace(
            c,
            action=Action.HOLD,
            size_hint=None,
            rationale="Signed intraday entry cutoff: no new BUY; " + c.rationale,
            candidate_id=str(UUID(hash_json_stable([POLICY, policy, c.candidate_id, "HOLD"])[:32])),
        )
        if c.action is Action.BUY
        else c
        for c in candidates
    )


def closeout_outcome(policy, now, portfolio, lifecycle):
    if now < deadline(policy, "flat_by"):
        raise ValueError("flat deadline has not been observed")
    positions = {
        i: h["quantity"] for i, h in portfolio["body"]["holdings"].items() if h["quantity"]
    }
    pending = [r["request"]["idempotency_key"] for r in pending_rows(lifecycle)]
    return {
        "policy": POLICY,
        "flat_by": policy["flat_by"],
        "observed_at": now.isoformat(),
        "positions": positions,
        "pending_orders": pending,
        "flat_confirmed": not positions and not pending,
        "operating_qualification": False,
    }
