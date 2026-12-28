import unittest
from copy import deepcopy
from importlib.util import find_spec

from finpeer.experiment import (
    assess_sealed, beneish, check_plan, cutoff, digest, fields, fit_predict, ML)
from finpeer.ml_demo import demo


class LeakageTests(unittest.TestCase):
    def setUp(self):
        self.plan, self.labels = demo()
        self.test = self.plan["test"][0]
        self.source = self.plan["train"][0]

    def test_demo(self):
        check_plan(self.plan)

    def test_identifiers(self):
        for key in ("issuer", "group", "source_sha256"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Repeated"):
                other = deepcopy(self.plan)
                other["test"][0][key] = self.source[key].upper()
                check_plan(other)

    def test_alias_copy(self):
        self.test["inputs"] = dict(self.source["inputs"], assets="10000000.00")
        with self.assertRaisesRegex(ValueError, "Duplicate financial"):
            check_plan(self.plan)

    def test_future_label(self):
        self.source["label_as_of"] = "2020-01-01"
        with self.assertRaisesRegex(ValueError, "unavailable"):
            check_plan(self.plan)

    def test_year_overlap(self):
        self.test["year"] = 2020
        with self.assertRaisesRegex(ValueError, "overlap"):
            check_plan(self.plan)

    def test_future_filing(self):
        self.test["published"] = "2022-07-01"
        with self.assertRaisesRegex(ValueError, "publication"):
            check_plan(self.plan)

    def test_label_in_blind_inputs(self):
        for key in ("calibration", "test"):
            with self.assertRaises(ValueError):
                data = deepcopy(self.plan)
                data[key][0]["positive"] = True
                check_plan(data)

    def test_no_label_in_beneish(self):
        self.test["beneish"]["positive"] = True
        with self.assertRaisesRegex(ValueError, "Beneish"):
            check_plan(self.plan)

    def test_calibration_group_alias(self):
        self.plan["calibration"][0]["group"] = self.source["group"]
        with self.assertRaisesRegex(ValueError, "Repeated"):
            check_plan(self.plan)

    def test_feature_allowlist(self):
        with self.assertRaises(ValueError):
            fields(dict(self.test["inputs"], restatement="1"))

    def test_quantile(self):
        self.assertEqual(cutoff(range(1, 100)), 95)
        with self.assertRaises(ValueError):
            cutoff(range(18))

    def test_beneish(self):
        v = dict(self.test["inputs"], net_income="100", operating_flow="100",
                 revenue="1000", prior_revenue="1000")
        b = dict(ar="10", prior_ar="10", cost="50", prior_cost="50",
                 prior_assets=v["assets"], current_assets="500", prior_current_assets="500",
                 ppe="200", prior_ppe="200", dep="30", prior_dep="30",
                 sga="70", prior_sga="70", liabilities="500", prior_liabilities="500")
        self.assertAlmostEqual(beneish(v, b), -2.48)
        self.assertIsNone(beneish(v, dict(b, prior_ar="0")))

    def test_tampering_and_incomplete_join(self):
        r = {"cutoffs": self.plan["cutoffs"], "predictions": []}
        with self.assertRaisesRegex(ValueError, "changed"):
            assess_sealed({"run": r, "digest": "wrong"}, self.labels)
        with self.assertRaisesRegex(ValueError, "full blind"):
            assess_sealed({"run": r, "digest": digest(r)}, self.labels)
        with self.assertRaisesRegex(ValueError, "after"):
            assess_sealed({"run": r, "digest": digest(r)},
                          [dict(self.labels[0], label_as_of="2021-01-01")])

    @unittest.skipUnless(find_spec("xgboost") and find_spec("sklearn"), "optional ML dependencies")
    def test_future_rows_cannot_change_fit_or_other_predictions(self):
        a = fit_predict(self.plan)
        self.test["inputs"]["cash"] = "999999999999"
        b = fit_predict(self.plan)
        for key in ("thresholds", "preprocessing"):
            self.assertEqual(a[key], b[key])
        self.assertEqual(a["predictions"][1:], b["predictions"][1:])
        summary = assess_sealed({"run": a, "digest": digest(a)}, self.labels)
        self.assertEqual(set(summary["paired_all"]), set(ML) | {"Fixed", "Beneish"})


class ReplayTests(unittest.TestCase):
    def test_published_results(self):
        from pathlib import Path
        from finpeer.ml_replay import render
        root = Path(__file__).resolve().parents[1] / "docs"
        text = render(root / "ml-results.csv")
        self.assertEqual(text, (root / "ml-tables.md").read_text(encoding="utf-8"))
        self.assertIn("| Hybrid | 139 | 2 | 12 | 1 | 124 |", text)
        self.assertIn("七种方法", render(root / "ml-results.csv", "zh"))
