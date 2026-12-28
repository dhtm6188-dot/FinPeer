import csv
import json
from decimal import Decimal as D
from pathlib import Path
import unittest

from finpeer.industry import adjust, cohort, markdown, paired, thresholds, DEFAULTS
from finpeer.screen import evaluate

ROOT = Path(__file__).resolve().parents[1]


class IndustryTests(unittest.TestCase):
    def setUp(self):
        doc = json.loads((ROOT / "examples/peers.json").read_text(encoding="utf-8"))
        self.rows = doc["records"]
        self.cut = doc["as_of"]

    def test_snapshot_and_matrix(self):
        out = cohort(self.rows, self.cut)
        report = dict(as_of=self.cut, results=out, metrics=paired(self.rows, out))
        self.assertEqual(markdown(report), (ROOT / "examples/peers.md").read_text(encoding="utf-8"))
        self.assertIn("保留原分", markdown(report, "zh"))
        self.assertTrue(out[1]["protected"])
        self.assertTrue(out[-1]["accelerated"])
        self.assertEqual(out[-1]["cutoff"], 4)

    def test_no_label_dependency(self):
        a = cohort(self.rows, self.cut)
        for r in self.rows:
            r.pop("positive")
        self.assertEqual(a, cohort(self.rows, self.cut))

    def test_no_self_inclusion(self):
        limits = cohort(self.rows, self.cut)[0]["limits"]
        self.rows[0]["inputs"]["inventory"] = "0"
        self.assertEqual(limits, cohort(self.rows, self.cut)[0]["limits"])

    def test_equal_year_and_industry_only(self):
        self.rows[1]["industry"] = "other"
        self.rows[2]["year"] = 2029
        self.rows[3]["published"] = "2031-07-01"
        self.rows[4]["inputs"]["net_income"] = "0"
        out = cohort(self.rows, self.cut)
        self.assertEqual(out[0]["peer_count"], 3)
        self.assertEqual(out[1]["peer_count"], 0)
        self.assertEqual(out[3]["status"], "after_cutoff")
        self.assertEqual(out[4]["status"], "unscored")
        self.assertTrue(out[0]["fallback"])
        self.assertEqual(out[0]["score"], out[0]["raw_score"])

    def test_bounds_and_minimum(self):
        high = dict(debt_ratio=D(".9"), cash_ratio=D(".9"), inventory_ratio=D(".9"),
                    prior_conversion=None, conversion=D("-2"), receivables_excess=None)
        limits, counts = thresholds([high]*5)
        self.assertEqual(limits["inventory_concentration"], D(".70"))
        self.assertEqual(limits["weak_conversion"], 0)
        self.assertEqual(limits["prior_weak_conversion"], D(".60"))
        self.assertEqual(counts["prior_weak_conversion"], 0)
        self.assertEqual(limits["cash_with_debt"], D(".30"))
        self.assertEqual(limits["debt"], D(".30"))
        for key, expected in DEFAULTS.items():
            self.assertEqual(thresholds([high]*4)[0][key], expected)

    def test_missing_prior_values(self):
        for r in self.rows:
            r["inputs"]["prior_net_income"] = "-100"
            r["inputs"]["prior_receivables"] = "0"
        last = cohort(self.rows, self.cut)[-1]
        self.assertIsNone(last["limits"]["receivables_excess"])
        self.assertFalse(last["accelerated"])
        self.assertEqual(last["counts"]["prior_weak_conversion"], 0)

    def test_no_double_count(self):
        self.rows[1]["issuer"] = " demo-A "
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            cohort(self.rows, self.cut)

    def test_blind_cutoff(self):
        self.rows[-1]["published"] = "2031-07-01"
        self.rows[-1]["inputs"] = {}
        self.assertEqual(cohort(self.rows, self.cut)[-1]["status"], "after_cutoff")

    def test_single_class(self):
        for r in self.rows:
            r["positive"] = False
        scores = paired(self.rows, cohort(self.rows, self.cut))
        self.assertIsNone(scores["fixed"]["recall"])
        self.assertIsNone(scores["adaptive"]["balanced_accuracy"])
        self.assertEqual(scores["adaptive"]["fpr"], 1/4)

    def test_paired_integrity(self):
        r = cohort(self.rows, self.cut)
        with self.assertRaises(ValueError):
            paired(self.rows, r[::-1])
        self.rows[0]["positive"] = "true"
        with self.assertRaises(ValueError):
            paired(self.rows, r)

    def test_retains_score_without_peers(self):
        for row in self.rows:
            raw = evaluate(row["inputs"])
            r = adjust(raw, [])
            self.assertEqual(r["legacy_alert"], r["alert"])
            self.assertEqual(r["raw_score"], r["score"])

    def test_independent_panel_counts(self):
        with (ROOT / "docs/peer-results.csv").open(encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["panel"] == "holdout"]
        self.assertEqual(sum(int(r["issuers"]) for r in rows), 73)
        self.assertTrue(all(r["fixed"] == r["adaptive"] for r in rows))

    def test_public_replay(self):
        from finpeer.peer_replay import summarize
        groups = summarize(ROOT / "docs/peer-results.csv")
        self.assertEqual(groups["holdout"]["adaptive"], [1, 8, 1, 65])
        self.assertEqual(groups["pilot-property"]["fixed"], [1, 1, 7, 11])
        self.assertEqual(sum(a[1] + a[3] for x in groups.values() for a in [x["fixed"]]), 225)
