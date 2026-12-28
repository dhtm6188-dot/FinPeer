"""Recalculate the benchmark metrics using published counts only."""
import argparse
import csv
from pathlib import Path


def render(path, lang="en"):
    zh = lang == "zh"
    blocks = {
        "paired_all": ("Seven-way comparison", "七种方法共同样本"),
        "paired_fixed": ("Comparison with the fixed screen", "固定规则共同样本"),
        "available": ("Each method at its own coverage", "各方法全部可评样本"),
    }
    lines = []
    seen = set()

    def pct(a, b):
        return f"{100*a/b:.2f}%" if b else "—"

    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            group, name = row["panel"], row["method"]
            if group not in blocks or (group, name) in seen:
                raise ValueError("Invalid panel or duplicate method.")
            if not any(k == group for k, _ in seen):
                lines += ["## " + blocks[group][int(zh)], "",
                          ("| 方法 | 样本数 | 命中 | 漏报 | 误报 | 正确未报 | 召回率 | 误报率 | 精确率 | 准确率 |"
                           if zh else "| Method | N | TP | FN | FP | TN | Recall | FPR | Precision | Accuracy |"),
                          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
            seen.add((group, name))
            a, b, c, d = (int(row[k]) for k in ("tp", "fn", "fp", "tn"))
            if min(a, b, c, d) < 0:
                raise ValueError("Negative count.")
            n = a+b+c+d
            lines.append(f"| {name} | {n} | {a} | {b} | {c} | {d} | "
                         f"{pct(a,a+b)} | {pct(c,c+d)} | {pct(a,a+c)} | {pct(a+d,n)} |")
    return "\n".join(lines).replace("\n## ", "\n\n## ") + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--lang", choices=("en", "zh"), default="en")
    args = parser.parse_args()
    print(render(args.csv, args.lang), end="")
