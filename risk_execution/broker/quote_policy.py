"""Pure execution quote checks. Thresholds and source-clock choices are explicit inputs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from shared.versioning.content_hash import hash_json_stable

# Local arrival time standing in for an unknown book time. It proves nothing about when the
# exchange book changed, so only the ungoverned trial lane may use it, and never mixed.
TRIAL_RECEIPT_BASIS = "LOCAL_RECEIPT_TRIAL"
BOOK_TIME_BASES = frozenset({"SOURCE_BOOK_UPDATE", "SYNTHETIC_DECLARED", TRIAL_RECEIPT_BASIS})


def _aware(value: object) -> bool:
    return (
        isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None
    )


@dataclass(frozen=True)
class ExecutionQuotePolicy:
    version_id: str
    permitted_instruments: frozenset[str]
    permitted_venues: frozenset[str]
    allowed_book_time_bases: frozenset[str]
    max_receive_age: timedelta
    max_book_age: timedelta
    max_book_delivery_lag: timedelta
    max_ltp_age: timedelta

    def __post_init__(self) -> None:
        if not isinstance(self.version_id, str) or not self.version_id.strip():
            raise ValueError("quote policy version_id required")
        for name in ("permitted_instruments", "permitted_venues", "allowed_book_time_bases"):
            values = getattr(self, name)
            if (
                not isinstance(values, frozenset)
                or not values
                or any(not isinstance(value, str) or not value.strip() for value in values)
            ):
                raise ValueError(f"{name} must be a nonempty frozenset of strings")
        if not self.allowed_book_time_bases <= BOOK_TIME_BASES:
            raise ValueError("unknown book-time basis in quote policy")
        if self.trial_receipt_clock and len(self.allowed_book_time_bases) != 1:
            raise ValueError("the trial receipt basis cannot be mixed with another basis")
        for name in ("max_receive_age", "max_book_age", "max_book_delivery_lag", "max_ltp_age"):
            value = getattr(self, name)
            if not isinstance(value, timedelta) or value < timedelta(0):
                raise ValueError(f"{name} must be a nonnegative timedelta")

    @property
    def trial_receipt_clock(self) -> bool:
        return TRIAL_RECEIPT_BASIS in self.allowed_book_time_bases

    def payload(self) -> dict:
        values: dict[str, object] = {}
        for name, value in vars(self).items():
            if isinstance(value, frozenset):
                values[name] = sorted(value)
            elif isinstance(value, timedelta):
                values[name] = (value.days * 86400 + value.seconds) * 1000000 + value.microseconds
            else:
                values[name] = value
        return {"schema": "execution-quote-policy-v1", "regular_session_only": True, **values}

    def content_hash(self) -> str:
        return hash_json_stable(self.payload())


def execution_quote_problems(
    tick: Any,
    now: datetime | None,
    policy: ExecutionQuotePolicy | None,
) -> tuple[str, ...]:
    """Recompute admissibility; never trust a saved boolean. Malformed input fails closed."""
    if not isinstance(policy, ExecutionQuotePolicy):
        return ("QUOTE_POLICY_REQUIRED",)
    try:
        return _problems(tick, now, policy)
    except (AttributeError, TypeError, ValueError, ArithmeticError):
        return ("MALFORMED_EXECUTION_QUOTE",)


def _problems(tick: Any, now: datetime | None, policy: ExecutionQuotePolicy) -> tuple[str, ...]:
    issues = []
    if not _aware(now):
        return ("EXECUTION_TIME_REQUIRED",)
    assert isinstance(now, datetime)
    if tick.lane != "IN_EQUITIES" or tick.currency != "INR":
        issues.append("EXECUTION_LANE_OR_CURRENCY")
    if tick.instrument_id not in policy.permitted_instruments:
        issues.append("EXECUTION_INSTRUMENT_NOT_PERMITTED")
    if tick.venue not in policy.permitted_venues:
        issues.append("EXECUTION_VENUE_NOT_PERMITTED")
    if tick.provenance not in {"LIVE", "REPLAY", "SYNTHETIC"}:
        issues.append("EXECUTION_PROVENANCE_UNKNOWN")
    if tick.session != "REGULAR":
        issues.append("EXECUTION_SESSION_NOT_REGULAR")
    if not isinstance(tick.quality_problems, tuple) or tick.quality_problems:
        issues.append("QUOTE_QUALITY_REJECTED")
    for name in ("event_time", "available_time", "ingestion_time", "book_time"):
        if not _aware(getattr(tick, name)):
            issues.append(f"{name.upper()}_REQUIRED")
    if any(issue.endswith("_REQUIRED") for issue in issues):
        return tuple(issues)
    if not tick.event_time <= tick.available_time <= tick.ingestion_time <= now:
        issues.append("EXECUTION_TIMESTAMP_ORDER")
    if not tick.book_time <= tick.available_time:
        issues.append("BOOK_AFTER_RECEIVE")
    if tick.book_time_basis not in policy.allowed_book_time_bases:
        issues.append("BOOK_TIME_BASIS_NOT_PERMITTED")
    if tick.book_time_basis == "SYNTHETIC_DECLARED" and tick.provenance != "SYNTHETIC":
        issues.append("SYNTHETIC_BOOK_TIME_ON_NON_SYNTHETIC_QUOTE")
    if tick.book_time_basis == TRIAL_RECEIPT_BASIS and tick.book_time != tick.available_time:
        issues.append("TRIAL_BOOK_TIME_IS_NOT_RECEIPT")
    if now - tick.available_time > policy.max_receive_age:
        issues.append("RECEIVE_STALE")
    if now - tick.book_time > policy.max_book_age:
        issues.append("BOOK_STALE")
    if tick.available_time - tick.book_time > policy.max_book_delivery_lag:
        issues.append("BOOK_DELIVERY_LATE")
    if not isinstance(tick.ltp, Decimal) or not tick.ltp.is_finite() or tick.ltp <= 0:
        issues.append("LTP_INVALID")
    if not isinstance(tick.levels, tuple):
        return (*issues, "DEPTH_INVALID")
    bids: list[Decimal] = []
    asks: list[Decimal] = []
    for level in tick.levels:
        for side, prices in (("bid", bids), ("ask", asks)):
            quantity, price = getattr(level, side + "_qty"), getattr(level, side + "_price")
            if (
                isinstance(quantity, bool)
                or not isinstance(quantity, int)
                or quantity < 0
                or not isinstance(price, Decimal)
                or not price.is_finite()
                or price < 0
                or (quantity > 0 and price <= 0)
            ):
                issues.append("DEPTH_INVALID")
            elif quantity > 0:
                prices.append(price)
    if bids and asks and max(bids) > min(asks):
        issues.append("CROSSED_BOOK")
    if bids != sorted(bids, reverse=True) or asks != sorted(asks):
        issues.append("DEPTH_NOT_PRICE_ORDERED")
    return tuple(dict.fromkeys(issues))
