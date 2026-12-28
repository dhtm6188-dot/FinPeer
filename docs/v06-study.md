# Do text and independent market data improve financial screening?

On **153 new issuers**, the preselected combined model detected **1 of 14 cases** and flagged **1 of 139 provisional controls**. The frozen v0.5 hybrid detected no cases and flagged three controls. That is one additional detection and two fewer false alarms. The combined model still missed 13 cases.

[All counts](v06-counts.csv) · [Metric table](v06-table.md) · [Run the workflow](multisource.md) · [Enforcement directory](enforcement.md)

## Same issuers, five comparisons

| Hybrid inputs | Training issuers | Positive training labels | Hits | False alarms | Recall | False-positive rate |
|---|---:|---:|---:|---:|---:|---:|
| v0.5 financial baseline | 303 | 20 | 0/14 | 3/139 | 0.00% | 2.16% |
| Expanded financial data | 383 | 54 | 0/14 | 1/139 | 0.00% | 0.72% |
| Financial and narrative | 383 | 54 | 3/14 | 5/139 | 21.43% | 3.60% |
| Financial and market | 383 | 54 | 1/14 | 1/139 | 7.14% | 0.72% |
| **All three sources** | **383** | **54** | **1/14** | **1/139** | **7.14%** | **0.72%** |

The financial-plus-text variant had higher recall and more false alarms. The market variant and the combined model flagged the same two issuers. The test provides no evidence of an incremental classification gain from adding text to the market variant. The combined model removed all three old control alerts but added one new control alert. No model or threshold was changed after scoring.

The combined model had 50% precision and 53.21% balanced accuracy. Its ordinary accuracy of 90.85% equals always predicting no alert. Approximate Wilson 95% intervals are 1.3–31.5% for recall and 0.13–4.0% for false positives. With one additional detection, the direction of the change is much more informative than a claim of statistical superiority.

### Timing matters

| Test slice | Cases | Controls | v0.5 hits / false alerts | Combined hits / false alerts |
|---|---:|---:|---:|---:|
| FY2023 | 9 | 66 | 0 / 3 | 0 / 1 |
| FY2024 | 5 | 73 | 0 / 0 | 1 / 0 |

FY2024 has had less time for enforcement outcomes to become public. Undetected issues, future findings, selective issuer sampling and label delay can all change these estimates.

## Study design

- **Training.** The original 303 records were extended by 34 verified historical cases and 46 comparison issuers. The expanded fit uses FY2011–2020 filings. Case labels require a selected financial misstatement in an annual filing and an official record published by 31 December 2022. We rechecked the dates for the original positives. Unconfirmed training rows include issuers with later findings. The earlier sample was assembled retrospectively, and early fiscal years have different class proportions.
- **Calibration.** We reused the same 82 unlabeled FY2022 records and the same 95% upper-tail procedure for every hybrid. No test labels enter fitting, clipping, standardization or calibration. This procedure does not guarantee a 5% false-positive rate.
- **Test.** We selected a deterministic comparison pool and additional historical cases from the enforcement review. The 153 scored issuers were outside earlier project cohorts. We screened announcement titles for administrative penalties and checked target-year scope. An omission-only comparison candidate was removed before scoring. A confirmed case found in the comparison pool was labeled positive. The data combine annual releases available by June 30 following each fiscal year. Outcomes were assessed through 28 December 2026, separately from prediction. A control label means no matching finding was identified.
- **Coverage.** Of 294 new candidates, 233 were added to the study. Exclusions included 35 without a suitable archived version, one failed retrieval, 18 extraction or column problems, six scope decisions and one omission-only record. No unavailable report counts as a correct prediction. The two test years share one fitted model and no issuer is repeated.
- **What is frozen.** The baseline uses the earlier hybrid design and training set on this new test, not the v0.5 test results. All five runs reuse the same model parameters and hybrid weights. The four expanded variants share the same financial input plan. Their calibration thresholds differ because the model scores differ. The study is retrospective. Some case identities were known when choosing the cohort, and the outcome file was not held by an independent custodian.

The combined artifact digest is `eae4657a4d6ea448d9bde506c4d0f309f5ea9665e5f3a751fa33e37b8c0f2eb1`. This checks file integrity. It is not an external timestamp or proof against every possible source of leakage.

## Source coverage

| Partition | Financial rows | Management text | Market comparison | Separate Q3 checks |
|---|---:|---:|---:|---:|
| Fit | 383 | 379 | 328 | 66 |
| Calibration | 82 | 82 | 77 | 0 |
| Test | 153 | 153 | 151 | 58 |

We used [CNINFO](https://www.cninfo.com.cn/) filings, historical closes from [Tencent Finance](https://stockapp.finance.qq.com/) and the CSI 300 as a broad index. Adjustments, suspensions and later vendor changes can distort unadjusted returns. The market signal cannot authenticate a sale. Topic rates use contemporaneous management discussion, without learning a vocabulary over future documents.

**Two of 124** available cross-filing comparisons exceeded one yuan. The issuer explained one through a gross-to-net reclassification. In the other, a corrected quarterly filing reconciled to the annual figures. These are document-version findings. Neither affected scores or labels. Both filings come from the issuer, so this check supplies a separate filing date but no independent proof of cash receipt.

### Limits of isolation

The program checks dates, issuer IDs, supplied group IDs, report digests and identical numerical inputs. Group keys in this historical run use issuer codes. We did not fully resolve common ownership, mergers, renamed predecessors or business transfers. Archived files, current issuer lists and manual extraction may introduce selection or measurement errors. The collection is not a census of proven fraud. The aggregate replay cannot independently reconstruct private issuer-level inputs.
