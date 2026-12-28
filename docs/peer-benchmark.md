# Can industry thresholds reduce false alarms?

**The fresh evaluation showed no reduction.** In a holdout of 73 issuers, both rules flagged one of eight historical cases and one of 65 provisional controls. Eight scores changed, but no binary decision changed. Both missed seven cases. We therefore kept the fixed rule as the default and made peer review optional.

[Grouped outcomes](peer-results.csv) · [Rule definitions](industry.md) · [Previous benchmark](benchmark.md)

## Paired results

| Panel | Eligible | Fixed recall | Adaptive recall | Fixed FPR | Adaptive FPR |
|---|---:|---:|---:|---:|---:|
| Pilot | 130 | 0/10 | 2/10 | 5/120 | 5/120 |
| Pilot property stress panel | 12 | 1/1 | 1/1 | 7/11 | 1/11 |
| **Fresh holdout** | **73** | **1/8** | **1/8** | **1/65** | **1/65** |
| Fresh property stress panel | 10 | — | — | 5/10 | 5/10 |

The property stress panels are separate from the main comparisons. The fresh property panel contains only controls, so recall is undefined. Combining the pilot and holdout would overstate the evidence for improvement.

On the fresh main panel, accuracy was 89.04%, balanced accuracy 55.48%, recall 12.50%, precision 50% and false-positive rate 1.54% for both rules. Predicting no alerts would already achieve 89.04% accuracy. Approximate 95% Wilson intervals are 2.24–47.09% for recall and 0.27–8.21% for false positives. With one baseline false alarm there was very little room for improvement. No change in this sample cannot establish equivalent performance elsewhere.

## Development and evaluation

- The v0.3 cases informed development. We screened **246 additional issuers**. Each issuer appears once and none appeared in the previous evaluation. The pilot covered 12 broad industry groups plus property, and the holdout covered eight groups plus property. Groups are manually matched by business activity and fiscal year. Examples include medical distribution, engineering, environmental services, farming, communications, and industrial equipment.
- The first pilot adjusted only debt, inventory and conversion thresholds. It removed six property false positives but also suppressed the one property case. It missed all ten main pilot cases. After observing this we added a cash threshold, an exceptional-cash safeguard and a receivables exception. The table shows the revised rule on all four panels. Pilot outcomes reflect these design choices.
- We locked the revised rule before scoring the second wave of new issuers. Each panel uses its own peers. The study is retrospective. Issuer selection used known historical outcomes. A positive means a regulatory finding of a financial misstatement for that fiscal year. Neither model reads these labels during scoring.
- We used fiscal years 2017, 2018, 2020 and 2022, with Chinese consolidated filings available by June 30 following each reporting year. Inputs were mapped from public reports, with manual checks for column placement, parentheses, reporting units and debt notes. Comparisons use the same inputs for both methods. Missing balances and rounding, interest definitions, consolidated scope and manual mappings can affect scores.
- Eight filings lacked an eligible version at the cutoff. Three lacked comparable deposit columns and one enforcement finding concerned a different disclosure. Nine additional issuers, including one case, had nonpositive current profit. We did not count exclusions as correct decisions. There were **225 paired observations**, including 22 property observations. The fresh main panel started with 80 candidates and lost four versions and three loss-making issuers.
- Control checks included audit opinions and searches of issuer announcements for relevant penalties. The labels are provisional. When a matching enforcement finding was identified we treated that issuer as a case, regardless of the initial sampling role. This was a purposive sample, not a market-wide or randomized survey.

## Reproduce the paired counts

```bash
python3 -m finpeer.peer_replay docs/peer-results.csv
```

The CSV records each combination of panel, outcome class, fixed decision and adaptive decision. A one denotes an alert. Aggregate counts preserve individual control confidentiality. They reproduce the performance statistics but do not permit an independent reconstruction of the inputs.

## Holdout case labels

The links document historical findings. The only flagged case in this panel was [Poten Environment](https://www.csrc.gov.cn/beijing/c105546/c7461176/content.shtml). Both rules missed the remaining seven cases.

| Issuer | Year | Evidence |
|---|---:|---|
| Hengbao | 2017 | [Published enforcement notice](https://static.cninfo.com.cn/finalpage/2023-12-15/1218621731.PDF) |
| Poten Environment | 2017 | [Beijing regulator](https://www.csrc.gov.cn/beijing/c105546/c7461176/content.shtml) |
| Chuying Agro-Pastoral | 2017 | [CSRC](https://www.csrc.gov.cn/csrc/c101928/c6952752/content.shtml) |
| Red Phase | 2017 | [Xiamen regulator](https://www.csrc.gov.cn/xiamen/c104102/c7472058/content.shtml) |
| UniStrong | 2018 | [CSRC](https://www.csrc.gov.cn/csrc/c101928/c7412272/content.shtml) |
| Hainan Poly Pharm | 2022 | [CSRC](https://www.csrc.gov.cn/csrc/c101928/c7547779/content.shtml) |
| Shanghai Electric | 2020 | [Shanghai regulator](https://www.csrc.gov.cn/shanghai/c103864/c7515419/content.shtml) |
| Taiyuan Heavy Industry | 2020 | [Shanxi regulator](https://www.csrc.gov.cn/shanxi/c103684/c7605864/content.shtml) |
