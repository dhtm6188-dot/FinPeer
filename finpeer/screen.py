"""Interpretable annual review signals, computed before rounding."""
from decimal import Decimal as D

from .review import amount, nonnegative, ratio

WEIGHTS = {
    "debt": 1, "cash_with_debt": 2, "low_yield_with_debt": 1,
    "weak_conversion": 1, "prior_weak_conversion": 1,
    "inventory_concentration": 2, "receivables_growth": 1,
}
DEFAULT_CUTOFF = 5


def evaluate(row):
    assets, cash, debt, deposits, opening, income, stock, ar, prior_ar, sales, prior_sales = (
        nonnegative(row[k]) for k in (
            "assets", "cash", "debt", "deposits", "opening_deposits", "interest_income",
            "inventory", "receivables", "prior_receivables", "revenue", "prior_revenue"))
    profit, cfo, old_profit, old_cfo = (amount(row[k]) for k in (
        "net_income", "operating_flow", "prior_net_income", "prior_operating_flow"))
    if not assets or not (deposits + opening) or profit <= 0:
        return None
    cash_ratio = cash / assets
    debt_ratio = debt / assets
    implied = income * 2 / (deposits + opening)
    conversion = cfo / profit
    prev = ratio(old_cfo, old_profit)
    excess = ar / prior_ar - sales / prior_sales if prior_ar and prior_sales else None
    base = (cash_ratio > D(".30") and debt_ratio > D(".25")
            and implied < D(".015") and conversion < D(".60"))
    leveraged = debt_ratio >= D(".20")
    signals = {
        "debt": leveraged,
        "cash_with_debt": leveraged and cash_ratio >= D(".20"),
        "low_yield_with_debt": leveraged and implied < D(".015"),
        "weak_conversion": conversion < D(".60"),
        "prior_weak_conversion": prev is not None and prev < D(".60"),
        "inventory_concentration": stock / assets >= D(".40"),
        "receivables_growth": (excess is not None and excess > D(".20")
                               and ar / assets >= D(".10")),
    }
    return dict(baseline=base, score=sum(WEIGHTS[k] for k, v in signals.items() if v),
                signals=signals, cash_ratio=cash_ratio, debt_ratio=debt_ratio,
                yield_proxy=implied, conversion=conversion, prior_conversion=prev,
                inventory_ratio=stock / assets, receivables_excess=excess)


LABELS = {
    "debt": ("Debt / assets ≥ 20%", "债务占比 ≥ 20%"),
    "cash_with_debt": ("Both cash and debt ≥ 20% of assets", "现金及债务占比均 ≥ 20%"),
    "low_yield_with_debt": ("Debt ≥ 20% and deposit yield < 1.5%", "债务占比 ≥ 20% 且估算收益率 < 1.5%"),
    "weak_conversion": ("Cash conversion < 60%", "利润现金含量 < 60%"),
    "prior_weak_conversion": ("Prior cash conversion < 60%", "上年利润现金含量 < 60%"),
    "inventory_concentration": ("Inventory / assets ≥ 40%", "存货占比 ≥ 40%"),
    "receivables_growth": ("Receivables ≥ 10% of assets and growth > sales growth + 20 pp",
                           "应收占比 ≥ 10% 且增速超过收入增速 20 个百分点以上"),
}


def render_screen(case, lang):
    from .review import references

    def tr(en, zh):
        return zh if lang == "zh" else en

    def fmt(v):
        return tr("N/A", "不适用") if v is None else f"{v:.2%}"

    section = case["screen"]
    result = evaluate(section["inputs"])
    refs = (tr("Synthetic data", "虚构示例") if case.get("synthetic") is True
            else references(case, section["pages"]))
    out = ["", tr("## Review priority · v0.3.0", "## 复核优先级 · v0.3.0"), ""]
    if result is None:
        return out + [tr("Unscored. Check total assets, average deposits and net profit.",
                         "无法评分，请核查总资产、平均存款和净利润。"), "", refs]
    score = result["score"]
    level = (tr("Priority review", "优先复核") if score >= DEFAULT_CUTOFF else
             tr("Watch", "观察") if score >= 3 else tr("Below watch level", "未达到观察线"))
    out += [f"**{score}/9 · {level}**", "",
            tr("Only scores of 5 or more count as alerts. Points are not probabilities.",
               "仅 5 分及以上计为预警。分数不代表概率。"), "",
            tr("| Signal | Points |", "| 信号 | 得分 |"), "|:---|---:|"]
    for key, active in result["signals"].items():
        out.append(f"| {tr(*LABELS[key])} | {WEIGHTS[key] if active else 0} |")
    out += ["", tr("| Measure | Value |", "| 指标 | 数值 |"), "|:---|---:|"]
    for key, en, zh in [
        ("cash_ratio", "Cash / assets", "资金占比"), ("debt_ratio", "Debt / assets", "债务占比"),
        ("yield_proxy", "Deposit yield proxy", "估算存款收益率"),
        ("conversion", "Operating cash flow / profit", "利润现金含量"),
        ("prior_conversion", "Prior cash conversion", "上年利润现金含量"),
        ("inventory_ratio", "Inventory / assets", "存货占比")]:
        out.append(f"| {tr(en, zh)} | {fmt(result[key])} |")
    gap = result["receivables_excess"]
    value = fmt(None) if gap is None else f"{gap*100:.2f} " + tr("pp", "个百分点")
    out.append(f"| {tr('Receivables growth less sales growth', '应收增速减收入增速')} | {value} |")
    status = tr("Review", "待复核") if result["baseline"] else tr("No alert", "未触发")
    return out + ["", f"v0.2.0 · {status}", "", refs]
