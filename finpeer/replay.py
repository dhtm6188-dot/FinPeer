"""Recompute confusion matrices from public grouped outcome counts."""
import argparse
import csv
from pathlib import Path

from .benchmark import assess
from .screen import DEFAULT_CUTOFF


def grouped(path):
    groups = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            label, flag = row["label"], row["legacy_alert"]
            score, n = int(row["score"]), int(row["issuers"])
            if label not in ("case", "control") or flag not in ("0", "1"):
                raise ValueError("Unrecognized outcome label.")
            if not 0 <= score <= 9 or not 1 <= n <= 100000:
                raise ValueError("Check score or count.")
            pair = (label == "case", dict(baseline=flag == "1", score=score))
            groups.setdefault(row["split"], []).extend([pair] * n)
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    print("split         rule      TP  FN  FP  TN    recall      FPR  accuracy")
    for name, scored in grouped(args.csv).items():
        for cutoff in (None, 3, DEFAULT_CUTOFF):
            m = assess(scored, cutoff)
            rule = "v0.2" if cutoff is None else f">={cutoff}"
            print(f"{name:14}{rule:8}{m['tp']:4}{m['fn']:4}{m['fp']:4}{m['tn']:4}"
                  f"{m['recall']:10.2%}{m['fpr']:9.2%}{m['accuracy']:10.2%}")


if __name__ == "__main__":
    main()
