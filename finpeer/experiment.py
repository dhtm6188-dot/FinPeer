"""Optional, offline machine learning benchmark. Predictions and labels stay separate."""
import argparse
import hashlib
import json
import math
from datetime import date
from pathlib import Path

from .screen import evaluate, DEFAULT_CUTOFF
from .benchmark import metrics

SEED = 503
PRIMARY = "Hybrid"
FEATURES = ("cash_share", "debt_share", "deposit_yield", "roa", "cash_flow_share",
            "accruals", "prior_cash_flow_share", "prior_accruals", "margin",
            "turnover", "sales_growth", "receivables_growth_gap", "inventory_share",
            "receivables_share", "interest_share", "prior_margin")
AMOUNTS = set("""assets cash debt opening_deposits deposits interest_income inventory
receivables prior_receivables revenue prior_revenue net_income prior_net_income
operating_flow prior_operating_flow""".split())
BENEISH = set("""ar prior_ar prior_assets current_assets prior_current_assets ppe prior_ppe
cost prior_cost sga prior_sga liabilities prior_liabilities dep prior_dep""".split())
META = {"issuer", "group", "year", "published", "source_sha256", "inputs"}
ML = ("Logistic", "RandomForest", "XGBoost", "IsolationForest", PRIMARY)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def identifier(s):
    if not isinstance(s, str) or not s.strip():
        raise ValueError("Expected a stable, nonempty identifier.")
    return s.strip().casefold()


def fields(row):
    """Explicit numerical allowlist. Out-of-scope metadata never enters the matrix."""
    if not isinstance(row, dict) or set(row) != AMOUNTS:
        raise ValueError("Unexpected or missing accounting fields.")
    fixed = evaluate(row)
    v = {k: float(x) for k, x in row.items()}
    a, sales, old_sales = v["assets"], v["revenue"], v["prior_revenue"]
    if not all(math.isfinite(x) for x in v.values()) or min(a, sales, old_sales) <= 0:
        raise ValueError("Finite inputs and positive assets and sales are required.")
    avg = (v["opening_deposits"] + v["deposits"]) / 2
    profit, flow = v["net_income"], v["operating_flow"]
    prior, prev_flow = v["prior_net_income"], v["prior_operating_flow"]
    old_ar = v["prior_receivables"]
    vector = (v["cash"]/a, v["debt"]/a, v["interest_income"]/avg if avg else None,
              profit/a, flow/a, (profit-flow)/a, prev_flow/a, (prior-prev_flow)/a,
              profit/sales, sales/a, sales/old_sales-1,
              v["receivables"]/old_ar-sales/old_sales if old_ar else None,
              v["inventory"]/a, v["receivables"]/a, v["interest_income"]/a, prior/old_sales)
    if any(z is not None and not math.isfinite(z) for z in vector):
        raise ValueError("Non-finite ratio.")
    return vector, None if fixed is None else fixed["score"]


def check_plan(plan):
    if set(plan) != {"cutoffs", "train", "calibration", "test"}:
        raise ValueError("Expected cutoffs, train, calibration and blind test only.")
    phases = ("train", "calibration", "test")
    dates = [date.fromisoformat(plan["cutoffs"][s]) for s in phases]
    if not dates[0] < dates[1] < dates[2]:
        raise ValueError("Cutoffs must strictly increase.")
    seen, groups, reports, fingerprints = set(), set(), set(), set()
    last = 0
    for j, split in enumerate(phases):
        rows = plan[split]
        if not rows:
            raise ValueError("Empty split.")
        years = []
        for r in rows:
            allowed = META | ({"positive", "label_as_of"} if j == 0 else set())
            if set(r) not in (allowed, allowed | {"beneish"}) or (j != 2 and "beneish" in r):
                raise ValueError("Unexpected fields. Only training labels are accepted.")
            if "beneish" in r and (not isinstance(r["beneish"], dict) or set(r["beneish"]) - BENEISH):
                raise ValueError("Unexpected Beneish input.")
            who, group = identifier(r["issuer"]), identifier(r["group"])
            key = identifier(r["source_sha256"])
            if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
                raise ValueError("Invalid source digest.")
            if who in seen or group in groups or key in reports or who in groups or group in seen:
                raise ValueError("Repeated issuer, group or source.")
            seen.add(who)
            groups.add(group)
            reports.add(key)
            year = r["year"]
            pub = date.fromisoformat(r["published"])
            if type(year) is not int or not last < year < pub.year or pub > dates[j]:
                raise ValueError("Fiscal-year overlap or invalid publication date.")
            if j and pub <= dates[j-1]:
                raise ValueError("Publication windows overlap.")
            if not j:
                if type(r["positive"]) is not bool:
                    raise ValueError("Labels must be boolean.")
                if not pub <= date.fromisoformat(r["label_as_of"]) <= dates[0]:
                    raise ValueError("Training label was unavailable at the cutoff.")
            fields(r["inputs"])
            fingerprint = digest({k: float(v) for k, v in r["inputs"].items()})
            if fingerprint in fingerprints:
                raise ValueError("Duplicate financial inputs. Check entity aliases or repeated rows.")
            fingerprints.add(fingerprint)
            years.append(year)
        last = max(years)
    if len({r["positive"] for r in plan["train"]}) != 2:
        raise ValueError("Training needs both outcome classes.")
    if len(plan["calibration"]) < 19:
        raise ValueError("At least 19 unlabeled calibration records are required.")


def beneish(row, detail):
    """Eight-variable specification with disclosed filing proxies. Zero denominators abstain."""
    if not detail:
        return None
    x = {k: float(v) for k, v in detail.items()}
    a = {k: float(v) for k, v in row.items()}
    try:
        sales, old = a["revenue"], a["prior_revenue"]
        ta, prev = a["assets"], x["prior_assets"]
        dsri = (x["ar"]/sales)/(x["prior_ar"]/old)
        gmi = (1-x["prior_cost"]/old)/(1-x["cost"]/sales)
        aqi = (1-(x["current_assets"]+x["ppe"])/ta)/(1-(x["prior_current_assets"]+x["prior_ppe"])/prev)
        depi = (x["prior_dep"]/(x["prior_dep"]+x["prior_ppe"])) / (x["dep"]/(x["dep"]+x["ppe"]))
        sgai = (x["sga"]/sales)/(x["prior_sga"]/old)
        lvgi = (x["liabilities"]/ta)/(x["prior_liabilities"]/prev)
        tata = (a["net_income"]-a["operating_flow"])/ta
        m = (-4.84 + .920*dsri + .528*gmi + .404*aqi + .892*sales/old
             + .115*depi - .172*sgai + 4.679*tata - .327*lvgi)
        return m if math.isfinite(m) else None
    except (KeyError, ZeroDivisionError):
        return None


def cutoff(scores):
    """Strict upper-tail screen. Integer rank avoids a floating-point boundary."""
    n = len(scores)
    if n < 19:
        raise ValueError("Too few calibration rows.")
    return sorted(scores)[(95*(n+1)+99)//100-1]


def fit_predict(plan):
    return _fit_predict(plan)


def _fit_predict(plan, extra_names=(), extra_rows=None):
    check_plan(plan)
    import numpy as np
    import sklearn
    import xgboost
    from sklearn.ensemble import IsolationForest, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    def matrix(rows):
        values, points = zip(*(fields(r["inputs"]) for r in rows))
        if extra_rows is not None:
            values = [tuple(v) + tuple(extra_rows[r["issuer"]]) for r, v in zip(rows, values)]
        return np.array(values, dtype=float), np.array([0 if p is None else p for p in points])

    train, _ = matrix(plan["train"])
    y = np.array([int(r["positive"]) for r in plan["train"]])
    if np.isnan(train).all(axis=0).any():
        raise ValueError("Training has an entirely missing feature.")
    med = np.nanmedian(train, axis=0)
    lo, hi = np.nanquantile(train, [.02, .98], axis=0)

    def transform(x):
        return np.clip(np.where(np.isnan(x), med, x), lo, hi)

    train = transform(train)
    scaler = StandardScaler().fit(train)
    lr = LogisticRegression(C=.2, max_iter=2000, class_weight="balanced",
                            random_state=SEED).fit(scaler.transform(train), y)
    rf = RandomForestClassifier(n_estimators=400, min_samples_leaf=4, max_depth=5,
                                class_weight="balanced", n_jobs=1, random_state=SEED).fit(train, y)
    boost = xgboost.XGBClassifier(n_estimators=120, max_depth=2, learning_rate=.04,
        min_child_weight=3, subsample=.85, colsample_bytree=.8, n_jobs=1,
        tree_method="hist", random_state=SEED,
        scale_pos_weight=float((y == 0).sum()/y.sum())).fit(train, y)
    iso = IsolationForest(n_estimators=300, random_state=SEED, n_jobs=1).fit(train)

    def predict(rows):
        x, points = matrix(rows)
        x = transform(x)
        a = lr.predict_proba(scaler.transform(x))[:, 1]
        b = rf.predict_proba(x)[:, 1]
        c = boost.predict_proba(x)[:, 1].astype(float)
        return dict(zip(ML, (a, b, c, -iso.score_samples(x), .30*a+.30*b+.25*c+.15*points/9)))

    thresholds = {k: float(cutoff(v)) for k, v in predict(plan["calibration"]).items()}
    test = predict(plan["test"])
    predictions = []
    for i, r in enumerate(plan["test"]):
        values = {k: float(v[i]) for k, v in test.items()}
        flags = {k: v > thresholds[k] for k, v in values.items()}
        values["Fixed"] = points = fields(r["inputs"])[1]
        values["Beneish"] = m = beneish(r["inputs"], r.get("beneish"))
        flags.update(Fixed=None if points is None else points >= DEFAULT_CUTOFF,
                     Beneish=None if m is None else m > -2.22)
        predictions.append(dict(issuer=r["issuer"], scores=values, alerts=flags))
    return dict(plan_digest=digest(plan), primary=PRIMARY, cutoffs=plan["cutoffs"],
                versions={"numpy": np.__version__, "sklearn": sklearn.__version__,
                          "xgboost": xgboost.__version__},
                sizes={k: len(plan[k]) for k in ("train", "calibration", "test")},
                training_positives=int(y.sum()), thresholds=thresholds,
                preprocessing=dict(zip(FEATURES + tuple(extra_names), zip(med.tolist(), lo.tolist(), hi.tolist()))),
                predictions=predictions)


def assess_sealed(bundle, outcomes):
    if digest(bundle["run"]) != bundle["digest"]:
        raise ValueError("Prediction artifact changed.")
    run = bundle["run"]
    labels = {}
    for x in outcomes:
        key = identifier(x["issuer"])
        if key in labels or type(x["positive"]) is not bool:
            raise ValueError("Duplicate issuer or non-boolean test label.")
        if date.fromisoformat(x["label_as_of"]) <= date.fromisoformat(run["cutoffs"]["test"]):
            raise ValueError("Evaluation labels must be dated after the blind prediction cutoff.")
        labels[key] = x["positive"]
    rows = run["predictions"]
    if len(rows) != len(labels) or {identifier(r["issuer"]) for r in rows} != set(labels):
        raise ValueError("Outcome IDs must match the full blind cohort.")
    def compare(data):
        report = {}
        for model in (*ML, "Fixed", "Beneish"):
            pairs = [(labels[identifier(r["issuer"])], r["alerts"][model]) for r in data
                     if r["alerts"][model] is not None]
            stats = metrics(pairs) if len({p for p, _ in pairs}) == 2 else {}
            report[model] = dict(n=len(pairs), **stats)
        return report
    return dict(digest=bundle["digest"], available=compare(rows),
                paired_fixed=compare([r for r in rows if r["alerts"]["Fixed"] is not None]),
                paired_all=compare([r for r in rows if None not in r["alerts"].values()]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode, fields_ in [("predict", ("plan", "output")), ("evaluate", ("predictions", "labels"))]:
        cmd = sub.add_parser(mode)
        for field in fields_:
            cmd.add_argument(field, type=Path)
    args = p.parse_args()
    def load(f):
        return json.loads(f.read_text(encoding="utf-8"))
    try:
        if args.mode == "predict":
            report = fit_predict(load(args.plan))
            sealed = {"digest": digest(report), "run": report}
            with args.output.open("x", encoding="utf-8") as f:
                json.dump(sealed, f, ensure_ascii=False, indent=2, allow_nan=False)
            print(sealed["digest"])
        else:
            print(json.dumps(assess_sealed(load(args.predictions), load(args.labels)), indent=2))
    except (KeyError, ImportError, ValueError, TypeError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
