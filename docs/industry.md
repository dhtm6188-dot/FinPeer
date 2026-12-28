# Industry-adaptive thresholds · v0.4.0

[Example input](../examples/peers.json) · [Example report](../examples/peers.md) · [Historical evaluation](peer-benchmark.md) · [Fixed score](screen.md)

Use the optional peer comparison when several firms share a business model and reporting period. A property developer's inventory can be large relative to its assets even in an ordinary year. FinPeer shows whether a high fixed score survives a comparison with other developers.

## Run locally

```bash
python3 -m finpeer.industry examples/peers.json --format md
python3 -m finpeer.industry examples/peers.json --metrics
python3 -m finpeer.industry examples/peers.json --format md --lang zh
```

The example is synthetic. Its outcomes illustrate the code paths. They do not estimate real-world performance. JSON is the default output. It includes peer counts by measure, the cutoffs, removed signals, and both decisions. Markdown also supports Chinese.

Each input contains an ISO `as_of` date and a `records` array. Each record needs a stable `issuer` identifier, `industry` string, integer fiscal `year`, ISO `published` date and the same numeric `inputs` as the [v0.3 screen](screen.md). Use the same units, reporting scope and accounting period for all issuers. Normalize industry names before running. Only labeled evaluation with `--metrics` needs a boolean `positive`. The program reads that field after scoring.

## Which peers qualify?

1. Exclude filings after the supplied cutoff and records ineligible for the fixed screen. In particular, a loss-making company is unscored. The output records the reason.
2. Group eligible issuers by fiscal year and industry. Names are stripped of surrounding whitespace and matched without regard to case. Duplicate issuer-years are rejected.
3. Exclude the subject itself. Compute each median from available peer values only. A measure needs at least five other firms. With fewer, its original threshold applies and exceptions that require its median are disabled.
4. Compare fixed and adjusted scores for the same issuer. Only the peer CLI applies these adjustments. The single-report CLI and the v0.3 benchmark retain their original behavior.

A common cutoff supports a retrospective annual comparison. It can include peers that filed later than the subject. For a filing-day analysis set the cutoff to that filing date and provide only versions known then. FinPeer trusts supplied dates and identifiers.

## What changes?

| Signal | Fixed threshold | Adaptive threshold |
|---|---:|---|
| Standalone debt / assets | ≥20% | Peer median, bounded to 20–30% |
| Cash / assets in the two-point cash-and-debt signal | ≥20% | Peer median plus 5 percentage points, bounded to 20–30% |
| Inventory / assets | ≥40% | Peer median plus 10 percentage points, bounded to 40–70% |
| Current cash conversion | <60% | Peer median, bounded to 0–60% |
| Prior cash conversion | <60% | Prior-period peer median, bounded to 0–60% |

Only the standalone debt point uses the adjusted debt cutoff. Both borrowing combinations still require at least 20% debt. The low-yield and receivables tests keep their original definitions and all point weights stay fixed. Comparisons use unrounded decimals.

**Exceptional cash levels.** If the original cash-and-debt combination holds and cash/assets exceeds the peer median by at least 10 percentage points, keep the original score. The report still shows the peer thresholds for inspection.

**Receivables and persistently weak conversion.** The alert threshold falls from five to four only if the receivables-growth point and both weak conversion points remain active and the firm's receivables growth minus sales growth is at least 20 percentage points above the peer median of that difference.

Peer groups can share an accounting problem, undergo the same downturn or contain dissimilar businesses. Review the mapping and explain differences before acting. Scores are priorities for human review.
