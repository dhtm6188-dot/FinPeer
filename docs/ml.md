# Run the optional machine learning experiment

[Historical results](ml-benchmark.md) · [Metric tables](ml-tables.md) · [Implementation](../finpeer/experiment.py)

The default FinPeer commands and the historical metric replay still use the Python standard library. The optional experiment runs offline after installation. Use Python 3.10–3.12 for the pinned packages. On macOS, XGBoost may need the OpenMP runtime (`brew install libomp`).

## Quick start with fictional data

From the repository root, choose a new directory for each experiment.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-ml.txt
.venv/bin/python -m finpeer.ml_demo local/demo
.venv/bin/python -m finpeer.experiment predict local/demo/plan.json local/demo/predictions.json
.venv/bin/python -m finpeer.experiment evaluate local/demo/predictions.json local/demo/labels.json
```

The demo generates arbitrary labels for testing. Its metrics have no empirical meaning. Keep private files under the ignored `local/` directory.

## Prepare a real plan

Use the generated plan as a template. The top-level keys are `cutoffs`, `train`, `calibration`, and `test`. The three ISO cutoff dates define strictly increasing publication windows. Each fiscal year must precede the filing year and all fiscal years in the next split must be later. Use annual filings only.

| Field | Meaning |
|---|---|
| `issuer` | Stable issuer identifier, independent of name changes or delisting |
| `group` | Stable economic group ID. Supply a verified alias and parent mapping if available. |
| `year`, `published` | Integer fiscal year and publication date of the specific filing version |
| `source_sha256` | SHA-256 of the original file, lowercase hexadecimal |
| `inputs` | The 15 [fixed-screen](screen.md) amounts as decimal strings in yuan |
| `positive`, `label_as_of` | Training only. A boolean and the date of the label snapshot, no later than the training cutoff. |
| `beneish` | Optional test-only accounting fields, used only by the M-score comparator |

The program rejects duplicate issuer or group identifiers, source digests, and identical financial input vectors, including equivalent decimal spellings. It rejects labels in calibration and test records, unexpected financial features and out-of-window dates. It cannot discover an undisclosed affiliation, authenticate a user-supplied date, or recognize a later restatement mislabeled as an original filing. Review the data lineage independently.

Use one row per economic group. Ensure a financial field was available at the corresponding cutoff. Do not feed identifiers, source metadata, enforcement terms, audit outcomes, post-event corrections or label dates to the models. Test labels live in a separate JSON array containing `issuer`, boolean `positive` and ISO `label_as_of` for the outcome snapshot after the test cutoff. All test IDs must join exactly once.

## What the commands do

1. **Predict.** Fit imputation medians and 2nd/98th percentile bounds on training observations alone. Standardize logistic inputs using training means and variances. Fit the models. Use only the independent unlabeled calibration cohort to set each learned method's threshold. Write predictions to a new file with the plan digest, package versions, thresholds, preprocessing statistics and an integrity digest.
2. **Evaluate.** Verify the prediction digest, then join the separate outcomes. Report confusion matrices, recall, false-positive rate, precision, accuracy and balanced accuracy on each available panel. Null precision means no alerts. A digest detects accidental changes. It does not prevent someone with write access from rerunning an experiment or replacing both a file and its digest.

For a prospective study, have a different custodian hold the outcome file and timestamp the prediction digest before releasing outcomes. Changing a feature or decision rule after inspecting results requires a new holdout.

## Model definitions

The 16 predictors are cash/assets, debt/assets, interest income over mean available deposits, current profit, cash flow and accruals divided by assets, prior cash flow and accruals divided by current assets, net margin, asset turnover, sales growth, the receivables versus sales growth gap, inventory/assets, receivables/assets, interest income/assets and prior net margin. Zero average deposits and zero opening receivables yield missing ratios. Missing amounts are rejected. All learned models use seed 503.

- Logistic regression uses balanced class weights and C = 0.2.
- Random forest uses 400 trees, balanced weights, depth 5 and minimum leaf size 4.
- XGBoost uses 120 depth-2 trees, learning rate 0.04, minimum child weight 3, row sampling 0.85, column sampling 0.8 and the training negative/positive ratio as the positive weight.
- Isolation Forest uses 300 trees. Higher negative sample scores indicate higher anomaly priority.
- Hybrid combines 30% logistic, 30% random forest, 25% XGBoost and 15% of the nine-point fixed score divided by nine. Its rule contribution is zero when the rule abstains. Weighted outputs are ranking scores, not fraud probabilities.

For each learned method use the ascending calibration score at one-based rank `ceil(0.95 × (n + 1))` with at least 19 observations. Alert only for a strictly higher score. This targets an upper tail of a mixed population. It does not control false positives under changing populations.

### Accounting comparator

The adapted eight-variable Beneish M-score uses the coefficients in the [earnings manipulation literature](https://diyinvestor.de/wp-content/uploads/2024/09/Beneish-M-Score-paper-1999.pdf) and a fixed −2.22 screening line. Inputs use net trade receivables, gross margin, the asset share excluding current assets and net fixed assets, sales growth, depreciation relative to depreciation plus net fixed assets, combined selling and administrative expenses over sales, total liabilities/assets, and consolidated net income less operating cash flow over assets. The filing proxies for income, depreciation and leverage may differ from vendor implementations. The method abstains on incomplete inputs or undefined denominators. See `beneish()` for exact formulas.
