# Reproduce the evidence workflow

[Historical comparison](v06-study.md) · [Model parameters and financial fields](ml.md) · [Evidence extraction](../finpeer/evidence.py)

The default single-report and industry commands remain unchanged. The following optional experiment uses the v0.5 Python dependencies. Start in the repository root and choose a new directory.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-ml.txt
.venv/bin/python -m finpeer.evidence_demo local/v06
.venv/bin/python -m finpeer.multisource predict local/v06/plan.json local/v06/evidence.json local/v06/predictions.json
.venv/bin/python -m finpeer.multisource evaluate local/v06/predictions.json local/v06/labels.json
```

The demo is fictional. On macOS XGBoost may need libomp. For the published count replay, only Python is required.

```bash
python3 -m finpeer.evidence_replay docs/v06-counts.csv
```

### Inputs and safeguards

Use the [temporal plan format](ml.md). Only the training split can contain outcomes. The second input is a JSON object keyed by issuer. Each issuer supplies the annual version's `source_sha256` and one of `text` (line-preserving annual text) or `rates` (a cached vector with the six approved names). No learned vocabulary or entity names enter the model. Cached values are trusted, so preserve their extraction log and verify the original documents separately.

- **Management discussion.** Chinese section headings identify the narrative and skip contents-page entries. Stop at the next recognized section or 28,000 Han characters. Under 300 Han characters returns missing. Remove lines containing explicit investigation or enforcement terms. Compute collection, financial distress, inventory and uncertainty term counts per 1,000 Han characters, numerical density and the share of repeated sentences. Rules for Chinese headings do not automatically generalize to other filing languages.
- **Market evidence.** Optional `market` contains issuer, fiscal year and two arrays of [ISO date, positive unadjusted close] pairs named `closes` and `index`. Both series must be strictly chronological within the fiscal year. At least 120 common dates spanning Q1 to Q4 are required. Features are log return relative to the index, maximum drawdown, daily log-return dispersion and the gap between log sales growth and relative return. Align prices and currency conventions before loading.
- **Quarterly check.** Optional `q3` carries issuer, fiscal year, separate source digest, publication date, four annual-table quarters and independently filed nine-month revenue. Enter amounts as yuan strings. The filing must be published in fiscal Q4 before the annual report. The four quarterly amounts must first reconcile to annual revenue. A mismatch with the separately filed nine-month amount is kept outside all predictors. Check corrections, restatements and scope changes first.
- **Fitting.** The four expanded variants differ only in feature blocks. Each uses the same v0.5 Hybrid recipe. Imputation, clipping and scaling use training observations only. The fifth historical comparison runs `finpeer.experiment` on the original training rows with the same calibration and test companies. The evaluation command compares all four expanded variants after joining the full outcome file.

The digest binds the prediction bundle to the plan and evidence inputs. It cannot establish the accuracy of vendor timestamps, cached rates or the absence of undisclosed ownership links. Do not publish private filings or individual control scores.
