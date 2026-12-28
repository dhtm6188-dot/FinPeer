# Does a language model read financial explanations more accurately?

**Yes on direction classification in this sample. No demonstrated gain in identifying companies with misstated accounts.** These are different tasks with different denominators.

[FinPeer-Claims](../datasets/FinPeer-Claims/README.md) · [Results](v07-table.md) · [Run the reviewer](claim-review.md)

## Fresh FY2025 statements

We selected 220 candidate issuers outside the prior benchmark rosters and processed 176 text-extractable reports from the [CNINFO disclosure archive](https://www.cninfo.com.cn/). The retrieval pass found candidate explanations in 126 reports and at least one usable table match in 100. The first 40 roster positions were reserved for development. The remaining 138 available reports yielded 70 candidate passages with matched evidence. We removed four broken or truncated passages, leaving 66 issuers and 125 metric-specific tasks.

For each issuer the reviewer preferred a passage about an operating cash flow driver, retained a single passage and tested its applicable targets. Exact normalized template reuse across development and test was disallowed. Each task asks for the direction of that target. Grouped tasks are correlated. This is a selected sample, and accuracy is conditional on successful retrieval and alignment.

An assistant labeled direction from the source text before the scored runs. No second human reviewer independently adjudicated the labels. The **two** direction conflicts differ in strength. One explicitly described lower payments for purchases while the matching consolidated line increased. The other referred broadly to increased sales collections while consolidated receipts fell. The latter may refer to collections of existing receivables. Treat the second as a scope question. With only two candidate conflicts, missing one moves recall by 50 percentage points.

| Method | Correct verdicts | Conflict hits | False alarms among 123 other tasks |
|---|---:|---:|---:|
| First direction word | 74/125 | 1/2 | 31 |
| GPT-6 Luna | 99/125 | 2/2 | 2 |
| DeepSeek Flash | 108/125 | 1/2 | 0 |
| Local Qwen2.5 1.5B Instruct | 79/125 | 2/2 | 26 |
| Cloud agreement, otherwise abstain | 99/125 | 1/2 | 0 |

Luna flagged both readings but also misread two purchase-payment clauses. Flash abstained on the broader collection wording. Agreement means identical direction codes, not verified facts. The separate 87-row stress exercise swapped numeric evidence for supported claims. It is not a second independent sample.

## Real inference and isolation

- The cloud providers received the same shuffled, numerically masked Chinese statements and target names in batches of up to 12. The local Q4_K_M model used one item per constrained request. Only the comparison program saw year-specific table values. No firm identifiers, reference labels or regulatory decisions were supplied as model fields.
- The two remote models were called using existing authorized provider transports. The included CLI implements direct provider calls. Each cloud model handled 29 requests including a four-task development check, 125 fresh tasks and 193 historical tasks. Returned model IDs were `gpt-6-luna` and `deepseek-flash`. The local model ran on llama.cpp. No model was fine-tuned.
- The review checked disjoint issuer codes, filing hashes and normalized statements across the pilot, FY2025 evaluation and earlier replay. Close paraphrases or undisclosed parent relationships can remain. Public reports may appear in model pretraining. We cannot rule out pretraining exposure.
- Reference labels and evidence were withheld from inference. The historical issuer outcomes had already been studied in v0.6. No threshold or score was changed on the basis of the new results. The published English paraphrases were created after evaluation. Only the local Chinese prompts reproduce the actual inference input.

## Exploratory issuer replay

In the earlier FY2023–24 cohort, we matched 193 tasks from 88 issuers. All 153 prior issuers remained in the denominator. A proposed add-on retained the frozen v0.6 alerts and added an alert if both cloud models agreed on a direction contradicting the table. No extra claim meant no extra alert.

| Rule | Hits | Misses | False positives | True negatives | Recall | FPR |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v0.6 combined | 1 | 13 | 1 | 138 | 7.14% | 0.72% |
| Plus agreement flags | 2 | 12 | 3 | 136 | 14.29% | 2.16% |

The extra apparent hit came from a shared direction error. Both models interpreted a decline in net cash flow as a decline in purchasing payments, even though the clause said payments increased. The table supported the clause. A company-level label can accidentally reward a wrong explanation.

The add-on can only add alerts, so it cannot reduce the false-positive rate of the existing classifier. These are retrospective results, not a new out-of-time issuer test. **The semantic reviewer remains optional and does not change issuer scores.** Fresh FY2025 filing labels were not assumed to be clean or fraudulent.
