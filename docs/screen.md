# Screening and evaluation

FinPeer assigns review priority using seven visible signals. **5–9 points** triggers an alert. **3–4** is a watch item and **0–2** is below the watch level. Only alerts count as positives in the default metrics. Scores are heuristic, not probabilities. The original four-condition rule remains available for comparison.

## Run a single screen

```bash
python3 -m finpeer examples/screen.json
python3 -m finpeer examples/screen.json --lang zh
```

Start with [the sample input](../examples/screen.json). Use consolidated annual amounts as decimal strings in yuan. For public data, remove the synthetic flag, provide `as_of` and dated `sources` at the top level and put `pages` alongside `inputs` in the `screen` section, following the [source conventions](checks.md). Supply mapped inputs manually. A template for flat PDF rows cannot infer company-specific reporting scope.

| Signal | Points | Condition |
|---|---:|---|
| Debt burden | 1 | Selected debt / assets ≥ 20% |
| Cash and borrowing | 2 | Cash / assets and debt / assets both ≥ 20% |
| Low implied yield with borrowing | 1 | Debt / assets ≥ 20% and implied deposit yield < 1.5% |
| Weak current conversion | 1 | Operating cash flow / net profit < 60% |
| Weak prior conversion | 1 | Same comparison using prior-year amounts and positive prior profit |
| Inventory concentration | 2 | Net inventory / assets ≥ 40% |
| Receivables growth | 1 | Trade receivables and notes ≥ 10% of assets and their growth exceeds revenue growth by more than 20 percentage points |

The three borrowing signals are deliberately related. High leverage and inventory can be typical for some industries. Always check the explanation before acting on a score.

- Use total assets and monetary funds at year end. Sum nonoverlapping short loans, current maturities, short-term debt instruments, long loans and bonds for `debt`.
- Use the magnitude of interest income in finance expenses divided by the average opening and closing immediately available bank deposits. Snapshot averages and different interest sources limit this proxy.
- Use current and comparative prior-year figures from the same filing. A prior loss or zero prior profit gives no prior conversion point. If the opening receivables or revenue denominator is zero, the growth comparison is unavailable and adds no point. Enter a zero only when the underlying value is known.
- Nonpositive current net profit, zero total assets or zero average deposits leave the record unscored. Missing required fields or malformed numbers stop the run. Do not treat unscored issuers as clean.

## Evaluate labeled records

```bash
python3 -m finpeer.benchmark examples/benchmark.json
python3 -m finpeer.benchmark examples/benchmark.json --calibrate
python3 -m finpeer.replay docs/benchmark.csv
```

The first two commands use a small **fictional** dataset for testing. Each record needs a stable, distinct issuer ID, `split` (validation, test or confirmation), a boolean `positive` label and the same `inputs` as a single screen. Keep one record per issuer. The CLI returns confusion counts, accuracy, recall, precision, false-positive rate, balanced accuracy and skipped IDs. A partition needs both outcome classes.

Calibration selects a cutoff from validation labels only, then evaluates test records at that cutoff. Run confirmation separately without calibration. The procedure rejects overlapping IDs within a file. Maintain an issuer register across separate runs. The last command reproduces [the published benchmark](benchmark.md) from aggregated counts.
