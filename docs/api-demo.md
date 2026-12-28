# Two API models on the same annual reports

Offline replay of 125 recorded comparisons from 66 FY2025 reports. No key or network connection is needed. Both models read masked Chinese text. The passages below are anonymized English paraphrases.

| Model | Correct verdicts | Accuracy | Conflicts found | False alarms |
|---|---:|---:|---:|---:|
| GPT-6 Luna | 99/125 | 79.2% | 2/2 | 2/123 |
| DeepSeek Flash | 108/125 | 86.4% | 1/2 | 0/123 |

A verdict can be supported, conflicting or insufficient. Only two pairs were labeled as conflicts, one with ambiguous scope. A single assistant labeled the sample. The figures measure agreement with those readings and do not estimate fraud detection accuracy.

## One sentence, two targets

> Net operating cash flow increased, mainly because cash paid for goods and services decreased.

| Target | Table | GPT-6 Luna | DeepSeek Flash | Reference |
|---|---|---|---|---|
| Net operating cash flow | Increase | Increase · supported | Increase · supported | supported |
| Cash paid to suppliers | Increase | Decrease · conflict | Decrease · conflict | conflict |

Operating cash flow and payments both rose in the table. Only the payment explanation conflicts.

Sample IDs `F2764640782-operating`, `F2764640782-purchases`

## When the models disagree

> Net operating cash flow fell, mainly because cash paid for purchases and services rose.

| Target | Table | GPT-6 Luna | DeepSeek Flash | Reference |
|---|---|---|---|---|
| Cash paid to suppliers | Increase | Decrease · conflict | Increase · supported | supported |

Luna applied the fall in net cash flow to payments. Flash read the cause separately.

Sample IDs `F07863e4e93-purchases`

## When scope matters

> The business improved operating cash flow management by increasing sales collections and reducing cash costs.

| Target | Table | GPT-6 Luna | DeepSeek Flash | Reference |
|---|---|---|---|---|
| Cash from customers | Decrease | Increase · conflict | No explicit direction · insufficient | conflict |

Sales collections could refer to old invoices. Check the scope before acting on this flag.

Sample IDs `F682d5d6b1e-collections`
