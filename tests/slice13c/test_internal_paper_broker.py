import subprocess
import sys
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path

from data.live.feed_contract import FeedFrame
from data.live.upstox_v3 import InstrumentRef, UpstoxV3Mapper
from domain.models.enums import Action, FillType, OrderState
from domain.models.order_request import OrderRequest, OrderType
from markets.cost_registry import UsNeutralCostModel, neutral_cost_model
from markets.lane import DataProvenance, MarketLane, SessionPhase
from risk_execution.broker.adapters.paper_internal import (
    INDICATIVE_PAPER_ASSUMPTIONS_V1 as DEFAULTS,
)
from risk_execution.broker.adapters.paper_internal import (
    BookLevel,
    InternalPaperBroker,
    InternalPaperConfig,
    MarketTick,
    PaperAssumptions,
    verify_ledger_from_fills,
)
from risk_execution.broker.interface import BrokerOperationNotSupported
from risk_execution.broker.quote_policy import ExecutionQuotePolicy
from shared.costs.models import TradeType
from simulation.multi_market.paper_feed import LaneMismatch, quote_to_tick
from tests.slice13b import pb
from tests.slice13b.test_upstox_mapper import KEY, LTT_MS, RECV

T0 = datetime(2026, 11, 16, 5, 0, 0, tzinfo=UTC)
A = "RELIANCE"
A0 = PaperAssumptions(
    "t-assump", D("1"), D("0"), D("1"), None
)  # zero slippage, full participation: easy arithmetic
TEST_QUOTE_POLICY = ExecutionQuotePolicy(
    "synthetic-execution-quotes-v1",
    frozenset({A, "TCS"}),
    frozenset({"NSE", "XTST"}),
    frozenset({"SYNTHETIC_DECLARED", "SOURCE_BOOK_UPDATE"}),
    timedelta(seconds=30),
    timedelta(seconds=30),
    timedelta(seconds=30),
    timedelta(seconds=30),
)


class FixturePaperBroker(InternalPaperBroker):
    """TEST ONLY: inject the fixture's processing time; production has no time default."""

    def on_tick(self, quote, *, now=None):
        processing_time = (
            now
            if now is not None
            else max(quote.available_time, quote.ingestion_time or quote.available_time)
        )
        return super().on_tick(quote, now=processing_time)


def at(s):
    return T0 + timedelta(seconds=s)


def lv(bq, bp, aq, ap):
    return BookLevel(bq, D(str(bp)), aq, D(str(ap)))


def tick(s, levels, inst=A, ccy="INR", ltp="100", prov="SYNTHETIC"):
    return MarketTick(
        inst,
        ccy,
        at(s) - timedelta(milliseconds=5),
        at(s),
        D(ltp),
        tuple(levels),
        prov,
        f"t{s}",
        venue="NSE",
        lane="IN_EQUITIES",
        session="REGULAR",
        ingestion_time=at(s),
        book_time=at(s) - timedelta(milliseconds=5),
        book_time_basis=("SYNTHETIC_DECLARED" if prov == "SYNTHETIC" else "SOURCE_BOOK_UPDATE"),
    )


def req(key, side=Action.BUY, qty=10.0, inst=A):
    return OrderRequest(inst, side, qty, OrderType.MARKET, "risk_1", idempotency_key=key)


def broker(assump=A0, cash="1000000", cost=None, **kw):
    kw.setdefault("quote_policy", TEST_QUOTE_POLICY)
    b = FixturePaperBroker(
        InternalPaperConfig("paper", D(cash), assump, **kw),
        cost or neutral_cost_model(MarketLane.IN_EQUITIES),
    )
    s = b.authenticate()
    b.set_simulated_time(T0)
    return b, s


class Latency(unittest.TestCase):
    def test_tick_before_latency_is_not_used(self):
        b, s = broker()
        st = b.place_order(s, req("k1"))
        self.assertEqual(b.on_tick(tick(0.5, [lv(1, 99, 100, 100)])), ())
        self.assertEqual(b.get_order_status(s, st.broker_order_id).state, OrderState.ACKNOWLEDGED)
        reps = b.on_tick(tick(1, [lv(1, 99, 100, 100)]))
        self.assertEqual(len(reps), 1)
        self.assertEqual(reps[0].fill.timestamp, at(1))

    def test_tick_at_submission_time_never_fills_even_with_zero_latency(self):
        b, s = broker(replace(A0, latency_seconds=D(0)))
        b.place_order(s, req("k1"))
        self.assertEqual(b.on_tick(tick(0, [lv(1, 99, 100, 100)])), ())
        self.assertEqual(len(b.on_tick(tick(0.1, [lv(1, 99, 100, 100)]))), 1)


class PricingAndLiquidity(unittest.TestCase):
    def test_buy_walks_asks_with_participation_and_adverse_slippage(self):
        a = PaperAssumptions("t", D("0"), D("2"), D("0.5"), None)
        b, s = broker(a)
        b.place_order(s, req("k1", qty=12.0))
        rep = b.on_tick(
            tick(1, [lv(10, 99.9, 10, 100.00), lv(10, 99.8, 20, 100.10), lv(10, 99.7, 50, 100.20)])
        )[0]
        r = b.paper_fills[0]
        self.assertEqual(r.levels_consumed, ((D("100.00"), 5), (D("100.10"), 7)))
        self.assertEqual(r.book_vwap, D("100.0583"))
        self.assertEqual(
            r.fill_price, D("100.08")
        )  # 100.058333*(1.0002)=100.07834 -> ceil to paisa
        self.assertEqual(rep.fill.fill_type, FillType.FULL)

    def test_sell_walks_bids_and_rounds_down(self):
        a = PaperAssumptions("t", D("0"), D("2"), D("1"), None)
        b, s = broker(a)
        b.place_order(s, req("buy", qty=10.0))
        b.on_tick(tick(1, [lv(10, 99, 10, 100)]))
        b.place_order(s, req("sell", Action.SELL, 10.0))
        b.on_tick(tick(2, [lv(4, 100.00, 10, 101), lv(6, 99.90, 10, 101.1)]))
        r = b.paper_fills[-1]
        self.assertEqual(r.side, "SELL")
        self.assertEqual(r.levels_consumed, ((D("100.00"), 4), (D("99.90"), 6)))
        self.assertEqual(
            r.fill_price, D("99.92")
        )  # vwap 99.94 * 0.9998 = 99.920012 -> floor to paisa

    def test_liquidity_is_shared_between_orders_on_one_tick(self):
        b, s = broker()
        b.place_order(s, req("k1", qty=8.0))
        b.place_order(s, req("k2", qty=8.0))
        reps = b.on_tick(tick(1, [lv(1, 99, 10, 100)]))
        self.assertEqual([r.fill.quantity for r in reps], [8.0, 2.0])
        self.assertEqual(reps[1].fill.fill_type, FillType.PARTIAL)

    def test_partial_then_full_over_two_ticks(self):
        b, s = broker()
        st = b.place_order(s, req("k1", qty=10.0))
        b.on_tick(tick(1, [lv(1, 99, 4, 100)]))
        self.assertEqual(
            b.get_order_status(s, st.broker_order_id).state, OrderState.PARTIALLY_FILLED
        )
        b.on_tick(tick(2, [lv(1, 99, 20, 100.5)]))
        self.assertEqual(b.get_order_status(s, st.broker_order_id).state, OrderState.FILLED)
        self.assertEqual([r.quantity for r in b.paper_fills], [4, 6])

    def test_empty_levels_skipped_and_no_liquidity_means_no_fill(self):
        b, s = broker()
        b.place_order(s, req("k1"))
        self.assertEqual(b.on_tick(tick(1, [lv(0, 0, 0, 0), lv(5, 99, 0, 100)])), ())
        self.assertEqual(b.paper_fills, [])

    def test_ltp_fallback_only_when_explicitly_enabled(self):
        b, s = broker()
        b.place_order(s, req("k1"))
        self.assertEqual(b.on_tick(tick(1, [], ltp="100")), ())
        b2, s2 = broker(replace(A0, allow_ltp_fallback=True))
        b2.place_order(s2, req("k1"))
        self.assertEqual(len(b2.on_tick(tick(1, [], ltp="100"))), 1)

    def test_other_instruments_untouched(self):
        b, s = broker()
        b.place_order(s, req("k1"))
        self.assertEqual(b.on_tick(tick(1, [lv(1, 99, 100, 100)], inst="TCS")), ())


class RejectionsAndExpiry(unittest.TestCase):
    def test_insufficient_cash_rejects(self):
        b, s = broker(cash="500")
        st = b.place_order(s, req("k1", qty=10.0))
        b.on_tick(tick(1, [lv(1, 99, 100, 100)]))
        self.assertEqual(b.get_order_status(s, st.broker_order_id).state, OrderState.REJECTED)
        self.assertEqual(b.ledger_snapshot()["cash"], D("500"))

    def test_sell_without_position_rejects(self):
        b, s = broker()
        st = b.place_order(s, req("k1", Action.SELL))
        b.on_tick(tick(1, [lv(100, 100, 1, 101)]))
        self.assertEqual(b.get_order_status(s, st.broker_order_id).state, OrderState.REJECTED)

    def test_ttl_rejects_unfilled_and_cancels_remainder(self):
        a = replace(A0, order_ttl_seconds=D("10"))
        b, s = broker(a)
        un = b.place_order(s, req("k1", qty=5.0))
        pa = b.place_order(s, req("k2", qty=50.0))
        b.on_tick(
            tick(1, [lv(1, 99, 3, 100)])
        )  # k1 gets 3 (partial), k2 gets nothing left -> both resting
        b.on_tick(tick(12, [lv(1, 99, 100, 100)]))
        self.assertEqual(b.get_order_status(s, un.broker_order_id).state, OrderState.CANCELLED)
        self.assertEqual(b.get_order_status(s, pa.broker_order_id).state, OrderState.REJECTED)

    def test_limit_orders_rejected(self):
        b, s = broker()
        r = OrderRequest(
            A, Action.BUY, 1.0, OrderType.LIMIT, "risk_1", limit_price=100.0, idempotency_key="kl"
        )
        self.assertEqual(b.place_order(s, r).state, OrderState.REJECTED)

    def test_duplicate_submission_is_idempotent(self):
        b, s = broker()
        b.place_order(s, req("dup"))
        b.place_order(s, req("dup"))
        b.on_tick(tick(1, [lv(1, 99, 100, 100)]))
        self.assertEqual(len(b.paper_fills), 1)

    def test_time_cannot_move_backwards(self):
        b, s = broker()
        b.on_tick(tick(5, []))
        with self.assertRaises(ValueError):
            b.on_tick(tick(4, []))

    def test_bar_open_engine_unreachable(self):
        b, _ = broker()
        with self.assertRaises(BrokerOperationNotSupported):
            b.advance(at(1), {A: D(1)})


class LedgerAndCosts(unittest.TestCase):
    def trade(self, b, s):
        b.place_order(s, req("b1", qty=20.0))
        b.on_tick(tick(1, [lv(1, 99, 12, 100.0), lv(1, 98, 30, 100.4)]))
        b.place_order(s, req("s1", Action.SELL, 15.0))
        b.on_tick(tick(3, [lv(30, 101.0, 1, 102)]))

    def test_ledger_reconciles_independently_from_fill_records(self):
        b, s = broker(DEFAULTS)
        self.trade(b, s)
        self.assertEqual(b.verify_ledger(), [])
        snap = b.ledger_snapshot()
        self.assertEqual(snap["positions"], {A: 5})
        self.assertEqual([f.side for f in b.paper_fills], ["BUY", "SELL"])

    def test_cash_delta_is_turnover_plus_neutral_costs(self):
        b, s = broker(DEFAULTS)
        self.trade(b, s)
        exp = D("1000000")
        for f in b.paper_fills:
            t = D(f.quantity) * f.fill_price
            exp += (t - f.cost.total_cost) if f.side == "SELL" else -(t + f.cost.total_cost)
        self.assertEqual(b.ledger_snapshot()["cash"], exp)
        self.assertTrue(
            all(
                f.cost.currency == "INR" and f.cost.component_total() == f.cost.total_cost
                for f in b.paper_fills
            )
        )

    def test_tampered_ledger_is_detected(self):
        b, s = broker(DEFAULTS)
        self.trade(b, s)
        snap = b.ledger_snapshot()
        snap["cash"] += 1
        self.assertTrue(verify_ledger_from_fills(D("1000000"), b.paper_fills, snap))
        b._cash += D("0.01")  # noqa: SLF001
        self.assertTrue(b.verify_ledger())

    def test_broker_report_charges_equal_neutral_cost(self):
        b, s = broker(DEFAULTS)
        b.place_order(s, req("b1"))
        rep = b.on_tick(tick(2, [lv(1, 99, 100, 100)]))[0]
        self.assertEqual(rep.charges.total_cost, b.paper_fills[0].cost.total_cost)

    def test_trade_type_is_configurable_and_changes_costs(self):
        d, s1 = broker(DEFAULTS)
        i, s2 = broker(DEFAULTS, trade_type=TradeType.INTRADAY)
        for br, ss in ((d, s1), (i, s2)):
            br.place_order(ss, req("b1", qty=100.0))
            br.on_tick(tick(2, [lv(1, 99, 1000, 100)]))
        self.assertNotEqual(d.paper_fills[0].cost.total_cost, i.paper_fills[0].cost.total_cost)

    def test_deterministic(self):
        runs = []
        for _ in range(2):
            b, s = broker(DEFAULTS)
            self.trade(b, s)
            runs.append(
                [(f.fill_id, f.fill_price, f.quantity, f.cost.total_cost) for f in b.paper_fills]
            )
        self.assertEqual(runs[0], runs[1])


class ConfigAndIsolation(unittest.TestCase):
    def test_assumptions_are_required_and_validated(self):
        with self.assertRaises(TypeError):
            InternalPaperConfig("x", D(1))  # noqa
        for bad in (
            replace(A0, max_participation=D(0)),
            replace(A0, max_participation=D(2)),
            replace(A0, latency_seconds=D(-1)),
            replace(A0, extra_slippage_bps=D(-1)),
            replace(A0, order_ttl_seconds=D(0)),
        ):
            with self.assertRaises(ValueError):
                InternalPaperBroker(
                    InternalPaperConfig("x", D(1000), bad),
                    neutral_cost_model(MarketLane.IN_EQUITIES),
                )
        with self.assertRaises(ValueError):
            InternalPaperBroker(
                InternalPaperConfig("x", D(0), A0), neutral_cost_model(MarketLane.IN_EQUITIES)
            )

    def test_indicative_assumptions_are_labelled_uncalibrated(self):
        self.assertFalse(DEFAULTS.calibrated)
        self.assertIn("uncalibrated", DEFAULTS.version_id)
        b, _ = broker(DEFAULTS)
        p = b.assumptions_payload()
        self.assertEqual((p["currency"], p["adapter_version"]), ("INR", "internal-paper-broker-v6"))
        self.assertEqual(p["tick_replay_policy"], "quote-content-and-source-once-v1")
        self.assertEqual(p["expiry_policy"], "all-orders-on-trusted-time-v1")
        self.assertIn("cost_schedule_version", p)

    def test_us_cost_model_refused(self):
        with self.assertRaises(ValueError):
            InternalPaperBroker(InternalPaperConfig("x", D(1000), A0), UsNeutralCostModel())

    def test_usd_tick_is_ignored_and_recorded(self):
        b, s = broker()
        b.place_order(s, req("k1"))
        self.assertEqual(b.on_tick(tick(1, [lv(1, 99, 100, 100)], ccy="USD")), ())
        self.assertEqual(len(b.rejected_ticks), 1)
        self.assertEqual(b.paper_fills, [])

    def test_provenance_carried_into_fill_records(self):
        b, s = broker()
        b.place_order(s, req("k1"))
        b.on_tick(tick(1, [lv(1, 99, 100, 100)], prov="REPLAY"))
        self.assertEqual(b.paper_fills[0].tick_provenance, "REPLAY")

    def test_module_has_no_network_or_clock_dependencies(self):
        root = Path(__file__).resolve().parents[2]
        code = (
            "import sys, risk_execution.broker.adapters.paper_internal;sys."
            "exit(1 if any(m in sys.modules for m in ('requests','websocket"
            "s','socket','random')) else 0)"
        )
        self.assertEqual(subprocess.run([sys.executable, "-c", code], cwd=root).returncode, 0)
        self.assertNotIn(
            "datetime.now", (root / "risk_execution/broker/adapters/paper_internal.py").read_text()
        )


class EndToEnd(unittest.TestCase):
    def test_synthetic_enriched_feed_frames_to_paper_fill_and_reconcile(self):
        mapper = UpstoxV3Mapper(
            {KEY: InstrumentRef("RELIANCE")}, DataProvenance.REPLAY, clock=lambda: RECV
        )
        payload = pb.response(
            {
                KEY: pb.feed(
                    1234.5, LTT_MS, depth=[(10, 1234.0, 30, 1234.5), (10, 1233.5, 50, 1235.0)]
                )
            }
        )
        q = mapper.map_frame(FeedFrame(RECV, payload, "run1", 1)).quotes[0]
        # Test-only metadata, not evidence of a qualified Upstox book clock/session.
        q = replace(
            q,
            provenance=DataProvenance.SYNTHETIC,
            session=SessionPhase.REGULAR,
            book_time=RECV,
            book_time_basis="SYNTHETIC_DECLARED",
        )
        b, s = broker(DEFAULTS)
        b.place_order(s, req("e2e", qty=20.0))
        reps = b.on_tick(quote_to_tick(q, policy=TEST_QUOTE_POLICY, now=q.ingestion_time))
        self.assertEqual(len(reps), 1)
        self.assertEqual(b.paper_fills[0].tick_provenance, "SYNTHETIC")
        self.assertEqual(b.paper_fills[0].tick_ref, "run1:1")
        self.assertEqual(b.verify_ledger(), [])

    def test_us_quote_refused_by_india_composition(self):
        mapper = UpstoxV3Mapper(
            {KEY: InstrumentRef("X")},
            DataProvenance.LIVE,
            lane=MarketLane.US_EQUITIES,
            currency="USD",
            clock=lambda: RECV,
        )
        q = mapper.map_frame(
            FeedFrame(RECV, pb.response({KEY: pb.feed(10.0, LTT_MS)}), "r", 1)
        ).quotes[0]
        with self.assertRaises(LaneMismatch):
            quote_to_tick(q)


if __name__ == "__main__":
    unittest.main()


class Boundaries13C(unittest.TestCase):
    def test_execution_cannot_import_feed_layer(self):
        import tempfile

        from shared.arch_lint.checker import scan_directory

        for tgt in ("data.live.quote", "feed_transports.upstox_v3"):
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "risk_execution" / "x.py"
                p.parent.mkdir(parents=True)
                p.write_text(f"import {tgt}\n")
                self.assertTrue(scan_directory(Path(d)), tgt)
