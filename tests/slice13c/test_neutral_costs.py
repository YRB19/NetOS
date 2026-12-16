import unittest
from decimal import Decimal
from itertools import product

from markets.cost_registry import (
    CostJurisdictionMismatch,
    UsNeutralCostModel,
    cost_schedule_fully_verified,
    internal_execution_integrated,
    neutral_cost_model,
)
from markets.lane import MarketLane
from shared.costs import CostInputs, CostModel
from shared.costs import TradeType as T
from shared.costs import TransactionSide as S
from shared.costs.neutral import (
    ComponentCategory,
    CostComponent,
    IndiaNeutralCostModel,
    NeutralCostBreakdown,
)

V1, V2 = "india-equity-v1-unverified", "india-equity-v2-2026-03-verified"
# Golden values captured from the UNCHANGED legacy calculator on 2026-11-13 (37 sh @ 2481.35):
GOLD = {
    (V1, "BUY", "DELIVERY"): ("108.91", ["0.00", "91.81", "2.73", "0.09", "0.51", "13.77"]),
    (V1, "BUY", "INTRADAY"): ("29.68", ["20.00", "0.00", "2.73", "0.09", "4.11", "2.75"]),
    (V1, "SELL", "DELIVERY"): ("95.14", ["0.00", "91.81", "2.73", "0.09", "0.51", "0.00"]),
    (V1, "SELL", "INTRADAY"): ("49.88", ["20.00", "22.95", "2.73", "0.09", "4.11", "0.00"]),
    (V2, "BUY", "DELIVERY"): ("109.01", ["0.00", "91.81", "2.82", "0.09", "0.52", "13.77"]),
    (V2, "BUY", "INTRADAY"): ("29.78", ["20.00", "0.00", "2.82", "0.09", "4.12", "2.75"]),
    (V2, "SELL", "DELIVERY"): ("95.24", ["0.00", "91.81", "2.82", "0.09", "0.52", "0.00"]),
    (V2, "SELL", "INTRADAY"): ("49.98", ["20.00", "22.95", "2.82", "0.09", "4.12", "0.00"]),
}
ORDER = ["IN_BROKERAGE", "IN_STT", "IN_EXCHANGE_TXN", "IN_SEBI_TURNOVER", "IN_GST", "IN_STAMP_DUTY"]


class IndiaRegression(unittest.TestCase):
    def test_v1_v2_golden_values_unchanged_through_neutral_view(self):
        for (v, s, t), (total, comps) in GOLD.items():
            with self.subTest(v=v, s=s, t=t):
                b = IndiaNeutralCostModel(v).estimate(S[s], T[t], 37, Decimal("2481.35"))
                self.assertEqual(str(b.total_cost), total)
                self.assertEqual([str(c.amount) for c in b.components], comps)
                self.assertEqual([c.code for c in b.components], ORDER)
                self.assertEqual(b.currency, "INR")

    def test_neutral_equals_legacy_across_a_grid(self):
        legacy = CostModel()
        for v, s, t, q, p in product(
            (V1, V2), S, T, (0, 1, 7, 100, 12345), ("0.05", "1", "99.95", "2481.35", "99999.99")
        ):
            nb = IndiaNeutralCostModel(v).estimate(s, t, q, Decimal(p)) if q else None
            le = legacy.estimate(CostInputs(s, t, q, Decimal(p), v))
            if nb is None:
                self.assertEqual(le.total_cost, 0)
                continue
            self.assertEqual(nb.total_cost, le.total_cost)
            self.assertEqual(nb.component_total(), le.component_total())

    def test_zero_quantity_is_explicit_zero_components(self):
        b = IndiaNeutralCostModel(V2).estimate(S.BUY, T.DELIVERY, 0, Decimal("100"))
        self.assertEqual(b.total_cost, 0)
        self.assertEqual(len(b.components), 6)

    def test_versions_remain_distinct_and_flagged(self):
        self.assertFalse(IndiaNeutralCostModel(V1).schedule_verified)
        self.assertTrue(IndiaNeutralCostModel(V2).schedule_verified)
        self.assertNotEqual(
            IndiaNeutralCostModel(V1)
            .estimate(S.BUY, T.DELIVERY, 37, Decimal("2481.35"))
            .total_cost,
            IndiaNeutralCostModel(V2)
            .estimate(S.BUY, T.DELIVERY, 37, Decimal("2481.35"))
            .total_cost,
        )

    def test_unknown_schedule_rejected(self):
        with self.assertRaises(ValueError):
            IndiaNeutralCostModel("india-equity-v9")

    def test_registry_default_lane_schedule_is_v2(self):
        self.assertEqual(neutral_cost_model(MarketLane.IN_EQUITIES).schedule_version, V2)
        self.assertEqual(neutral_cost_model(MarketLane.IN_EQUITIES, V1).schedule_version, V1)

    def test_no_lane_is_fully_verified_and_only_india_integrated(self):
        self.assertFalse(cost_schedule_fully_verified(MarketLane.IN_EQUITIES))
        self.assertFalse(cost_schedule_fully_verified(MarketLane.US_EQUITIES))
        self.assertTrue(internal_execution_integrated(MarketLane.IN_EQUITIES))
        self.assertFalse(internal_execution_integrated(MarketLane.US_EQUITIES))


class NeutralInvariants(unittest.TestCase):
    def test_total_must_equal_component_sum(self):
        c = (CostComponent("X_A", ComponentCategory.BROKERAGE, Decimal("1.00")),)
        with self.assertRaises(ValueError):
            NeutralCostBreakdown(
                "XX",
                "XXX",
                "v",
                False,
                S.BUY,
                T.DELIVERY,
                1,
                Decimal(1),
                Decimal(1),
                c,
                Decimal("2.00"),
            )

    def test_duplicate_codes_and_bad_amounts_rejected(self):
        a = CostComponent("X_A", ComponentCategory.BROKERAGE, Decimal("1"))
        with self.assertRaises(ValueError):
            NeutralCostBreakdown(
                "XX",
                "XXX",
                "v",
                False,
                S.BUY,
                T.DELIVERY,
                1,
                Decimal(1),
                Decimal(1),
                (a, a),
                Decimal(2),
            )
        for bad in (Decimal("-1"), Decimal("NaN"), 1.5):
            with self.assertRaises(ValueError):
                CostComponent("X", ComponentCategory.BROKERAGE, bad)


class UsAndIsolation(unittest.TestCase):
    def test_us_components_are_us_named_and_unverified(self):
        m = neutral_cost_model(MarketLane.US_EQUITIES)
        sell = m.estimate(S.SELL, T.DELIVERY, 1000, Decimal("50"))
        self.assertEqual(
            {c.code for c in sell.components}, {"US_COMMISSION", "US_SEC_FEE", "US_FINRA_TAF"}
        )
        self.assertEqual(
            (sell.currency, sell.jurisdiction, sell.schedule_verified), ("USD", "US", False)
        )
        self.assertGreater(sell.amount("US_FINRA_TAF"), 0)
        self.assertEqual(
            m.estimate(S.BUY, T.DELIVERY, 1000, Decimal("50")).amount("US_FINRA_TAF"), 0
        )
        self.assertFalse(any(c.code.startswith("IN_") for c in sell.components))

    def test_us_breakdown_has_no_indian_fields(self):
        b = UsNeutralCostModel().estimate(S.SELL, T.DELIVERY, 10, Decimal("10"))
        for word in ("STT", "SEBI", "GST", "STAMP"):
            self.assertFalse(any(word in c.code for c in b.components))

    def test_schedules_cannot_cross_lanes(self):
        with self.assertRaises(CostJurisdictionMismatch):
            neutral_cost_model(MarketLane.US_EQUITIES, V2)
        with self.assertRaises(ValueError):
            neutral_cost_model(MarketLane.IN_EQUITIES, "us-equity-v1-unverified")

    def test_total_matches_standalone_us_estimator(self):
        from markets.us_costs import estimate_us_cost

        e = estimate_us_cost("SELL", 1000, Decimal("50"))
        self.assertEqual(
            UsNeutralCostModel().estimate(S.SELL, T.DELIVERY, 1000, Decimal("50")).total_cost,
            e.total_cost,
        )


if __name__ == "__main__":
    unittest.main()
