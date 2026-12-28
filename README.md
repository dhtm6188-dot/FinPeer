# FinPeer

English · [简体中文](README.zh-CN.md)

FinPeer checks whether numbers in an annual report agree across tables. Each check shows the calculation, cites the source page, and suggests what to verify next.

[Read the sample report](examples/report.md) · [Inspect the source table](examples/source.txt) · [Contribute a check](CONTRIBUTING.md) · [MIT license](LICENSE)

## Try it locally

Run these commands from the project root with Python 3.10 or later. The demo uses only the standard library and runs offline. All companies and figures in the examples are fictional.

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

Contributions are welcome. Please use synthetic examples in all public discussions and submissions.
