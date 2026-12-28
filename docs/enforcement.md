# Twenty calendar years of CSRC enforcement listings

The study indexed the [CSRC administrative penalty directory](https://www.csrc.gov.cn/csrc/c101928/common_list.shtml?channelid=28de6b87eda140cb93de4dd10d11867d) and the administrative penalty channels of all 36 regional offices linked by the regulator. The window is **1 January 2007 through 28 December 2026**, using the official listing publication date. The last year is partial.

[Download year-by-office counts](decisions.csv) · [Classification code](../finpeer/decisions.py)

The 37 channel listings returned 5,262 items before the date filter. The resulting **5,020 distinct links** include notices concerning individuals, intermediaries and conduct other than financial reporting. We used available HTML and extracted readable text from 190 attachments. No personal dossiers or enforcement texts are in the public repository.

| Mutually exclusive routing status | Links |
|---|---:|
| Review queue, with annual report and accounting terms | 1,068 |
| Other readable text | 3,809 |
| Repeated normalized body | 11 |
| Short or missing body | 86 |
| Other or preliminary title | 46 |

A review flag is only a search lead. The same company can appear in several decisions and one decision can cover several years. Confirm the issuer, target fiscal year, type of filing and exact finding before creating a case label. Check whether a decision addresses only an auditor, a quarterly report, a transaction circular or a late filing. Do not infer a company-level finding from a search hit. The queue was not exhaustively adjudicated.

## Index your own downloaded records

Supply a UTF-8 JSON array. Each object needs `published` (ISO date), `office`, `url` on the official CSRC host, `title`, and `body` containing text from the page or attachment. Optional fields are `reference` and `extraction`. Keep originals locally.

```bash
python3 -m finpeer.decisions local/notices.json local/by-office.csv --start 2007 --end 2026
```

The CLI writes aggregate counts to a new file. The Python function `build` returns an index of normalized URLs, metadata and text digests. It strips query strings and fragments, then routes non-decision titles and short bodies before exact normalized-text deduplication. The included snapshot uses a manual retrieval cutoff within the final year. The code cannot certify completeness of archive coverage or changes to older files.
