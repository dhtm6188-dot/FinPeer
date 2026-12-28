"""Ablate narrative and external features without changing the financial baseline."""
import argparse
import json
from pathlib import Path
import math

from .experiment import _fit_predict, check_plan, assess_sealed, digest, PRIMARY
from .evidence import TEXT, EXTERNAL, market_features, text_features, reconcile_quarters

MODES = ("finance", "finance_text", "finance_market", "combined")


def inputs(plan, evidence):
    check_plan(plan)
    rows = [r for phase in ("train", "calibration", "test") for r in plan[phase]]
    if set(evidence) != {r["issuer"] for r in rows}:
        raise ValueError("Require one evidence record per issuer.")
    texts, markets, checks = {}, {}, {}
    for row in rows:
        key = row["issuer"]
        e = evidence[key]
        if set(e) - {"source_sha256", "text", "rates", "market", "q3"}:
            raise ValueError("Unexpected evidence key.")
        if e["source_sha256"] != row["source_sha256"]:
            raise ValueError("Text features must match the selected annual version.")
        if ("text" in e) == ("rates" in e):
            raise ValueError("Supply text or a cached rate vector, exclusively.")
        if "text" in e:
            texts[key] = text_features(e["text"])
        else:
            rates = e["rates"]
            if set(rates) != set(TEXT):
                raise ValueError("Unrecognized text features.")
            vec = [rates[k] for k in TEXT]
            if not all(v is None for v in vec):
                for i, v in enumerate(vec):
                    if type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= (1 if i == 5 else 10000):
                        raise ValueError("Invalid narrative rates.")
            texts[key] = vec
        m = e.get("market")
        if m is not None and set(m) != {"issuer", "year", "closes", "index"}:
            raise ValueError("Invalid market record.")
        markets[key] = market_features(row, m) if m is not None else [None]*len(EXTERNAL)
        if "q3" in e:
            checks[key] = reconcile_quarters(row, e["q3"])
    return texts, markets, checks


def predict(plan, evidence):
    texts, markets, checks = inputs(plan, evidence)
    runs = {}
    for name in MODES:
        variables, blocks = (), []
        if name in ("finance_text", "combined"):
            variables += TEXT
            blocks.append(texts)
        if name in ("finance_market", "combined"):
            variables += EXTERNAL
            blocks.append(markets)
        values = {k: [v for block in blocks for v in block[k]] for k in texts}
        run = _fit_predict(plan, variables, values)
        runs[name] = {"digest": digest(run), "run": run}
    coverage = {}
    for split in ("train", "calibration", "test"):
        keys = [x["issuer"] for x in plan[split]]
        coverage[split] = dict(total=len(keys), text=sum(texts[k][0] is not None for k in keys),
                               market=sum(markets[k][0] is not None for k in keys),
                               q3=sum(k in checks for k in keys))
    result = dict(runs=runs, coverage=coverage, evidence_digest=digest(evidence), checks=checks)
    return {"digest": digest(result), "experiment": result}


def evaluate_bundle(bundle, labels):
    experiment = bundle["experiment"]
    if digest(experiment) != bundle["digest"]:
        raise ValueError("Evidence or predictions changed.")
    runs = experiment["runs"]
    if set(runs) != set(MODES) or len({r["run"]["plan_digest"] for r in runs.values()}) != 1:
        raise ValueError("All variants must share one plan.")
    results = {k: assess_sealed(run, labels)["available"][PRIMARY] for k, run in runs.items()}
    return {"digest": bundle["digest"], "model": PRIMARY, "coverage": experiment["coverage"],
            "results": results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode, args in [("predict", ("plan", "evidence", "output")), ("evaluate", ("predictions", "labels"))]:
        cmd = sub.add_parser(mode)
        for arg in args:
            cmd.add_argument(arg, type=Path)
    args = p.parse_args()
    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))
    try:
        if args.mode == "predict":
            data = predict(load(args.plan), load(args.evidence))
            with args.output.open("x", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
            print(data["digest"])
        else:
            print(json.dumps(evaluate_bundle(load(args.predictions), load(args.labels)), indent=2))
    except (OSError, ValueError, TypeError, KeyError, ImportError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
