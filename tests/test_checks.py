import hashlib
import json
from pathlib import Path
import unittest

from finpeer.core import render, inventory, units, clients
from finpeer.extract import extract, read_pages, row

SAMPLES = Path(__file__).resolve().parents[1] / "examples"


def sample(name):
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


class Checks(unittest.TestCase):
    def setUp(self):
        self.case = sample("demo.json")

    def test_extract(self):
        path = SAMPLES / "source.txt"
        data = extract(sample("template.json"), read_pages(path))
        data["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(data, self.case)

    def test_snapshot(self):
        self.assertEqual(render(self.case), (SAMPLES / "report.md").read_text(encoding="utf-8"))

    def test_language(self):
        en = render(self.case)
        self.assertEqual(en, render(self.case, "en"))
        self.assertIn("Needs explanation", en)
        zh = render(self.case, "zh")
        self.assertIn("待解释", zh)
        self.assertEqual(zh.count(" · 算术一致"), 2)
        for value in ("-25", "40.00%", "12.50%", "-75,000.00"):
            self.assertIn(value, en)
            self.assertIn(value, zh)
        with self.assertRaises(ValueError):
            render(self.case, "unknown")

    def test_discrepancy(self):
        self.assertIn("-25 units", units(self.case["units"])[3])

    def test_other_movements(self):
        self.assertEqual(units(dict(self.case["units"], other_net=-25))[2], "Matches")

    def test_concentration(self):
        report = clients(self.case["clients"])[3]
        self.assertIn("40.00%", report)
        self.assertIn("12.50%", report)

    def test_reported_ratio(self):
        self.assertEqual(clients(dict(self.case["clients"], reported_percent="41"))[2], "Review")

    def test_zero_denominator(self):
        with self.assertRaises(ValueError):
            clients(dict(self.case["clients"], revenue_yuan="0"))

    def test_inventory_sign(self):
        d = self.case["inventory"]
        self.assertEqual(inventory(d)[2], "Matches")
        self.assertEqual(inventory(dict(d, signed_loss_yuan="5000"))[2], "Review")

    def test_missing_reference(self):
        self.case["units"]["pages"] = []
        with self.assertRaises(ValueError):
            render(self.case)

    def test_ambiguous_rows(self):
        for t in ["", "x 2\nx 3", "x 2 3", "x 1,2"]:
            with self.assertRaises(ValueError):
                row(t, "x", 1)

    def test_linked_source(self):
        case = dict(company="A", year=2030, sources={"current": {"url": "https://example.org/a.pdf"}},
                    inventory=dict(self.case["inventory"], pages=["current:8"]))
        self.assertIn("https://example.org/a.pdf#page=8", render(case))
