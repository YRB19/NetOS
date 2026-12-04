"""Offline, advisory ORB-15 feasibility screen. No provider or execution access.

Run with the checkout Python: python -m tools.research_intraday_candidate --help.
An explicitly supplied canonical JSON input is still UNVERIFIED_INPUT_FEASIBILITY;
neither declared timestamps nor labels certify data rights, price quality or profitability.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from domain.models.market_data import MarketData
from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    VersionedObservation,
)
from research.harness.failures import ResearchRunFailure
from research.harness.jsonio import dumps
from research.intraday_screen import ScreenPlan, screen_session
from shared.costs.calculator import CostModel


def synthetic_input() -> dict:
    start = datetime(2026, 12, 4, 3, 45, tzinfo=UTC)
    rows = []
    for index in range(16):
        timestamp = start + timedelta(minutes=index)
        close = 101.0 if index == 15 else 100.0
        bar = MarketData(
            "SYNTHETIC_ONLY",
            timestamp,
            100.0,
            max(close, 100.5),
            99.5,
            close,
            10000,
            "synthetic",
            timestamp + timedelta(minutes=1),
            "synthetic-orb15-v1",
        )
        rows.append(
            {
                "market_data": asdict(bar),
                "revision": 0,
                "available_at": timestamp + timedelta(minutes=1),
                "basis": "SYNTHETIC_DECLARED",
                "note": "manufactured fixture",
            }
        )
    return json.loads(
        dumps(
            {
                "schema": "orb15-screen-input-v1",
                "instrument_id": "SYNTHETIC_ONLY",
                "source": "synthetic",
                "session_open": start,
                "last_signal_close": start + timedelta(minutes=16),
                "as_of": start + timedelta(minutes=16, seconds=2),
                "plan": {
                    "capital": "10000",
                    "position_fraction": "0.5",
                    "cash_reserve": "200",
                    "modelled_loss_budget": "100",
                    "target_multiple": "2",
                    "sizing_slippage_bps": "10",
                    "scenario_slippage_bps": ["0", "5", "10", "25"],
                    "tick_size": "0.05",
                    "delivery_lag_seconds": 2,
                    "cost_schedule_version": "india-equity-v2-2026-03-verified",
                },
                "observations": rows,
            }
        )
    )


def evaluate(payload: dict) -> dict:
    if payload["schema"] != "orb15-screen-input-v1":
        raise ValueError("unsupported input schema")
    raw_plan = dict(payload["plan"])
    for key in (
        "capital",
        "position_fraction",
        "cash_reserve",
        "modelled_loss_budget",
        "target_multiple",
        "sizing_slippage_bps",
        "tick_size",
    ):
        if not isinstance(raw_plan[key], str):
            raise ValueError(f"{key} must be a decimal string")
        raw_plan[key] = Decimal(raw_plan[key])
    raw_plan["scenario_slippage_bps"] = tuple(Decimal(x) for x in raw_plan["scenario_slippage_bps"])
    plan = ScreenPlan(**raw_plan)
    rows = []
    for item in payload["observations"]:
        raw_bar = dict(item["market_data"])
        for key in ("timestamp", "ingestion_time"):
            raw_bar[key] = datetime.fromisoformat(raw_bar[key])
        for key in ("open", "high", "low", "close"):
            # Canonical JSON encoder emits float values as exact repr strings.
            if isinstance(raw_bar[key], str):
                raw_bar[key] = float(raw_bar[key])
        rows.append(
            VersionedObservation(
                MarketData(**raw_bar),
                revision=item["revision"],
                available_at=(
                    datetime.fromisoformat(item["available_at"])
                    if item["available_at"] is not None
                    else None
                ),
                basis=AvailabilityBasis(item["basis"]),
                note=item.get("note"),
            )
        )
    return screen_session(
        AvailabilityLedger(rows),
        instrument_id=payload["instrument_id"],
        source=payload["source"],
        session_open=datetime.fromisoformat(payload["session_open"]),
        last_signal_close=datetime.fromisoformat(payload["last_signal_close"]),
        as_of=datetime.fromisoformat(payload["as_of"]),
        plan=plan,
        costs=CostModel(),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path, help="explicit local canonical JSON, no credentials")
    group.add_argument("--synthetic-demo", action="store_true")
    parser.add_argument("--out", type=Path, required=True, help="new report path; never overwrites")
    args = parser.parse_args()
    raw = b""
    try:
        raw = dumps(synthetic_input()).encode() if args.synthetic_demo else args.input.read_bytes()
        result = evaluate(json.loads(raw))
        if args.synthetic_demo:
            result["evidence_class"] = "SYNTHETIC_ENGINEERING"
        exit_code = 0 if result["status"] in {"CANDIDATE", "NO_SIGNAL", "UNAFFORDABLE"} else 2
    except (ValueError, TypeError, KeyError, OSError, ResearchRunFailure) as error:
        result = {
            "schema": "orb15-feasibility-v1",
            "status": "FAILED",
            "reason": str(error),
            "research_only": True,
            "execution_authorized": False,
            "profitability_established": False,
            "backtest_performed": False,
            "evidence_class": "UNVERIFIED_INPUT_FEASIBILITY",
        }
        exit_code = 2
    root = Path(__file__).resolve().parents[1]
    paths = (
        "research/intraday_screen.py",
        "tools/research_intraday_candidate.py",
        "research/contamination/point_in_time.py",
        "shared/costs/calculator.py",
        "shared/costs/schedule.py",
    )
    result["provenance"] = {
        "input_sha256": hashlib.sha256(raw).hexdigest() if raw else None,
        "sources_sha256": {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths},
    }
    # A successful advisory report conveys no permission. Existing evidence is immutable.
    with args.out.open("x", encoding="utf-8") as handle:
        handle.write(dumps(result))
    print(f"{result['status']}: {args.out}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
