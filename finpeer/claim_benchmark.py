"""Offline scoring for the de-identified FinPeer-Claims release."""
import argparse
import csv
from pathlib import Path

from .claim_review import DIRECTIONS
from .claims import TARGETS

METHODS = ("keyword", "gpt-6-luna", "deepseek-flash", "qwen2.5-1.5b-instruct", "agreement")


def status(claim, fact):
    if claim not in DIRECTIONS or fact not in {"U", "D", "F"}:
        raise ValueError("Bad direction.")
    return "insufficient" if claim == "X" else "supported" if claim == fact else "conflict"


def load(folder, name, key="id"):
    with (folder / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    result = {r[key]: r for r in rows}
    if not rows or len(rows) != len(result):
        raise ValueError("Empty dataset or duplicate ID.")
    return result


def score(folder):
    claims, labels, outputs = (load(folder, name) for name in ("claims", "reference", "predictions"))
    stress = load(folder, "stress", "parent_id")
    if not claims.keys() == labels.keys() == outputs.keys():
        raise ValueError("Every claim needs a reference and a prediction.")
    groups, results = {}, {}
    for i, row in claims.items():
        if row["target"] not in TARGETS:
            raise ValueError("Unknown target.")
        if groups.setdefault(row["group"], row["claim_en"]) != row["claim_en"]:
            raise ValueError("One passage per group expected.")
        r = labels[i]
        if status(r["direction"], r["table_direction"]) != r["verdict"]:
            raise ValueError("Inconsistent reference.")
    for i, s in stress.items():
        if (i not in labels or labels[i]["verdict"] != "supported" or
                {labels[i]["table_direction"], s["table_direction"]} != {"U", "D"}):
            raise ValueError("Invalid stress parent.")
    for method in METHODS:
        tp = fn = fp = tn = exact = abstain = stress_hits = 0
        for i, r in labels.items():
            decision = status(outputs[i][method], r["table_direction"])
            exact += decision == r["verdict"]
            abstain += decision == "insufficient"
            if r["verdict"] == "conflict":
                tp += decision == "conflict"
                fn += decision != "conflict"
            else:
                fp += decision == "conflict"
                tn += decision != "conflict"
            if i in stress:
                stress_hits += status(outputs[i][method], stress[i]["table_direction"]) == "conflict"
        results[method] = dict(correct=exact, n=len(labels), tp=tp, fn=fn, fp=fp, tn=tn,
                               insufficient=abstain, stress_hits=stress_hits, stress_n=len(stress))
    return results


def summary(results, lang="en"):
    lines = ["| 方法 | 三分类准确率 | 命中 | 漏报 | 误报 | 冲突召回率 | 误报率 | 证据不足 | 压力测试命中 |"
             if lang == "zh" else
             "| Method | 3-way accuracy | TP | FN | FP | Conflict recall | FPR | Insufficient | Stress hits |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def percent(a, b):
        return f"{a/b:.2%}" if b else "—"
    for k, m in results.items():
        tp, fn, fp, tn = (m[key] for key in ("tp", "fn", "fp", "tn"))
        lines.append(f"| {k} | {percent(m['correct'],m['n'])} | {tp} | {fn} | {fp} | "
                     f"{percent(tp,tp+fn)} | {percent(fp,fp+tn)} | {m['insufficient']} | "
                     f"{m['stress_hits']}/{m['stress_n']} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--lang", choices=["en", "zh"], default="en")
    args = p.parse_args()
    print(summary(score(args.folder), args.lang), end="")
