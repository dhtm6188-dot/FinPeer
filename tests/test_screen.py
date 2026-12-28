"""Synthetic boundary checks independent of historical outcomes."""
import json
from pathlib import Path
import unittest

from finpeer.benchmark import calibrate, metrics, run
from finpeer.core import render
from finpeer.review import indicators
from finpeer.screen import DEFAULT_CUTOFF, evaluate

ROOT = Path(__file__).resolve().parents[1]


class ScreenTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((ROOT / "examples/screen.json").read_text(encoding="utf-8"))
        self.inputs = self.case["screen"]["inputs"]

    def test_bilingual_priority(self):
        self.assertEqual(DEFAULT_CUTOFF, 5)
        self.assertEqual(evaluate(self.inputs)["score"], 5)
        self.assertIn("优先复核", render(self.case, "zh"))
        self.assertEqual(render(self.case), (ROOT / "examples/screen.md").read_text(encoding="utf-8"))

    def test_no_prior_bonus_without_profit(self):
        self.inputs["prior_net_income"] = "0"
        r = evaluate(self.inputs)
        self.assertIsNone(r["prior_conversion"])
        self.assertEqual(r["score"], 4)
        self.assertIn("Watch", render(self.case))

    def test_debt_gate(self):
        self.inputs["debt"] = "1999999.99"
        self.assertEqual(evaluate(self.inputs)["score"], 1)
        self.inputs["debt"] = "2000000"
        self.assertEqual(evaluate(self.inputs)["score"], 5)

    def test_strict_cutoffs(self):
        row = dict(self.inputs, interest_income="30000", operating_flow="540000",
                   prior_revenue="20000000", receivables="1440000", inventory="4000000")
        flags = evaluate(row)["signals"]
        self.assertFalse(flags["low_yield_with_debt"])
        self.assertFalse(flags["weak_conversion"])
        self.assertFalse(flags["receivables_growth"])
        self.assertTrue(flags["inventory_concentration"])
        row["receivables"] = "1440001"
        self.assertTrue(evaluate(row)["signals"]["receivables_growth"])
        row["prior_receivables"] = "0"
        self.assertFalse(evaluate(row)["signals"]["receivables_growth"])

    def test_maximum_and_unscorable(self):
        row = dict(self.inputs, inventory="4000000", receivables="2200000", operating_flow="-10")
        self.assertEqual(evaluate(row)["score"], 9)
        for patch in [dict(net_income="-1"), dict(assets="0"), dict(deposits="0", opening_deposits="0")]:
            self.assertIsNone(evaluate(dict(row, **patch)))
        with self.assertRaises(ValueError):
            evaluate(dict(row, cash="NaN"))

    def test_legacy_parity(self):
        for cash in ["3000000", "3100000"]:
            for debt in ["2500000", "2500001"]:
                for interest in ["20000", "30000"]:
                    for cfo in ["539999", "540000"]:
                        row = dict(self.inputs, cash=cash, debt=debt, interest_income=interest,
                                   operating_flow=cfo)
                        old = dict(row, debt={"loan": debt}, opening_debt={"loan": debt},
                                   cash_equivalents=cash, restricted_cash="0", interest_expense="1",
                                   financing_flow="0", cash_change="0")
                        self.assertEqual(evaluate(row)["baseline"], indicators(old)["trigger"])

    def test_source_gate(self):
        self.case.update(synthetic=False, as_of="2030-01-01",
                         sources={"a": {"published": "2031-03-01", "url": "https://example.org/a.pdf"}})
        self.case["screen"]["pages"] = ["a:1"]
        with self.assertRaisesRegex(ValueError, "cutoff"):
            render(self.case)

    def test_budget_and_ties(self):
        scored = [(True, {"score": 5}), (False, {"score": 4})]
        self.assertEqual(calibrate(scored)[0], 5)
        with self.assertRaises(ValueError):
            calibrate([(True, {"score": 8}), (False, {"score": 9})])
        self.assertEqual(calibrate([(True, {"score": 1}), (False, {"score": 0})])[0], 3)

    def test_metrics(self):
        s = metrics([(True, False), (False, False)])
        self.assertIsNone(s["precision"])
        self.assertEqual(s["balanced_accuracy"], .5)
        with self.assertRaises(ValueError):
            metrics([(True, True)])

    def test_issuer_overlap_and_holdout(self):
        a = dict(issuer="X", positive=True, inputs=self.inputs, split="validation")
        b = dict(a, positive=False, issuer="Y", inputs=dict(self.inputs, debt="0"))
        with self.assertRaisesRegex(ValueError, "distinct"):
            run([a, b, dict(a, issuer=" x ", split="test")])
        self.assertEqual(run([a, b], True)["cutoff"], 5)
        with self.assertRaisesRegex(ValueError, "confirmation"):
            run([a, b, dict(a, issuer="extra", split="confirmation")], True)
        bad = dict(a, issuer="loss", inputs=dict(self.inputs, net_income="-100"))
        self.assertEqual(run([a, b, bad])["skipped"], ["loss"])


class PublicBenchmarkTests(unittest.TestCase):
    def test_grouped_counts(self):
        from finpeer.replay import grouped
        from finpeer.benchmark import assess
        g = grouped(ROOT / "docs/benchmark.csv")
        self.assertEqual([len(g[k]) for k in ("development", "validation", "test", "confirmation")],
                         [15, 19, 40, 37])
        self.assertEqual(calibrate(g["validation"])[0], 3)
        self.assertEqual(assess(g["test"], 3)["fp"], 7)
        for cutoff, expected in [(None, (0, 7, 0, 30)), (5, (4, 3, 3, 27))]:
            m = assess(g["confirmation"], cutoff)
            self.assertEqual(tuple(m[k] for k in ("tp", "fn", "fp", "tn")), expected)

    def test_held_out_labels_do_not_change_calibration(self):
        rows = json.loads((ROOT / "examples/benchmark.json").read_text(encoding="utf-8"))
        a = run(rows, True)
        for item in rows:
            if item["split"] == "test":
                item["positive"] = not item["positive"]
        b = run(rows, True)
        self.assertEqual(a["cutoff"], b["cutoff"])
        self.assertNotEqual(a["results"]["test"], b["results"]["test"])
