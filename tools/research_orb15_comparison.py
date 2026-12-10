"""Offline canonical-input comparison. Research accounting only; no provider or broker API."""

import argparse
import hashlib
import json
from datetime import datetime
from decimal import Decimal, DecimalException
from pathlib import Path

from data.features.universe import make_permitted_universe
from data.live.quote import CandleObservation, DepthLevel, QuoteObservation
from domain.models.market_data import MarketData
from domain.models.research_artifacts import SplitSpec
from markets.lane import DataProvenance, MarketLane, SessionPhase
from research.contamination.point_in_time import (
    AvailabilityBasis,
    AvailabilityLedger,
    VersionedObservation,
)
from research.experiments.store import write_run
from research.harness.config import EvaluationPeriod, OrderRejectionPolicy, ResearchConfig
from research.harness.failures import ResearchRunFailure
from research.harness.intraday import IntradayPolicy
from research.harness.jsonio import dumps, jsonable
from research.harness.runner import ResearchHarness
from research.intraday_screen import ScreenPlan
from research.orb15 import VERSION, Orb15Spec
from research.orb15_evaluation import run_orb15_comparison
from shared.costs import TradeType
from shared.versioning.content_hash import hash_json_stable

INPUT_SCHEMA = "orb15-comparison-input-v1"


def _date(value):
    return datetime.fromisoformat(value)


def _price(value):
    if isinstance(value, bool):
        raise ValueError("price cannot be boolean")
    return float(value)


def _quantity(value):
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("quantity requires a canonical integer")
    return value


def _decimals(values, names):
    for name in names:
        if not isinstance(values[name], str):
            raise ValueError(f"{name} requires an explicit decimal string")
        values[name] = Decimal(values[name])


def parse_input(payload):
    if set(payload) != {"schema", "run_config", "observations", "quotes", "universe_schedule"}:
        raise ValueError("unexpected or missing canonical input sections")
    if payload["schema"] != INPUT_SCHEMA:
        raise ValueError("unsupported comparison input schema")
    cfg = dict(payload["run_config"])
    cfg["split"] = SplitSpec(**{k: _date(v) for k, v in cfg["split"].items()})
    cfg["trade_type"] = TradeType(cfg["trade_type"])
    cfg["evaluation_period"] = EvaluationPeriod(cfg["evaluation_period"])
    if "order_rejection_policy" in cfg:
        cfg["order_rejection_policy"] = OrderRejectionPolicy(cfg["order_rejection_policy"])
    if cfg.get("strategy_configured_through") is not None:
        cfg["strategy_configured_through"] = _date(cfg["strategy_configured_through"])
    policy = dict(cfg["intraday"])
    for key in ("session_open", "entry_cutoff", "square_off", "flat_deadline"):
        policy[key] = _date(policy[key])
    _decimals(
        policy,
        ("tick_size", "stop_fraction", "target_multiple", "participation_fraction", "slippage_bps"),
    )
    spec = dict(policy["orb15"])
    if spec.pop("version") != VERSION:
        raise ValueError("input must pin the base ORB-15 strategy contract")
    spec["last_signal_close"] = _date(spec["last_signal_close"])
    plan = dict(spec["plan"])
    _decimals(
        plan,
        (
            "capital",
            "position_fraction",
            "cash_reserve",
            "modelled_loss_budget",
            "target_multiple",
            "sizing_slippage_bps",
            "tick_size",
        ),
    )
    if any(not isinstance(x, str) for x in plan["scenario_slippage_bps"]):
        raise ValueError("scenario slippage requires decimal strings")
    plan["scenario_slippage_bps"] = tuple(Decimal(x) for x in plan["scenario_slippage_bps"])
    spec["plan"] = ScreenPlan(**plan)
    policy["orb15"] = Orb15Spec(**spec)
    cfg["intraday"] = IntradayPolicy(**policy)
    config = ResearchConfig(**cfg)
    rows = []
    for item in payload["observations"]:
        m = dict(item["market_data"])
        for k in ("timestamp", "ingestion_time"):
            m[k] = _date(m[k])
        for k in ("open", "high", "low", "close"):
            m[k] = _price(m[k])
        rows.append(
            VersionedObservation(
                MarketData(**m),
                revision=item["revision"],
                available_at=_date(item["available_at"])
                if item["available_at"] is not None
                else None,
                basis=AvailabilityBasis(item["basis"]),
                note=item.get("note"),
            )
        )
    quotes = []
    for item in payload["quotes"]:
        q = dict(item)
        for k in ("event_time", "available_time", "ingestion_time", "book_time"):
            if q.get(k) is not None:
                q[k] = _date(q[k])
        q["lane"], q["session"] = MarketLane(q["lane"]), SessionPhase(q["session"])
        q["provenance"] = DataProvenance(q["provenance"])
        for k in ("ltp", "prev_close", "avg_traded_price", "total_buy_qty", "total_sell_qty"):
            if q.get(k) is not None:
                if isinstance(q[k], bool):
                    raise ValueError("quote price/quantity cannot be boolean")
                q[k] = _price(q[k])
        for k in ("ltq", "volume", "open_interest"):
            if q.get(k) is not None:
                q[k] = _quantity(q[k])
        q["depth"] = tuple(
            DepthLevel(
                bid_qty=_quantity(d["bid_qty"]),
                bid_price=_price(d["bid_price"]),
                ask_qty=_quantity(d["ask_qty"]),
                ask_price=_price(d["ask_price"]),
            )
            for d in q.get("depth", ())
        )
        candles = []
        for raw in q.get("candles", ()):
            c = dict(raw)
            c["ts"] = _date(c["ts"]) if c.get("ts") is not None else None
            for k in ("open", "high", "low", "close"):
                c[k] = _price(c[k])
            c["volume"] = _quantity(c["volume"])
            candles.append(CandleObservation(**c))
        q["candles"] = tuple(candles)
        q["source_limitations"] = tuple(q.get("source_limitations", ()))
        quotes.append(QuoteObservation(**q))
    universes = [
        make_permitted_universe(x["instrument_ids"], _date(x["effective_from"]))
        for x in payload["universe_schedule"]
    ]
    return config, AvailabilityLedger(rows), quotes, universes


def evaluate(payload):
    config, ledger, quotes, universes = parse_input(payload)
    harness = ResearchHarness(availability=ledger, execution_quotes=quotes)
    return run_orb15_comparison(
        harness, config, [o.market_data for o in ledger.observations], universes
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new private artifact directory")
    args = parser.parse_args()
    try:
        args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("output already exists; no report or history overwritten")
    raw = b""
    try:
        raw = args.input.read_bytes()
        result = evaluate(json.loads(raw))
        for run in result.runs.values():
            write_run(run, args.out)
        report = dict(result.report)
        report["comparison_report_hash"] = report.pop("report_hash")
        exit_code = 0 if report["paired_status"] == "COMPLETE" else 2
    except (
        ResearchRunFailure,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        OSError,
        DecimalException,
        OverflowError,
    ) as error:
        report = {
            "schema": "orb15-paired-session-comparison-v1",
            "paired_status": "FAILED",
            "failure_type": type(error).__name__,
            "reason": str(error),
            "data_qualification": "NOT_ESTABLISHED",
            "execution_authorized": False,
            "profitability_established": False,
            "operating_qualification": False,
            "statistical_significance": "NOT_ASSESSED",
        }
        exit_code = 2
    report.update(mode="RESEARCH_ACCOUNTING_ONLY", input_sha256=hashlib.sha256(raw).hexdigest())
    report["report_hash"] = hash_json_stable(jsonable(report))
    with (args.out / "comparison.json").open("x") as handle:
        handle.write(dumps(report))
    print(f"{report['paired_status']}: research report written; no paper execution authorized")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
