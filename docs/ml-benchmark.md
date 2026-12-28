# FY2023 holdout · seven approaches to annual report screening

**On 104 issuers eligible for both the default fixed screen and Hybrid, Hybrid flagged one of six cases and none of 98 controls. The fixed screen flagged no cases and two controls.** That is one additional detection and two fewer false alarms. Five of six cases still went undetected.

[All confusion matrices](ml-tables.md) · [Grouped counts](ml-results.csv) · [Method and leakage checks](ml.md)

## A common comparison

The intersection of all seven methods contains 95 issuers. The six known cases and 89 provisional controls are identical in every row.

| Method | Cases flagged | False alerts | Recall | False-positive rate |
|---|---:|---:|---:|---:|
| Fixed rule, v0.4 default | 0/6 | 2/89 | 0% | 2.25% |
| Adapted Beneish M-score | 4/6 | 34/89 | 66.67% | 38.20% |
| Logistic regression | 0/6 | 0/89 | 0% | 0% |
| Random forest | 1/6 | 1/89 | 16.67% | 1.12% |
| XGBoost | 1/6 | 2/89 | 16.67% | 2.25% |
| Isolation Forest | 0/6 | 6/89 | 0% | 6.74% |
| Hybrid, primary comparison | 1/6 | 0/89 | 16.67% | 0% |

The M-score used a fixed threshold. Learned methods used separate calibration cutoffs. The operating points differ. These figures do not rank the underlying models at equal false-positive rates. The optional v0.4 industry screen requires defined peer groups and was not used as the default baseline.

## Coverage changes the interpretation

The fixed screen abstained on 35 reports, including eight cases, because of nonpositive net income or unavailable denominators. The M-score had sufficient data for 129 reports. Neither abstention was counted as a correct decision. On the 104 comparable reports, Wilson 95% intervals for Hybrid were 3.0–56.4% for recall and 0–3.8% for the false-positive rate.

On all **139** held-out issuers, Hybrid and random forest each detected **2/14** known cases and flagged **1/125** controls. Hybrid missed 12 cases. The observed recall was 14.29% (Wilson 95% interval 4.0–39.9%) and the false-positive rate was 0.80% (0.14–4.39%). Accuracy was 90.65%, compared with 89.93% if every issuer were left unflagged. Precision depends on the deliberately enriched case prevalence. These data do not establish a reliable improvement across the market.

## Population and timeline

| Partition | Fiscal years | Issuers | Last permitted date | Use |
|---|---|---:|---|---|
| Fit | 2016–2018 | 303 | 2022-12-31 | Train on 20 cases known by the label cutoff and 283 provisional negatives |
| Calibration | 2022 | 82 | 2023-06-30 | Set thresholds without outcome labels |
| Test | 2023 | 139 | 2024-06-30 | Score before joining the test outcomes |

The experiment covers 524 distinct issuer codes. The 221 calibration and test issuers were new to this project. We used early observations from prior studies for training. Seventeen issuers with later findings or unavailable early label dates were treated as unconfirmed at the training cutoff. This reproduces label delay and introduces noisy negatives. No outcomes from the later partitions were used for training.

From the exchange disclosure archive we sampled 100 calibration candidates and 145 test candidates using a deterministic ordering of eligible stock codes. We added 14 known FY2023 cases for retrospective evaluation. We selected the earliest matching Chinese annual filing available in the January–June window with withdrawn and summary files excluded. Of 259 candidates, 26 had no eligible report in the query, 11 lacked reliably extracted balance or deposit fields and one was a financial institution. The dataset uses consolidated annual figures and prior-year comparisons from the same document. Some tables and units required manual mapping.

The test labels were assembled from public regulatory findings and issuer notices through 2026-12-28. For example, records include [Jiangsu Wuzhong](https://www.csrc.gov.cn/csrc/c101928/c7598059/content.shtml) and [Huluwa Pharmaceutical](https://www.csrc.gov.cn/hainan/c104738/c7646296/content.shtml). Controls were screened using issuer administrative-penalty announcements and remain provisional. Absence of an identified finding does not certify clean accounts.

## What was isolated, and what remains uncertain

- We specified Hybrid and its weights before evaluating holdout scores. Its cutoff was 0.553364 rounded, from the 79th smallest of 82 unlabeled scores. We did not select the best-looking test method or tune again after evaluation.
- Publication windows, issuer codes, source digests and numerical input fingerprints are disjoint. We used the issuer code as the group key. We did not reconstruct all ownership, affiliate or predecessor relationships.
- Only accounting ratios enter model training. Preprocessing is fitted on the training rows. The scoring command accepts no outcome file. The evaluation command verifies the saved artifact and requires exact label coverage. The recorded prediction digest is `dedfb4676b12812e7844e5b690136591b3accbf49f4a855a821d5d41da1b6f0b`.
- This was a retrospective study with known cases selected for evaluation. The filing archive, current security master and previous sample selection can create survivorship and selection bias. Historical publication metadata cannot prove that all archived versions were unchanged. The digest is a reproducibility check, not an independent timestamp. Possible label errors and the small number of confirmed cases limit generalization.

## Recompute the published rates

```bash
python3 -m finpeer.ml_replay docs/ml-results.csv
```

Public data contain confusion counts only. The [synthetic workflow](ml.md) exercises fitting and evaluation independently of the historical sample. The actual feature rows, fitted scores, and control identities are excluded from this repository.
