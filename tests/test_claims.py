import json
import tempfile
import unittest
from pathlib import Path

from finpeer.claims import check_partitions, direction, request_body, parse_answers, verdict
from finpeer.claim_review import prepare, join, predict
from finpeer.claim_extract import extract
from finpeer.claim_report import render
from finpeer.claim_benchmark import score, summary


class Review(unittest.TestCase):
    def setUp(self):
        self.pages = [
            ["经营活动产生的现金流量净额同比上升，主要系采购付款减少所致。"],
            ["合并现金流量表", "单位：元", "经营活动现金流入小计 900.00 850.00",
             "购买商品、接受劳务支付的现金 500.00 470.00",
             "经营活动现金流出小计 600.00 590.00",
             "经营活动产生的现金流量净额 300.00 260.00",
             "母公司现金流量表", "购买商品、接受劳务支付的现金 90.00 100.00"]]
        self.rows = extract(self.pages, "demo-secret", 2025, "hash-private")
        for r in self.rows:
            r["published"] = "2026-03-30"
        self.r = next(r for r in self.rows if r["target"] == "purchases")
        self.plan = prepare(self.rows, "2026-04-30")

    def test_match_and_signed_bridge(self):
        self.assertEqual(self.r["evidence"]["current"], "500.00")
        self.assertEqual(verdict(self.r, "D"), "conflict")
        self.assertEqual(verdict(self.r, "U"), "supported")
        self.assertEqual(verdict(self.r, "X"), "insufficient")
        self.assertEqual(self.r["bridge"]["item_effect"], "-30.00")
        self.assertEqual(self.r["bridge"]["net_change"], "40.00")

    def test_parent_scope_and_stale_year(self):
        for patch in (dict(scope="parent"), dict(prior_year=2022), dict(unit="USD"),
                      dict(issuer="other"), dict(target="sales"), dict(source_sha256="other")):
            self.assertEqual(verdict(dict(self.r, evidence=dict(self.r["evidence"], **patch)), "D"),
                             "insufficient")

    def test_missing_table(self):
        rows = extract(self.pages[:1], "demo", 2025, "sha")
        self.assertTrue(rows)
        self.assertTrue(all(verdict(x, "U") == "insufficient" for x in rows))

    def test_bridge_abstains_on_bad_sum(self):
        self.pages[1][5] = "经营活动产生的现金流量净额 500.00 260.00"
        self.assertTrue(all(r["bridge"] is None for r in extract(self.pages, "demo", 2025, "sha")))

    def test_change_in_negative_number(self):
        self.assertEqual(direction("-200", "-100"), "U")
        self.assertEqual(direction("30.00", "30"), "F")
        with self.assertRaises(ValueError):
            direction("NaN", "1")

    def test_split(self):
        check_partitions({"test": self.rows})
        for patch in (dict(issuer="demo-secret"), dict(source_sha256="hash-private"),
                      dict(text=self.r["text"])):
            r = dict(self.r, id="new", issuer="other", source_sha256="new", text="其他内容")
            r.update(patch)
            with self.assertRaises(ValueError):
                check_partitions({"dev": [r], "test": self.rows})

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            prepare(self.rows, "2026-01-01")

    def test_no_evidence_on_wire(self):
        for model in ["gpt-6-luna", "deepseek-flash"]:
            body = json.dumps(request_body(self.rows, model), ensure_ascii=False)
            for s in ("hash-private", "demo-secret", "500.00", self.r["id"]):
                self.assertNotIn(s, body)

    def test_bounded_cloud(self):
        calls = []
        def fake(body):
            calls.append(body)
            return {"model": body["model"], "usage": {"prompt_tokens": 12, "completion_tokens": 8},
                    "choices": [{"message": {"content": '{"answers":["U","D"]}'}}]}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"run.jsonl"
            for cloud, cap in [(False, 1000000), (True, 1), (True, 2000001)]:
                with self.assertRaises(ValueError):
                    predict(self.plan, "deepseek-flash", cloud=cloud, budget=cap, log=path, send=fake)
            self.assertFalse(calls)
            predict(self.plan, "deepseek-flash", cloud=True, budget=100000, log=path, send=fake)
            with self.assertRaises(FileExistsError):
                predict(self.plan, "deepseek-flash", cloud=True, budget=100000, log=path, send=fake)
            self.assertEqual(len(calls), 1)

    def test_strict_response(self):
        for v in ('{"answers":["yes"]}', '{"answers":[]}', '{"answers":["U"],"extra":1}'):
            with self.assertRaises(ValueError):
                parse_answers(v, 1)

    def test_sealed_and_rendered(self):
        predictions = predict(self.plan, "keyword")
        joined = join(self.rows, self.plan, predictions)
        self.assertIn("Item contribution", render(joined))
        self.assertIn("算术贡献", render(joined, "zh"))
        self.r["evidence"]["current"] = "40"
        with self.assertRaises(ValueError):
            join(self.rows, self.plan, predictions)

    def test_public_dataset(self):
        root = Path(__file__).resolve().parents[1]
        result = score(root/"datasets/FinPeer-Claims")
        self.assertEqual(result["deepseek-flash"]["n"], 125)
        self.assertEqual(result["gpt-6-luna"]["tp"], 2)
        self.assertEqual(summary(result), (root/"docs/v07-table.md").read_text(encoding="utf-8"))
