"""Recompute the annual counts and pooled rates from the public v0.6 study."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


def aggregate(path):
    totals = defaultdict(Counter)
    with path.open(encoding="utf-8", newline="") as f:
        seen = set()
        for row in csv.DictReader(f):
            year, model = row["fiscal_year"], row["method"]
            if (year, model) in seen:
                raise ValueError("Duplicate year and method.")
            seen.add((year, model))
            counts = {k: int(row[k]) for k in ("tp", "fn", "fp", "tn")}
            if min(counts.values()) < 0:
                raise ValueError("Negative count.")
            totals[model].update(counts)
    return totals


def replay(path, lang="en"):
    lines = ["| 方法 | 命中 | 漏报 | 误报 | 正确未报 | 召回率 | 误报率 | 精确率 | 平衡准确率 |"
             if lang == "zh" else
             "| Model | TP | FN | FP | TN | Recall | FPR | Precision | Balanced accuracy |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def pct(n, d):
        return f"{n/d:.2%}" if d else "—"
    for model, c in aggregate(path).items():
        tp, fn, fp, tn = (c[k] for k in ("tp", "fn", "fp", "tn"))
        p, n = tp+fn, fp+tn
        b = pct(tp*n+tn*p, 2*n*p)
        lines.append(f"| {model} | {tp} | {fn} | {fp} | {tn} | {pct(tp,p)} | "
                     f"{pct(fp,n)} | {pct(tp,tp+fp)} | {b} |")
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--lang", choices=["en", "zh"], default="en")
    args = parser.parse_args()
    print(replay(args.csv, args.lang), end="")
