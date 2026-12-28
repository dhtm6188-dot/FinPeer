# FinPeer

[**Open FinPeer Web →**](https://dhtm6188-dot.github.io/FinPeer/)　·　[Model demo](https://dhtm6188-dot.github.io/FinPeer/#demo)　·　[Web guide](docs/web.md)

**v0.8.0** brings report review to the browser. Drop a text-based Chinese annual report into the workspace, confirm the fiscal year and inspect the results with page links. Start with a sample or use your own API key. The PDF stays on your device. Cloud review requires confirmation of the masked excerpts and destination.

English · [简体中文](README.zh-CN.md)

**Do the numbers support the explanation?** FinPeer links Chinese annual report statements to financial tables. Bring your own API key or start offline. The model reads the text. FinPeer checks the numbers locally and cites the source pages.

[Compare two API results](docs/api-demo.md) · [Connect your model](docs/providers.md) · [Review a PDF](docs/claim-review.md) · [FinPeer-Claims](datasets/FinPeer-Claims/README.md) · [Study](docs/v07-study.md)

## Try it without a key

Run from the repository root with Python 3.10 or later.

```bash
python3 -m finpeer.claim_review demo
```

The demo replays recorded predictions on 125 statement–metric pairs from 66 FY2025 reports. It shows where the models agree, disagree or lack sufficient evidence.

| API model | Correct verdicts | Conflicts found | False alarms |
|---|---:|---:|---:|
| GPT-6 Luna | 99/125 (79.2%) | 2/2 | 2/123 |
| DeepSeek Flash | 108/125 (86.4%) | 1/2 | 0/123 |

Only two pairs were labeled as conflicts and one is ambiguous. These results measure reading accuracy. Neither a match nor a disagreement establishes fraud.

## Use your own API

Choose a preset or point the custom adapter at an HTTPS Chat Completions endpoint. Set your own credentials in the environment. No code changes are required. Start with the [setup guide](docs/providers.md) and [configuration template](examples/provider.env.example). Cloud requests require explicit opt-in and a budget.

## Replay the full benchmark

```bash
python3 -m finpeer.claim_benchmark datasets/FinPeer-Claims
```

The issuer-level replay produced two extra false alarms. A shared model error accounted for the only additional hit. The reviewer is therefore separate from the default company score.

## Earlier evidence workflow · v0.6

FinPeer checks annual reports and helps reviewers trace financial signals to their sources. **v0.6.0** adds management discussion features, market comparisons, a separate quarterly filing check and a 20-year enforcement index.

[Evidence workflow](docs/multisource.md) · [Historical results](docs/v06-study.md) · [Enforcement coverage](docs/enforcement.md) · [Contribute](CONTRIBUTING.md) · [MIT](LICENSE)

## What did the additional evidence change?

On 153 new issuers, the combined model flagged **1 of 14 cases and 1 of 139 controls**. The original hybrid flagged no cases and three controls. The text variant found three cases but generated five false alarms. Thirteen cases still went undetected by the combined model. The default rules remain unchanged.

Replay the published counts offline with Python 3.10 or later.

```bash
python3 -m finpeer.evidence_replay docs/v06-counts.csv
```

See the [full comparison](docs/v06-table.md) or [train on synthetic data](docs/multisource.md). The [CSRC index](docs/decisions.csv) aggregates public listings by year and office. A search lead requires human verification before it becomes a training label.

## Earlier seven-method benchmark · v0.5

[Historical results](docs/ml-benchmark.md) · [Run the experiment](docs/ml.md) · [Compare all methods](docs/ml-tables.md) · [Contribute](CONTRIBUTING.md) · [MIT](LICENSE)

### What did machine learning add?

On 104 held-out reports that both methods could score, the primary hybrid flagged one of six known cases and none of 98 controls. The default rule flagged no cases and two controls. On the wider 139-company test, the hybrid still missed 12 of 14 cases. The small sample limits the conclusion.

| Stage | Issuers | Role |
|---|---:|---|
| FY2016–2018 | 303 | Fit models and preprocessing |
| FY2022 | 82 | Set thresholds without labels |
| FY2023 | 139 | Save predictions before joining labels |

Use Python 3.10+ from the project root to replay published rates without any packages.

```bash
python3 -m finpeer.ml_replay docs/ml-results.csv
```

For training, install the [optional dependencies](requirements-ml.txt) and follow the [offline synthetic example](docs/ml.md). The fixed rules remain the default for single reports.

## Compare peers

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
