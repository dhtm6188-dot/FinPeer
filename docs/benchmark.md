# Historical benchmark · v0.3.0

**On the fresh confirmation set, FinPeer flagged four of seven cases and three of 30 controls.** The previous rule flagged nobody in that set. The new rule found more cases at the cost of more false alarms. It met a 10% sample false-positive budget exactly. There is substantial uncertainty about the rate outside this sample.

[Grouped counts](benchmark.csv) · [Scoring method](screen.md) · [Implementation](../finpeer/screen.py)

## Reproduce the metrics

```bash
python3 -m finpeer.replay docs/benchmark.csv
```

The CSV gives counts by partition, label, score and legacy alert. This reproduces the metrics without disclosing individual control outcomes. It does not reproduce the extraction of raw filings. The separate [synthetic dataset](../examples/benchmark.json) exercises the end-to-end scoring API.

## How the cutoff changed

| Stage | Rule | TP | FN | FP | TN | Recall | False positive rate |
|---|---|---:|---:|---:|---:|---:|---:|
| Development | v0.2 | 0 | 4 | 0 | 11 | 0% | 0% |
| Validation | ≥3 | 2 | 1 | 0 | 16 | 66.7% | 0% |
| First test | v0.2 | 0 | 8 | 1 | 31 | 0% | 3.1% |
| First test | ≥3 | 5 | 3 | 7 | 25 | 62.5% | 21.9% |
| First test, exploratory | ≥5 | 3 | 5 | 2 | 30 | 37.5% | 6.25% |
| Confirmation | v0.2 | 0 | 7 | 0 | 30 | 0% | 0% |
| Confirmation | ≥5 | 4 | 3 | 3 | 27 | 57.1% | 10% |

1. We used 15 previously studied issuers for development. Kangmei was excluded because it motivated the original screen.
2. On validation, we tried integer thresholds from 3 to 8. We maximized recall subject to an observed false-positive rate at most 10%, breaking ties by fewer false positives and then a stricter threshold. If all feasible candidates miss every case, the implementation takes the lowest threshold among those tied for fewest false positives.
3. The selected three-point threshold missed the budget on the first test. After inspecting those results we raised the alert threshold to five. This makes the first test part of model selection. The five-point threshold also missed all three validation cases.
4. We froze the score and five-point threshold before scoring another group of companies. Only the confirmation set evaluates that choice on fresh issuers. No further adjustments were made to the scoring rule.

### What did the final test show?

| Measure | Legacy rule | Five-point rule |
|---|---:|---:|
| Accuracy | 81.1% | 83.8% |
| Balanced accuracy | 50.0% | 73.6% |
| Precision | Undefined | 57.1% |
| Recall | 0% | 57.1% |
| False positive rate | 0% | 10.0% |

The Wilson 95% intervals for the new rule are **25.0–84.2% for recall** and **3.5–25.6% for false positives**. A single additional false positive would raise the observed rate to 13.3%. The control group is small and purposively selected. These intervals cannot correct selection bias or imperfect labels. Precision depends on the case prevalence and should not be projected to the entire market.

## Sampling and outcome definitions

We considered 100 additional Chinese listed issuers, each in one partition. We selected one fiscal year per issuer from 2016–2018 and included prior-year comparative figures from that same report. Each of 20 groups started with one enforcement case and four broadly comparable controls. Industries include materials, electronics, healthcare, retail, construction, steel, communications and property. The matching is approximate and does not control for size or leverage.

- Cases require an official finding that covers financial misstatement in the target year. Controls are provisional negatives. We reviewed audit opinions and searched issuer announcements for relevant administrative penalties. Undetected problems and subsequent findings remain possible.
- We excluded two withdrawn filings without eligible replacements by June 30 of the following year, one narrative-only misstatement and one loss-making control with undefined cash conversion. This leaves **96 new scored issuers** and **111 including development**. One validation control had an unmodified opinion with an emphasis paragraph.
- We used consolidated public report figures, including updates available by that June cutoff. The inputs were extracted and manually mapped. Debt covers short loans, current maturities, identifiable short-term financing paper, long loans and bonds. Availability, interest and maturity classifications can vary. One first-test control used interest receipts as a proxy because the expense note presented net interest. Excluding that row gives 6/31 false positives at three points and 1/31 at five. It does not affect confirmation.
- This retrospective design uses known outcomes and public filings. It measures historical discrimination, not advance warning time. Some signals reflect sector structure, such as inventory-heavy property development. Controls that trigger a review are not accused of misconduct.

## Confirmation case sources

These decisions identify the historical outcomes used as labels. A model score is separate from the regulator's findings.

| Historical issuer | Fiscal year | Source | Five-point alert |
|---|---:|---|---|
| Fushun Special Steel | 2016 | [CSRC decision](https://www.csrc.gov.cn/csrc/c101928/c1042362/content.shtml) | No |
| Aerospace Communications | 2017 | [CSRC decision](https://www.csrc.gov.cn/csrc/c101928/c7412259/content.shtml) | Yes |
| Zhongli Group | 2017 | [CSRC decision](https://www.csrc.gov.cn/csrc/c101928/c7491493/content.shtml) | Yes |
| Yijian | 2017 | [CSRC decision](https://www.csrc.gov.cn/csrc/c101928/c7402396/content.shtml) | No |
| Soling | 2017 | [CSRC decision](https://www.csrc.gov.cn/csrc/c101928/c1416721/content.shtml) | Yes |
| Xinlun Technology | 2017 | [CSRC decision](https://www.csrc.gov.cn/csrc/c101928/c1042343/content.shtml) | Yes |
| Tianye | 2016 | [CSRC decision](https://www.csrc.gov.cn/csrc/c101928/c1042397/content.shtml) | No |
