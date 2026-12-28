# FinPeer check reference

[English overview](../README.md) · [Worked input](../examples/kangmei/case.json) · [Generated report](../examples/kangmei/report.md)

## Preparing a case

The CLI accepts one local JSON file. Keep the company, reporting year and sources at the top level. For multi-period checks supply an ISO date in `as_of` and a `published` date and public HTTPS URL for each referenced source. References use `source_key:page` with a one-based page number. The program rejects references dated after the cutoff. It trusts the supplied metadata and cannot verify the document or detect an incorrectly transcribed date. Set `retrospective` to true for historical exercises with known outcomes.

Use any combination of the `annual`, `facts` and `groups` sections. Each section runs the related checks below. The original `units`, `clients` and `inventory` sections still work independently. The PDF extractor supports the original flat-table template. Supply the new sections as structured JSON after verifying the source pages.

## Liquidity and earnings

Use consecutive fiscal years in ascending order ending in the case year. For each year supply the fields shown in the worked input. Use decimal strings in yuan and a consistent consolidation scope. Record interest income and interest expense as positive magnitudes. Use signed amounts for net income and cash flows. Enter zero only for verified zero balances. The program returns N/A for ratios with nonpositive denominators.

| ID | Calculation | Interpretation |
| --- | --- | --- |
| CASH-01 | Closing cash / total assets and closing selected debt / total assets | Compare both ratios. Keep current maturities separate from noncurrent balances to avoid double counting. |
| CASH-02 | Interest income / mean of opening and closing immediately available bank deposits | A proxy sensitive to timing and interest from other assets. |
| CASH-03 | Interest expense / mean selected debt, then subtract CASH-02 | The difference is in percentage points. Debt categories may exclude liabilities that incurred interest. |
| CASH-04 | Net financing cash flow / net increase in cash and equivalents | Values above 100% can reflect cash outflows elsewhere. This ratio does not trace individual funds. |
| CASH-05 | Cash and equivalents / reported cash, plus reported cash less cash and equivalents less restricted cash | An arithmetic reconciliation. Check how the issuer defines restricted balances and cash equivalents. |
| EARN-01 | Operating cash flow / consolidated net income | Review working capital movements and the effects of rapid growth. |
| EARN-02 | Running sum of net income less operating cash flow, starting with the first input year | The result is a currency amount. Changing the start year changes the result. |

`cash` refers to the balance sheet line for monetary funds (货币资金). `cash_equivalents` holds the **combined** cash and cash equivalents balance from the cash flow note. `debt` and `opening_debt` are dictionaries of nonoverlapping balance categories. The program sums the values in each. Check the categories before comparing periods.

### Legacy v0.2 joint review screen

For the separate v0.3 score, see [screening and evaluation](screen.md).

The default thresholds are illustrative. They were selected with knowledge of the historical case. They have no calibrated error rate. Override individual limits with a top-level object like this one.

```json
{
  "thresholds": {
    "cash_min": "0.30",
    "debt_min": "0.25",
    "yield_max": "0.015",
    "conversion_max": "0.60"
  }
}
```

A year receives **Review** only if both CASH-01 ratios exceed their respective minima, CASH-02 is below its maximum and EARN-01 is below its maximum. Comparisons use unrounded values and strict inequalities. An unavailable component returns N/A. The other measures give context. No trigger does not establish that a company is safe.

## Cross-document checks

| ID | Input | Behavior |
| --- | --- | --- |
| CROSS-01 | Each item in `facts` has a label, two values and two page references. | Compare the two strings after trimming outer whitespace. Map the same event and normalize dates before comparison. |
| CROSS-02 | Each item in `groups` lists the opening and closing components by label. | Compare label sets. A change calls for review of the mapping. Identical labels cannot guarantee unchanged scope. |
| CROSS-03 | Each group has opening, made, sold and closing rows. Each row contains a value, positive multiplier and common base unit. | Sum value × multiplier for each stage. Compare closing with opening + production − sales, allowing the supplied absolute tolerance in base units. |

Mappings and tolerances are analyst inputs. Never infer that two categories are interchangeable simply because a reconciliation improves. Document alternative mappings and independent checks on the scope.

## Original checks

- **QTY-01** compares closing units with opening stock plus production less sales plus any known other net movements.
- **REV-01** compares the top five customers' sales divided by annual revenue with the stated percentage. A null new-customer breakdown is displayed as unavailable.
- **CF-01** compares opening net inventory less closing net inventory plus signed inventory gains or losses with the reported cash flow adjustment. A write-down is negative. Investigate noncash transfers and acquisitions before drawing a conclusion.
