# Kangmei Pharmaceutical · a historical case study

[Run the checks](../../README.md) · [View all 13 results](report.md) · [Inspect the inputs](case.json) · [Check definitions](../../docs/checks.md)

**What could a reader have questioned on 26 April 2018?** The originally filed 2017 accounts showed cash at 49.70% of assets and selected interest-bearing debt at 39.55%. The estimated financing cost exceeded the implied deposit yield by 4.20 percentage points. Both 2016 and 2017 meet the four conditions for review.

This is a retrospective exercise. We chose the thresholds after learning the outcome. This single case cannot show how often FinPeer would detect misstatements or raise false alarms.

## Reproduce it offline

Run these commands at the repository root with Python 3.10 or later.

```bash
python3 -m finpeer examples/kangmei/case.json
python3 -m finpeer examples/kangmei/case.json --lang zh
```

The JSON contains selected figures manually transcribed from public filings. It includes only sources available by the cutoff. The CLI reads neither this page nor the later evidence below.

## What to investigate

In June 2017 the company issued two 270-day financing instruments of CNY 1.5 billion each at 5.16% and 4.99%. The interim report lists CNY 28.52 billion of immediately available bank deposits at June 30. Compare the [issuance terms on page 116](https://static.cninfo.com.cn/finalpage/2017-08-29/1203890809.PDF#page=116) with the [cash note on page 131](https://static.cninfo.com.cn/finalpage/2017-08-29/1203890809.PDF#page=131). A useful follow-up would request daily account balances, restrictions, entity-level cash budgets and direct bank confirmations. The June 30 balance includes any unspent proceeds.

The [cash flow reconciliation](report.md) shows zero residual after disclosed restrictions in both years. The reported balances can agree arithmetically even when they require independent verification.

## A possible false positive

The [2016 production table, page 27](https://static.cninfo.com.cn/finalpage/2017-04-20/1203334576.PDF#page=27) contains three rows for self-manufactured drugs counted in 粒. One reports groups of 10,000 and two report individual pieces. The [2017 table, page 30](https://static.cninfo.com.cn/finalpage/2018-04-26/1204793690.PDF#page=30) shows one row in groups of 10,000.

| Proposed opening balance | Difference from reported closing stock |
| --- | ---: |
| Use only the row denominated in groups of 10,000 | 542,400 pieces |
| Include the other two rows of 45,610 and 496,787 pieces | 3 pieces |

The tolerance of 50 pieces is half of the smallest displayed increment of 100 pieces. Combining the three rows also reproduces the reported year-over-year changes in production (−61.48%), sales (−53.41%) and ending stock (−52.48%). This supports the proposed grouping but does not independently verify product identity.

## Other findings and limits

- The interim and annual reports give different February dates for receipt of the same CP001 proceeds. A transcription error is possible.
- REV-01 computes 8.23% against 8.22% disclosed. Confirm how the issuer defined total sales.
- CF-01 leaves a simplified inventory adjustment difference of CNY 558.45 million. [Transfers into investment property](https://static.cninfo.com.cn/finalpage/2018-04-26/1204793690.PDF#page=164) and [changes in consolidation](https://static.cninfo.com.cn/finalpage/2018-04-26/1204793690.PDF#page=208) require further reconciliation. This difference cannot quantify a misstatement.

## Source map

Figures use the consolidated accounts as originally published. The analyst included short-term loans, commercial paper, current maturities, noncurrent loans and noncurrent bonds. A blank debt line with no balance is entered as zero. The 2016 restricted-cash figure sums only five cash restrictions and excludes pledged receivables.

| Source | Balance sheet and debt | Interest | Profit, cash flow and restrictions |
| --- | --- | --- | --- |
| [FY2016](https://static.cninfo.com.cn/finalpage/2017-04-20/1203334576.PDF) | pp. 85–86, 149 | p. 159 | pp. 91, 164–165 |
| [FY2017](https://static.cninfo.com.cn/finalpage/2018-04-26/1204793690.PDF) | pp. 99–100, 180–181 | p. 196 | pp. 107, 203–206 |

## Subsequent evidence excluded from the calculations

1. **18 October 2018.** The [company's clarification](https://static.cninfo.com.cn/finalpage/2018-10-18/1205511072.PDF) cited investment plans, liquidity needs and access to financing.
2. **30 April 2019.** A [correction, PDF page 5](https://static.cninfo.com.cn/finalpage/2019-04-30/1206168283.PDF#page=5) revised reported 2017 monetary funds from CNY 34.15 billion to CNY 4.21 billion.
3. **13 May 2020.** In [administrative penalty decision No. 24 of 2020](https://www.csrc.gov.cn/csrc/c101928/c1042341/content.shtml), the China Securities Regulatory Commission found that Kangmei had overstated 2017 monetary funds by CNY 29,944,309,821.45. It also found overstatements of revenue and interest income. These are regulatory findings about historical filings. FinPeer did not infer the amounts.
