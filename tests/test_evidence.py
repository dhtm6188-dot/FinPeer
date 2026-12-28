from copy import deepcopy
from importlib.util import find_spec
from unittest import TestCase, skipUnless

from finpeer.decisions import build, summarize
from finpeer.evidence import narrative, text_features, market_features, reconcile_quarters
from finpeer.evidence_demo import make
from finpeer.multisource import inputs, predict, evaluate_bundle


class Enforcement(TestCase):
    def test_review_is_not_a_label(self):
        entry = dict(published="2007-01-01", office="example", title="行政处罚决定书",
                     body="年度报告虚增收入。" * 100, url="https://www.csrc.gov.cn/example/1")
        docs = [entry, dict(entry, url=entry["url"]+"?x=2"), dict(entry, url=entry["url"]+"b"),
                dict(entry, published="2006-12-31"), dict(entry, published="2027-01-01")]
        rows = build(docs, 2007, 2026)
        self.assertEqual([r["status"] for r in rows], ["review", "duplicate_text"])
        self.assertNotIn("positive", rows[0])
        self.assertNotIn("body", rows[0])
        self.assertEqual(summarize(rows)[0]["links"], 2)

    def test_missing_or_preliminary(self):
        entry = dict(published="2025-12-31", office="a", title="行政处罚决定书",
                     body="", url="https://www.csrc.gov.cn/1")
        self.assertEqual(build([entry], 2007, 2026)[0]["status"], "short_or_missing")
        entry["title"] = "行政处罚事先告知书"
        self.assertEqual(build([entry], 2007, 2026)[0]["status"], "other_title")


class EvidenceTests(TestCase):
    def setUp(self):
        self.plan, self.labels, self.e = make()
        self.r = self.plan["test"][0]
        self.key = self.r["issuer"]
        self.item = self.e[self.key]

    def test_section_and_missing(self):
        self.assertNotIn("违规", narrative(self.item["text"]+"\n第四节重要事项\n违规"))
        self.assertNotIn("处罚", narrative(self.item["text"]+"\n公司受到行政处罚"))
        self.assertTrue(all(v is None for v in text_features("No management section")))
        self.assertGreater(text_features(self.item["text"])[0], 0)

    def test_monotone_market(self):
        market = self.item["market"]
        self.assertEqual(len(market_features(self.r, market)), 4)
        market["closes"].reverse()
        with self.assertRaises(ValueError):
            market_features(self.r, market)

    def test_market_time_and_issuer(self):
        market = self.item["market"]
        with self.assertRaises(ValueError):
            market_features(self.r, dict(market, issuer="someone else"))
        market["index"].append(["2022-01-01", "1"])
        with self.assertRaises(ValueError):
            market_features(self.r, market)

    def test_incomplete_trading_history(self):
        market = dict(self.item["market"], closes=self.item["market"]["closes"][:10])
        self.assertEqual(market_features(self.r, market), [None]*4)

    def test_q3_mismatch_and_balance(self):
        q3 = self.item["q3"]
        self.assertTrue(reconcile_quarters(self.r, q3)["within_tolerance"])
        self.assertFalse(reconcile_quarters(self.r, dict(q3, nine_month_revenue="0"))["within_tolerance"])
        with self.assertRaises(ValueError):
            reconcile_quarters(self.r, dict(q3, quarters=["0"]*4))
        with self.assertRaises(ValueError):
            reconcile_quarters(self.r, dict(q3, published="2022-06-30"))

    def test_provenance(self):
        self.item["source_sha256"] = "a"*64
        with self.assertRaisesRegex(ValueError, "annual version"):
            inputs(self.plan, self.e)

    def test_forbidden_input(self):
        self.item["positive"] = True
        with self.assertRaisesRegex(ValueError, "Unexpected evidence"):
            inputs(self.plan, self.e)

    @skipUnless(find_spec("sklearn") and find_spec("xgboost"), "optional ML dependencies")
    def test_fit_and_join(self):
        a = predict(self.plan, self.e)
        report = evaluate_bundle(a, self.labels)
        self.assertEqual(report["results"]["combined"]["n"], 20)
        self.assertEqual(report["coverage"]["test"]["q3"], 1)
        broken = deepcopy(a)
        broken["experiment"]["coverage"]["test"]["text"] = 0
        with self.assertRaises(ValueError):
            evaluate_bundle(broken, self.labels)


class Publication(TestCase):
    def test_registry_and_replay(self):
        import csv
        from pathlib import Path
        from finpeer.evidence_replay import replay
        docs = Path(__file__).resolve().parents[1] / "docs"
        with (docs / "decisions.csv").open(encoding="utf-8") as f:
            records = list(csv.DictReader(f))
        self.assertEqual(len({r["office"] for r in records}), 37)
        self.assertEqual({int(r["year"]) for r in records}, set(range(2007, 2027)))
        self.assertEqual(sum(int(r["links"]) for r in records), 5020)
        for r in records:
            self.assertEqual(int(r["links"]), sum(int(r[k]) for k in
                ["review", "other_text", "duplicate_text", "short_or_missing", "other_title"]))
        self.assertEqual(replay(docs/"v06-counts.csv"), (docs/"v06-table.md").read_text(encoding="utf-8"))

    def test_evidence_in_one_company_does_not_change_another_vector(self):
        plan, _, evidence = make()
        before = inputs(plan, evidence)
        key = plan["test"][0]["issuer"]
        evidence[key]["text"] = ""
        after = inputs(plan, evidence)
        self.assertNotEqual(before[0][key], after[0][key])
        for row in plan["train"] + plan["calibration"] + plan["test"][1:]:
            self.assertEqual(before[0][row["issuer"]], after[0][row["issuer"]])
