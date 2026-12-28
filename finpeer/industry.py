"""Label-free peer thresholds for a common reporting-year cutoff."""
import argparse
from collections import defaultdict
from decimal import Decimal as D
from datetime import date
import json
from pathlib import Path
from statistics import median

from .screen import DEFAULT_CUTOFF, WEIGHTS, evaluate

MIN_PEERS = 5
DEFAULTS = {"cash_with_debt": D(".20"), "debt": D(".20"), "inventory_concentration": D(".40"),
            "weak_conversion": D(".60"), "prior_weak_conversion": D(".60")}
FIELDS = {"cash_with_debt": "cash_ratio", "debt": "debt_ratio", "inventory_concentration": "inventory_ratio",
          "weak_conversion": "conversion", "prior_weak_conversion": "prior_conversion"}


def thresholds(peers):
    """Use the same fallback independently for each measure with too few peers."""
    limits, counts = DEFAULTS.copy(), {}
    for key, field in FIELDS.items():
        values = [p[field] for p in peers if p[field] is not None]
        counts[key] = len(values)
        if len(values) < MIN_PEERS:
            continue
        mid = median(values)
        if key == "debt":
            limits[key] = min(D(".30"), max(DEFAULTS[key], mid))
        elif key == "cash_with_debt":
            limits[key] = min(D(".30"), max(DEFAULTS[key], mid + D(".05")))
        elif key == "inventory_concentration":
            limits[key] = min(D(".70"), max(DEFAULTS[key], mid + D(".10")))
        else:
            limits[key] = max(D(0), min(DEFAULTS[key], mid))
    for field in ("receivables_excess", "cash_ratio"):
        values = [p[field] for p in peers if p[field] is not None]
        counts[field] = len(values)
        limits[field] = median(values) if len(values) >= MIN_PEERS else None
    return limits, counts


def adjust(base, peers):
    limits, counts = thresholds(peers)
    flags = base["signals"].copy()
    for key, field in FIELDS.items():
        value = base[field]
        if key == "cash_with_debt":
            flags[key] = flags[key] and value >= limits[key]
        elif key in ("debt", "inventory_concentration"):
            flags[key] = value >= limits[key]
        else:
            flags[key] = value is not None and value < limits[key]
    # Do not let a high-inventory industry mask an exceptional cash/debt combination.
    protected = (limits["cash_ratio"] is not None and base["signals"]["cash_with_debt"]
                 and base["cash_ratio"] - limits["cash_ratio"] >= D(".10"))
    if protected:
        flags = base["signals"].copy()
    accelerated = (limits["receivables_excess"] is not None and flags["receivables_growth"]
                   and flags["weak_conversion"] and flags["prior_weak_conversion"]
                   and base["receivables_excess"] - limits["receivables_excess"] >= D(".20"))
    cutoff = DEFAULT_CUTOFF - int(accelerated)
    score = sum(WEIGHTS[k] for k, v in flags.items() if v)
    return dict(peer_count=len(peers), counts=counts, limits=limits,
                raw_score=base["score"], score=score, signals=flags,
                cutoff=cutoff, protected=protected, accelerated=accelerated,
                fallback=len(peers) < MIN_PEERS,
                removed=[k for k, v in base["signals"].items() if v and not flags[k]],
                legacy_alert=base["score"] >= DEFAULT_CUTOFF,
                alert=score >= cutoff)


def identity(row):
    issuer, group, year = row["issuer"], row["industry"], row["year"]
    if not all(isinstance(s, str) and s.strip() for s in (issuer, group)):
        raise ValueError("Use nonempty issuer and industry strings.")
    if type(year) is not int or not 1900 <= year <= 9999:
        raise ValueError("Use a four-digit fiscal year.")
    return issuer.strip().casefold(), group.strip().casefold(), year


def cohort(records, as_of):
    """Score eligible records without consulting labels. Preserve input order."""
    cutoff = date.fromisoformat(as_of)
    seen, pool, rows = set(), defaultdict(dict), []
    for row in records:
        issuer, group, year = identity(row)
        if (issuer, year) in seen:
            raise ValueError("Duplicate issuer-year.")
        seen.add((issuer, year))
        published = date.fromisoformat(row["published"])
        if published.year < year:
            raise ValueError("Publication precedes fiscal year.")
        reason = None
        if published > cutoff:
            reason = "after_cutoff"
        else:
            raw = evaluate(row["inputs"])
            if raw is None:
                reason = "unscored"
            else:
                pool[(group, year)][issuer] = raw
        rows.append((row, issuer, (group, year), reason))
    results = []
    for row, issuer, key, reason in rows:
        result = {k: row[k] for k in ("issuer", "industry", "year", "published")}
        result["status"] = reason or "scored"
        if reason is None:
            members = pool[key]
            peers = [v for k, v in members.items() if k != issuer]
            result.update(adjust(members[issuer], peers))
        results.append(result)
    return results


def paired(records, results):
    """Join binary outcomes after scoring. Each issuer contributes at most once."""
    from .benchmark import metrics
    seen, scored = set(), []
    for r, y in zip(records, results, strict=True):
        issuer = identity(r)[0]
        if identity(r) != identity(y) or issuer in seen:
            raise ValueError("Match one result per distinct issuer in original order.")
        seen.add(issuer)
        if y["status"] == "scored":
            scored.append((r["positive"], y))
    def report(key):
        pairs = [(label, y[key]) for label, y in scored]
        if any(type(label) is not bool for label, _ in pairs):
            raise ValueError("Outcome labels must be boolean.")
        if len({label for label, _ in pairs}) == 2:
            return metrics(pairs)
        if not pairs:
            raise ValueError("No eligible issuers.")
        # Single-class stress panels cannot identify both rates.
        n = len(pairs)
        alerts = sum(flag for _, flag in pairs)
        cases = pairs[0][0]
        correct = alerts if cases else n - alerts
        return dict(tp=alerts if cases else 0, fn=n-alerts if cases else 0,
                    fp=0 if cases else alerts, tn=0 if cases else n-alerts,
                    accuracy=correct/n, recall=alerts/n if cases else None,
                    fpr=None if cases else alerts/n, balanced_accuracy=None,
                    precision=float(cases) if alerts else None)
    return dict(eligible=len(scored), excluded=len(seen)-len(scored),
                fixed=report("legacy_alert"), adaptive=report("alert"))


def markdown(output, lang="en"):
    """Summarize decisions with denominators and per-measure thresholds."""
    def tr(en, zh):
        return zh if lang == "zh" else en

    def pct(value):
        return "—" if value is None else f"{value:.2%}"

    def cell(value):
        return str(value).replace("|", "&#124;").replace("\n", " ").replace("<", "&lt;")

    out = [tr("# Peer review", "# 行业复核"), "",
           tr("As of ", "截至 ") + output["as_of"], "",
           tr("Thresholds exclude each issuer from its own peer group. A flag requests a review and does not establish wrongdoing.",
              "各公司的同行基准均排除自身。预警只提示复核，不能据此认定违规。")]
    if "metrics" in output:
        out += ["", tr("| Screen | TP | FN | FP | TN | Recall | False positive rate |",
                       "| 规则 | 命中 | 漏报 | 误报 | 正确未报 | 召回率 | 误报率 |"),
                "|---|---:|---:|---:|---:|---:|---:|"]
        for key, title in [("fixed", tr("Fixed", "固定")), ("adaptive", tr("Adaptive", "自适应"))]:
            m = output["metrics"][key]
            out.append(f"| {title} | {m['tp']} | {m['fn']} | {m['fp']} | {m['tn']} | "
                       f"{pct(m['recall'])} | {pct(m['fpr'])} |")
    out += ["", tr("## Decisions and thresholds", "## 结果与阈值"), "",
            tr("Scores show fixed → adaptive. Conversion limits appear in current / prior order. A dash means unavailable.",
               "分数按固定 → 自适应展示，利润现金含量阈值按本年和上年排列。横线表示无法计算。"), "",
            tr("| Issuer | Industry | FY | Peers | Score | Cutoff | Alert | Debt | Cash | Inventory | Conversion | Notes |",
               "| 公司 | 行业 | 年度 | 同行数 | 得分 | 预警线 | 提示 | 债务 | 现金 | 存货 | 利润现金含量 | 备注 |"),
            "|---|---|---:|---:|---:|---:|---|---:|---:|---:|---|---|"]
    for r in output["results"]:
        start = f"| {cell(r['issuer'])} | {cell(r['industry'])} | {r['year']} |"
        if r["status"] != "scored":
            why = (tr("After cutoff", "晚于截止日") if r["status"] == "after_cutoff"
                   else tr("Unscored", "不可评分"))
            out.append(start + " — | — | — | — | — | — | — | — | " + why + " |")
            continue
        limits = r["limits"]
        notes = []
        if r["fallback"]:
            notes.append(tr("Fixed fallback", "沿用固定阈值"))
        elif any(n < MIN_PEERS for n in r["counts"].values()):
            notes.append(tr("Some measures unavailable", "部分指标同行不足"))
        if r["protected"]:
            notes.append(tr("Original score retained", "保留原分"))
        if r["accelerated"]:
            notes.append(tr("Receivables exception", "应收异常"))
        flag = tr("Yes", "是") if r["alert"] else tr("No", "否")
        out.append(start + f" {r['peer_count']} | {r['raw_score']} → {r['score']} | "
                   f"{r['cutoff']} | {flag} | {pct(limits['debt'])} | "
                   f"{pct(limits['cash_with_debt'])} | {pct(limits['inventory_concentration'])} | "
                   f"{pct(limits['weak_conversion'])} / {pct(limits['prior_weak_conversion'])} | "
                   + ", ".join(notes) + " |")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--metrics", action="store_true", help="Evaluate binary labels after scoring.")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    parser.add_argument("--lang", choices=["en", "zh"], default="en", help="Markdown language")
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_text(encoding="utf-8"))
        records = data["records"]
        results = cohort(records, data["as_of"])
        output = {"as_of": data["as_of"], "results": results}
        if args.metrics:
            output["metrics"] = paired(records, results)
        if args.format == "md":
            print(markdown(output, args.lang), end="")
        else:
            print(json.dumps(output, indent=2, default=str, ensure_ascii=False))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
