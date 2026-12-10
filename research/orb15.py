"""Explicit offline ORB-15 candidate contract; no broker or authority handle."""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from decimal import ROUND_FLOOR, Decimal
from uuid import NAMESPACE_URL, uuid5

from domain.models.enums import Action
from domain.models.trade import CandidateTrade
from research.harness.jsonio import jsonable
from research.intraday_screen import MINUTE, ScreenPlan, screen_session
from shared.costs import CostModel
from shared.versioning.content_hash import hash_json_stable

VERSION = "orb15-range-low-actual-entry-v1"


def floor_tick(price, tick):
    return (price / tick).to_integral_value(rounding=ROUND_FLOOR) * tick


@dataclass(frozen=True)
class Orb15Spec:
    contract_version = VERSION
    signal_rationale = "ORB-15 first completed close above frozen opening range"

    instrument_id: str
    source: str
    last_signal_close: datetime
    plan: ScreenPlan

    def errors(self, session_open):
        errors = []
        if not isinstance(self.plan, ScreenPlan):
            return ["ORB-15 requires an explicit ScreenPlan"]
        if not all(isinstance(x, str) and x.strip() for x in (self.instrument_id, self.source)):
            errors.append("ORB-15 requires explicit instrument and source")
        t = self.last_signal_close
        if not isinstance(t, datetime) or t.utcoffset() != timedelta(0):
            return errors + ["ORB-15 last signal close must be UTC-aware"]
        if any(x.second or x.microsecond for x in (session_open, t)):
            errors.append("ORB-15 requires minute-aligned bar boundaries")
        if not session_open + 16 * MINUTE <= t < session_open + timedelta(hours=6):
            errors.append("ORB-15 signal window must include minute 16 and end within six hours")
        return errors

    def payload(self):
        return {"version": self.contract_version, **asdict(self)}

    def clocks(self, session_open):
        t = session_open + MINUTE
        while t <= self.last_signal_close:
            yield t + timedelta(seconds=self.plan.delivery_lag_seconds)
            t += MINUTE

    def screen(self, ledger, session_open, t, costs):
        return screen_session(
            ledger,
            instrument_id=self.instrument_id,
            source=self.source,
            session_open=session_open,
            last_signal_close=self.last_signal_close,
            as_of=t,
            plan=self.plan,
            costs=costs,
        )

    def strategy_version(self, session_open):
        digest = hash_json_stable(jsonable({"spec": self.payload(), "open": session_open}))
        return str(uuid5(NAMESPACE_URL, self.contract_version + ":" + digest))

    def candidate(self, snapshot, session_open, screen):
        signal = screen.get("signal")
        if (
            screen["status"] != "CANDIDATE"
            or signal is None
            or signal["decision_at"] != snapshot.decision_timestamp
        ):
            return None
        version = self.strategy_version(session_open)
        return CandidateTrade(
            self.instrument_id,
            snapshot.decision_timestamp,
            Action.BUY,
            1.0,
            self.signal_rationale,
            snapshot.snapshot_id,
            version,
            size_hint=float(self.plan.position_fraction),
            candidate_id=str(
                uuid5(NAMESPACE_URL, version + ":" + screen["consumed_prefix_sha256"])
            ),
        )

    def bracket(self, average, signal):
        stop = floor_tick(signal["range_low"], self.plan.tick_size)
        target = floor_tick(
            average + self.plan.target_multiple * (average - stop), self.plan.tick_size
        )
        if not Decimal(0) < stop < average < target:
            raise ValueError("ORB-15 actual-entry range-low bracket is invalid")
        return stop, target


class Orb15Strategy:
    """Research candidate producer. Execution independently checks its frozen prefix."""

    def __init__(self, ledger, spec: Orb15Spec, *, session_open, costs=None):
        self.ledger, self.spec, self.session_open = ledger, spec, session_open
        self.costs = costs if costs is not None else CostModel()
        self.strategy_version_id = spec.strategy_version(session_open)

    def generate_candidate_trades(self, snapshots, current, previous):
        for snapshot in snapshots:
            if snapshot.instrument_id == self.spec.instrument_id:
                screen = self.spec.screen(
                    self.ledger, self.session_open, snapshot.decision_timestamp, self.costs
                )
                candidate = self.spec.candidate(snapshot, self.session_open, screen)
                return [candidate] if candidate is not None else []
        return []


class FirstPostRangeSpec(Orb15Spec):
    """Declared same-session benchmark; all execution/risk constraints are unchanged."""

    contract_version = "first-post-range-close-baseline-v1"
    signal_rationale = "Fixed first completed post-range close baseline"

    def payload(self):
        return {**super().payload(), "entry_rule": "FIRST_POST_RANGE_CLOSE"}

    def screen(self, ledger, session_open, t, costs):
        return screen_session(
            ledger,
            instrument_id=self.instrument_id,
            source=self.source,
            session_open=session_open,
            last_signal_close=self.last_signal_close,
            as_of=t,
            plan=self.plan,
            costs=costs,
            entry_rule="FIRST_POST_RANGE_CLOSE",
        )


class CashBaseline:
    strategy_version_id = str(uuid5(NAMESPACE_URL, "intraday-cash-baseline-v1"))

    def generate_candidate_trades(self, snapshots, current, previous):
        return []
