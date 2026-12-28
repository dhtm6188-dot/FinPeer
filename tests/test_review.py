import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from finpeer.core import render
from finpeer.review import comparison, indicators, reconcile, series

HERE = Path(__file__).resolve().parents[1] / "examples" / "kangmei"


class Review(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((HERE / "case.json").read_text(encoding="utf-8"))
        self.row = self.case["annual"][-1]
        self.group = self.case["groups"][0]

    def test_public_report(self):
        en = render(self.case)
        self.assertEqual(en, (HERE / "report.md").read_text(encoding="utf-8"))
        zh = render(self.case, "zh")
        for prefix, count in [("CASH", 5), ("EARN", 2), ("CROSS", 3)]:
            for n in range(1, count + 1):
                for text in (en, zh):
                    self.assertIn(f"{prefix}-{n:02d}", text)
        self.assertIn("New customer detail is unavailable", en)
        self.assertIn("未提供新增客户明细", zh)
        self.assertNotIn("29944309821", json.dumps(self.case))

    def test_historical_values(self):
        first, last = series(self.case["annual"])
        self.assertTrue(first["trigger"])
        self.assertTrue(last["trigger"])
        self.assertEqual([f"{x:.2%}" for x in last["CASH-01"]], ["49.70%", "39.55%"])
        self.assertEqual(f"{last['CASH-02']:.2%}", "0.88%")
        self.assertEqual(f"{last['CASH-03'][1]:.2f}", "4.20")
        self.assertEqual(f"{last['CASH-04']:.2%}", "95.43%")
        self.assertEqual(last["CASH-05"][1], 0)
        self.assertEqual(f"{last['EARN-01']:.2%}", "45.00%")
        self.assertEqual(last["EARN-02"], D("3985421773.50"))

    def test_independent_inputs(self):
        row = dict(self.row, assets="100", cash="40", opening_debt={"loan":"20"},
                   debt={"loan":"40"}, opening_deposits="10", deposits="30",
                   interest_income="0.2", interest_expense="1.5", financing_flow="12",
                   cash_change="10", restricted_cash="3", cash_equivalents="36",
                   net_income="10", operating_flow="4")
        r = indicators(row)
        self.assertEqual(r["CASH-03"], (D("0.05"), D("4")))
        self.assertEqual(r["CASH-04"], D("1.2"))
        self.assertEqual(r["CASH-05"], (D("0.9"), D("1")))
        self.assertTrue(r["trigger"])
        for key, value in [("cash_min", "0.40"), ("debt_min", "0.40"),
                           ("yield_max", "0.01"), ("conversion_max", "0.40")]:
            self.assertFalse(indicators(row, {key: value})["trigger"])
        self.assertFalse(indicators(dict(row, operating_flow="9"))["trigger"])

    def test_invalid_denominators(self):
        row = dict(self.row, net_income="-2", cash_change="0",
                   opening_deposits="0", deposits="0", assets="0", cash="0")
        r = indicators(row)
        for key in ["CASH-02", "CASH-04", "EARN-01", "trigger"]:
            self.assertIsNone(r[key])
        self.assertIsNone(r["CASH-05"][0])
        self.assertIsNone(r["CASH-03"][1])
        self.assertEqual(r["CASH-01"], (None, None))

    def test_bad_data(self):
        for k, v in [("assets", "-1"), ("cash", "NaN"), ("debt", {}),
                     ("interest_income", "bad"), ("interest_expense", 0.1)]:
            with self.assertRaises(ValueError):
                indicators(dict(self.row, **{k: v}))
        with self.assertRaises(ValueError):
            indicators(self.row, {"unknown": "1"})

    def test_periods(self):
        for rows in [[], [self.row, self.row], [self.row, dict(self.row, year=2020)]]:
            with self.assertRaises(ValueError):
                series(rows)

    def test_dates(self):
        fact = self.case["facts"][0]
        self.assertTrue(comparison(fact))
        self.assertFalse(comparison({"values": ["x", "x"]}))
        with self.assertRaises(ValueError):
            comparison({"values": ["", "x"]})

    def test_scope_and_precision(self):
        result = reconcile(self.group)
        self.assertTrue(result["CROSS-02"])
        self.assertTrue(result["CROSS-03"])
        self.assertEqual(result["residual"], D("3"))
        self.assertFalse(reconcile(dict(self.group, tolerance="2"))["CROSS-03"])
        self.group["opening"] = {"10k units": self.group["opening"]["10k units"]}
        result = reconcile(self.group)
        self.assertFalse(result["CROSS-02"])
        self.assertEqual(result["residual"], D("542400"))
        self.assertFalse(result["CROSS-03"])

    def test_bad_units(self):
        for k, v in [("scale", "0"), ("unit", "kg"), ("value", "-1")]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                row = dict(self.group["closing"]["10k units"], **{k: v})
                reconcile(dict(self.group, closing={"item": row}))

    def test_cutoff(self):
        self.case["sources"]["interim"]["published"] = "2019-04-30"
        with self.assertRaisesRegex(ValueError, "cutoff"):
            render(self.case)

    def test_missing_references(self):
        self.row["pages"] = []
        with self.assertRaisesRegex(ValueError, "pages"):
            render(self.case)
