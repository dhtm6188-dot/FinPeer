# Peer review

As of 2031-06-30

Thresholds exclude each issuer from its own peer group. A flag requests a review and does not establish wrongdoing.

| Screen | TP | FN | FP | TN | Recall | False positive rate |
|---|---:|---:|---:|---:|---:|---:|
| Fixed | 2 | 0 | 1 | 5 | 100.00% | 16.67% |
| Adaptive | 2 | 0 | 0 | 6 | 100.00% | 0.00% |

## Decisions and thresholds

Scores show fixed → adaptive. Conversion limits appear in current / prior order. A dash means unavailable.

| Issuer | Industry | FY | Peers | Score | Cutoff | Alert | Debt | Cash | Inventory | Conversion | Notes |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---|---|
| Demo-A | Synthetic property | 2030 | 7 | 5 → 3 | 5 | No | 30.00% | 20.00% | 62.00% | 60.00% / 60.00% |  |
| Demo-B | Synthetic property | 2030 | 7 | 7 → 7 | 5 | Yes | 30.00% | 20.00% | 64.00% | 60.00% / 60.00% | Original score retained |
| Demo-C | Synthetic property | 2030 | 7 | 4 → 3 | 5 | No | 30.00% | 20.00% | 62.00% | 60.00% / 60.00% |  |
| Demo-D | Synthetic property | 2030 | 7 | 3 → 1 | 5 | No | 30.00% | 20.00% | 64.00% | 60.00% / 60.00% |  |
| Demo-E | Synthetic property | 2030 | 7 | 3 → 0 | 5 | No | 30.00% | 20.00% | 62.00% | 60.00% / 60.00% |  |
| Demo-F | Synthetic property | 2030 | 7 | 4 → 2 | 5 | No | 30.00% | 20.00% | 62.00% | 60.00% / 60.00% |  |
| Demo-G | Synthetic property | 2030 | 7 | 3 → 0 | 5 | No | 30.00% | 20.00% | 64.00% | 60.00% / 60.00% |  |
| Demo-H | Synthetic property | 2030 | 7 | 6 → 4 | 4 | Yes | 30.00% | 20.00% | 64.00% | 60.00% / 60.00% | Receivables exception |
