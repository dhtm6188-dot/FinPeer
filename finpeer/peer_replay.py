"""Summarize paired alerts from aggregate counts, with no issuer identifiers."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path


def summarize(path):
    counts = defaultdict(lambda: {"fixed": [0, 0, 0, 0], "adaptive": [0, 0, 0, 0]})
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            n = int(row["issuers"])
            if n <= 0 or row["outcome"] not in ("case", "control"):
                raise ValueError("Check outcome or issuer count.")
            for model, values in counts[row["panel"]].items():
                if row[model] not in ("0", "1"):
                    raise ValueError("Use zero or one for alerts.")
                offset = 0 if row["outcome"] == "case" else 2
                values[offset] += n * int(row[model])
                values[offset+1] += n
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    print("Panel                Method      Hits      Recall     False alerts     FPR")
    for panel, models in summarize(args.csv).items():
        for model, (tp, pos, fp, neg) in models.items():
            recall = f"{tp/pos:.2%}" if pos else "N/A"
            fpr = f"{fp/neg:.2%}" if neg else "N/A"
            print(f"{panel:21}{model:11}{tp}/{pos:<6}{recall:>9}     {fp:>4}/{neg:<6}{fpr:>9}")


if __name__ == "__main__":
    main()
