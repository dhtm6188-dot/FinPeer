# FinPeer

English · [简体中文](README.zh-CN.md)

FinPeer checks annual reports for financial inconsistencies. Version 0.3 adds a transparent **nine-point review score** to the original 13 checks. Compare this year with last year, inspect the points behind each alert, and measure false positives on labeled data.

[Scoring guide](docs/screen.md) · [Example report](examples/screen.md) · [Historical benchmark](docs/benchmark.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

## Start here

From the project root, use Python 3.10 or later. These commands run offline with the standard library.

```bash
python3 -m finpeer examples/screen.json
python3 -m finpeer.replay docs/benchmark.csv
```

### What changed on a fresh set of 37 issuers?

| Rule | Cases flagged | False alarms | Accuracy | Balanced accuracy |
|---|---:|---:|---:|---:|
| v0.2 joint screen | 0/7 | 0/30 | 81.1% | 50.0% |
| v0.3 · 5+ points | 4/7 | 3/30 | 83.8% | 73.6% |

The three-point pilot exceeded its false-positive budget. We raised the cutoff to five before evaluating the fresh set. **The observed 10% false-positive rate is uncertain.** See [all stages, exclusions and limitations](docs/benchmark.md). The grouped benchmark reproduces these metrics while keeping control identities private.

## Historical case · Kangmei Pharmaceutical

In the original 2017 filing, cash accounted for **49.70% of assets** while selected interest-bearing debt accounted for **39.55%**. Why did the company keep borrowing? Explore what a reader could question from the public figures, including an apparent inventory discrepancy that shrinks to three pieces after aligning units.

[Case study and later findings](examples/kangmei/README.md) · [Generated report](examples/kangmei/report.md) · [Rule reference](docs/checks.md)

```bash
python3 -m finpeer examples/kangmei/case.json
```

The offline case uses manually mapped public disclosures through 26 April 2018. The outcome was known when the thresholds were chosen. The results illustrate what to investigate and cannot establish predictive accuracy.

## Try the synthetic example

Run these commands from the project root with Python 3.10 or later. The demo uses only the standard library and runs offline. All figures in this introductory demo are fictional.

```bash
python3 -m finpeer examples/demo.json
python3 -m unittest discover -s tests -v
```

The demo follows a factory that makes insulated cups. It starts the year with 1,200 cups, makes 8,000, and sells 7,500. That leaves 1,700 cups, but the factory reports 1,675. **What could explain the 25-cup difference?**

| Check | Demo result | What to verify |
| --- | --- | --- |
| QTY-01 · Inventory quantities | 25 fewer units than expected | Did the factory give out samples or transfer stock internally? |
| REV-01 · Customer concentration | The five largest customers account for 40.00% of revenue, matching the report. | Do the numerator and denominator cover the same entities? |
| CF-01 · Inventory adjustment | The calculated operating cash flow adjustment matches the reported −75,000 yuan. | Did any noncash transfers or changes in consolidation affect inventory? |

Try changing `other_net` from `null` to `-25` in a copy of [demo.json](examples/demo.json). This simulates a documented shipment of 25 free samples. Run FinPeer on that copy and the first result will change to **Matches**. For real reports, only enter movements you can independently document.

Reports default to English. Use `python3 -m finpeer examples/demo.json --lang zh` for Chinese. FinPeer preserves names and units from the input.

## Reproduce the report from the source table

```bash
mkdir -p local
python3 -m finpeer.extract examples/template.json examples/source.txt > local/case.json
python3 -m finpeer local/case.json > local/report.md
diff -u examples/report.md local/report.md
```

An empty diff means the generated report matches the example. The [template](examples/template.json) specifies a one-based page number, a single-token row label, and the column names for each row. Use `_` to skip a numeric column and append `[]` to collect multiple values into a list.

| Field | Convention |
| --- | --- |
| `*_yuan` | Amount in yuan, stored as a decimal string |
| `*_wan` | Amount in units of 10,000 yuan, stored as a decimal string |
| `reported_percent` | Percentage points, e.g. `"40.00"` for 40% |
| `other_net` | Other receipts minus other issues, in whole units. Use `null` if unknown. |

The extractor below handles the three original flat-table checks. Multi-year and cross-document checks use [structured inputs](docs/checks.md) prepared from verified disclosures.

## Work with a text-based PDF

1. Copy the example template to `local/template.json` and place your PDF in `local/report.pdf`.
2. Remove `synthetic`, set `"source": "current"`, and add a top-level `"sources": {"current": {"url": "https://example.org/report.pdf"}}` with the actual public URL.
3. Update the company, reporting year, page numbers, labels, and column order. Keep only the checks you need. Verify the currency and scale of every amount.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-pdf.txt
.venv/bin/python -m finpeer.extract local/template.json local/report.pdf > local/data.json
python3 -m finpeer local/data.json
```

The extractor reads one document at a time. Each selected row must occupy one line with a unique label followed by whitespace-separated numbers. Missing or duplicate labels and unexpected column counts stop extraction. For scans and complex layouts, verify the cells manually and enter them in JSON.

## Interpreting the results

A match confirms arithmetic under the stated assumptions. A difference can arise from reporting scope, rounding, omitted movements, or extraction errors. Check each source page before sharing a report. FinPeer cannot establish transaction authenticity or provide an audit opinion.

Contributions are welcome. Use synthetic examples for issue reports and follow the [case study guidelines](CONTRIBUTING.md) for historical research.
