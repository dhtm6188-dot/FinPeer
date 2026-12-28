# FinPeer-Claims · release 0.1

**125 statement–metric pairs from 66 FY2025 annual reports.** This evaluation set tests whether an explanation of operating cash flow states a direction for a specific consolidated accounting line. It does not label issuers as fraudulent.

[English paraphrases](claims.csv) · [Reference labels](reference.csv) · [Recorded model outputs](predictions.csv) · [Stress cases](stress.csv) · [Study](../../docs/v07-study.md)

## What each file contains

| File | Contents |
|---|---|
| claims.csv | One English paraphrase per source passage, repeated for each relevant target. The opaque group key links all tasks for one issuer. |
| reference.csv | Analyst reading, observed direction in the consolidated table and resulting three-way verdict. |
| predictions.csv | Direction codes from the original masked Chinese benchmark, including keyword and two-model agreement baselines. |
| stress.csv | 87 derived tests. Swap the table direction for a supported non-flat claim while keeping the statement and model answer fixed. |

A row can state that net operating cash flow rose because supplier payments fell. The two targets then have opposite directions. A statement that collections were faster does not by itself say more cash was received.

**Direction codes** are U for up, D for down, F for flat and X for no explicit comparable direction. The reference has 52 U, 37 D and 36 X readings. No current item has an F reference. The table and the interpretation agree on 87 pairs, disagree on two and leave 36 insufficient. The latter count as nonconflicts for binary false-positive rates and as their own class for three-way accuracy.

## Evaluation and reuse

Run at the repository root with the Python standard library.

```bash
python3 -m finpeer.claim_benchmark datasets/FinPeer-Claims
```

The public files allow independent metric replay. The model inputs were short Chinese passages with numerical values masked. The English paraphrases were prepared after the test to remove identifying details. They are not the original prompts. Do not describe a model rerun on translations as a replication of the Chinese run.

This is an evaluation-only release with one assistant annotation pass and no independent human adjudication. Keep all rows from an issuer and all stress variants of a parent in one partition. Never use reference.csv, predictions.csv, stress.csv or the table direction as prompt features. Once this set is used for prompt design, use unseen documents for the next evaluation.

Source filings are publicly disclosed annual reports from [CNINFO](https://www.cninfo.com.cn/). Raw PDFs, exact financial amounts, company mappings and original text are outside the repository. MIT covers the project's code. No rights to third-party filings are granted.
