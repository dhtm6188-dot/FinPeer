"""Offline evaluation of issuer-disjoint annual cases."""
import argparse
import json
from pathlib import Path

from .screen import DEFAULT_CUTOFF, evaluate


def metrics(pairs):
    counts = {"tp": 0, "fn": 0, "fp": 0, "tn": 0}
    for label, flag in pairs:
        if type(label) is not bool or type(flag) is not bool:
            raise ValueError("Expected binary labels and predictions.")
        counts[("tp" if flag else "fn") if label else ("fp" if flag else "tn")] += 1
    tp, fn, fp, tn = counts.values()
    if not tp + fn or not fp + tn:
        raise ValueError("Need scorable examples of both classes.")
    recall, fpr = tp / (tp + fn), fp / (fp + tn)
    return dict(**counts, accuracy=(tp + tn) / sum(counts.values()), recall=recall,
                fpr=fpr, precision=tp / (tp + fp) if tp + fp else None,
                balanced_accuracy=(recall + 1 - fpr) / 2)


def assess(scored, threshold):
    return metrics((label, r["baseline"] if threshold is None else r["score"] >= threshold)
                   for label, r in scored)


def calibrate(scored):
    """Select on validation only, with a 10% empirical false-positive budget."""
    grid = {n: assess(scored, n) for n in range(3, 9)}
    ok = [n for n, m in grid.items() if 10 * m["fp"] <= m["fp"] + m["tn"]]
    if not ok:
        raise ValueError("No candidate meets the validation budget.")
    best = max(ok, key=lambda n: (grid[n]["tp"], -grid[n]["fp"], n if grid[n]["tp"] else -n))
    return best, grid


def run(records, tune=False):
    seen = set()
    partitions = {"validation": [], "test": [], "confirmation": []}
    skipped = []
    for x in records:
        key = x["issuer"].strip().casefold()
        if not key or key in seen:
            raise ValueError("One distinct issuer ID per record is required.")
        seen.add(key)
        if x["split"] not in partitions or type(x["positive"]) is not bool:
            raise ValueError("Use validation, test or confirmation and a boolean positive field.")
        r = evaluate(x["inputs"])
        if r is None:
            skipped.append(x["issuer"])
        else:
            partitions[x["split"]].append((x["positive"], r))
    if tune and partitions["confirmation"]:
        raise ValueError("Run confirmation separately with the locked cutoff.")
    cutoff, grid = calibrate(partitions["validation"]) if tune else (DEFAULT_CUTOFF, {})
    report = {part: {"baseline": assess(rows, None), "candidate": assess(rows, cutoff)}
              for part, rows in partitions.items() if rows}
    if not report:
        raise ValueError("No eligible records.")
    return dict(cutoff=cutoff, skipped=skipped, results=report, validation_grid=grid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--calibrate", action="store_true", help="Select on validation before evaluating test.")
    args = parser.parse_args()
    try:
        records = json.loads(args.file.read_text(encoding="utf-8"))
        print(json.dumps(run(records, args.calibrate), indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
