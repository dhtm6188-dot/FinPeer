# FinPeer

English · [简体中文](README.zh-CN.md)

FinPeer checks annual reports and shows which financial signals deserve a closer look. **v0.4.0 adds optional industry thresholds.** Compare each issuer with other firms in the same industry and fiscal year, see which points changed, and measure false alarms side by side.

[Peer comparison](examples/peers.md) · [How the thresholds work](docs/industry.md) · [Paired benchmark](docs/peer-benchmark.md) · [Contribute](CONTRIBUTING.md) · [MIT](LICENSE)

## Start here

Run from the project root with Python 3.10 or later. These examples use the standard library and work offline.

```bash
python3 -m finpeer.industry examples/peers.json --metrics --format md
python3 -m finpeer.peer_replay docs/peer-results.csv
```

The first command uses [synthetic data](examples/peers.json). The second reproduces historical results from grouped counts. For unlabeled filings, omit `--metrics`. Add `--lang zh` for a Chinese Markdown report.

### Did peer comparisons help?

In a fresh test of 73 companies, both approaches flagged **one of eight cases and one of 65 controls**. Eight scores changed without changing the alert decisions. The pilot improvement in property did not repeat in a new control group. The fixed score remains the default while we gather more evidence. [See the full comparison and exclusions](docs/peer-benchmark.md).

### Check one report

```bash
python3 -m finpeer examples/screen.json
```

The [fixed scoring guide](docs/screen.md) explains the nine-point scale. The [v0.3 benchmark](docs/benchmark.md) used a different sample. Compare versions within the same panel.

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
