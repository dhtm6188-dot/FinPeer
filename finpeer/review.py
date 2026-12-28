"""Multi-period and cross-document checks for manually mapped disclosures."""
from datetime import date
from decimal import Decimal as D, InvalidOperation
from urllib.parse import urlsplit

DEFAULTS = {"cash_min": "0.30", "debt_min": "0.25", "yield_max": "0.015",
            "conversion_max": "0.60"}


def amount(value):
    try:
        if isinstance(value, str) and D(value).is_finite():
            return D(value)
    except InvalidOperation:
        pass
    raise ValueError("Expected a finite decimal string.")


def nonnegative(value):
    result = amount(value)
    if result < 0:
        raise ValueError("Balance, scale or cost cannot be negative.")
    return result


def debt_total(parts):
    if not parts:
        raise ValueError("List the debt categories, including any zero balances.")
    return sum(map(nonnegative, parts.values()))


def ratio(top, bottom):
    return top / bottom if bottom > 0 else None


def indicators(row, thresholds=None):
    """Calculate each annual indicator before rounding display values."""
    custom = thresholds or {}
    if set(custom) - set(DEFAULTS):
        raise ValueError("Unknown threshold.")
    limits = {k: nonnegative(v) for k, v in (DEFAULTS | custom).items()}
    assets, cash, deposits, opening, equivalents, restricted, income, expense = (
        nonnegative(row[k]) for k in (
            "assets", "cash", "deposits", "opening_deposits", "cash_equivalents",
            "restricted_cash", "interest_income", "interest_expense"))
    debt = debt_total(row["debt"])
    mean_debt = (debt + debt_total(row["opening_debt"])) / 2
    cash_share, debt_share = ratio(cash, assets), ratio(debt, assets)
    cash_yield = ratio(income, (opening + deposits) / 2)
    cost = ratio(expense, mean_debt)
    spread = None if cost is None or cash_yield is None else (cost - cash_yield) * 100
    profit, cfo = amount(row["net_income"]), amount(row["operating_flow"])
    conversion = ratio(cfo, profit)
    complete = None not in (cash_share, debt_share, cash_yield, conversion)
    trigger = (cash_share > limits["cash_min"] and debt_share > limits["debt_min"]
               and cash_yield < limits["yield_max"]
               and conversion < limits["conversion_max"]) if complete else None
    return {
        "CASH-01": (cash_share, debt_share),
        "CASH-02": cash_yield,
        "CASH-03": (cost, spread),
        "CASH-04": ratio(amount(row["financing_flow"]), amount(row["cash_change"])),
        "CASH-05": (ratio(equivalents, cash), cash - equivalents - restricted),
        "EARN-01": conversion,
        "earnings_gap": profit - cfo,
        "trigger": trigger,
    }


def series(rows, thresholds=None):
    if not rows:
        raise ValueError("Provide at least one fiscal year.")
    results = []
    total = D(0)
    for i, row in enumerate(rows):
        if type(row["year"]) is not int or (i and row["year"] != rows[i-1]["year"] + 1):
            raise ValueError("Use consecutive fiscal years in ascending order.")
        result = indicators(row, thresholds)
        total += result.pop("earnings_gap")
        result["EARN-02"] = total
        results.append(result)
    return results


def comparison(pair):
    """Compare the same mapped fact across two filings."""
    a, b = pair["values"]
    if any(not isinstance(x, str) or not x.strip() for x in (a, b)):
        raise ValueError("Both fact values are required.")
    return a.strip() != b.strip()


def reconcile(group):
    """Compare input row sets, then test a proposed common-unit reconciliation."""
    def total(rows):
        if not rows:
            raise ValueError("Each period needs at least one row.")
        value = D(0)
        for entry in rows.values():
            scale = nonnegative(entry["scale"])
            if not scale or entry["unit"] != group["base_unit"]:
                raise ValueError("Use positive scales and the same base unit.")
            value += nonnegative(entry["value"]) * scale
        return value

    if not group["base_unit"]:
        raise ValueError("Specify the common unit.")
    opening, closing = total(group["opening"]), total(group["closing"])
    production, sales = total(group["made"]), total(group["sold"])
    residual = closing - (opening + production - sales)
    return {"CROSS-02": set(group["opening"]) != set(group["closing"]),
            "CROSS-03": abs(residual) <= nonnegative(group["tolerance"]),
            "components": (opening, production, sales, closing), "residual": residual}


def references(case, pages):
    if not pages:
        raise ValueError("Source pages are required.")
    links = []
    for loc in pages:
        name, page = loc.split(":")
        src = case["sources"][name]
        url = src["url"]
        if (urlsplit(url).scheme != "https" or not urlsplit(url).hostname
                or not page.isdigit() or int(page) < 1):
            raise ValueError("Expected an HTTPS link and a positive page number.")
        if date.fromisoformat(src["published"]) > date.fromisoformat(case["as_of"]):
            raise ValueError("Source published after the case cutoff.")
        links.append(f"[{name} p.{page}]({url}#page={page})")
    return " · ".join(links)


def render_review(case, lang):
    def tr(en, zh):
        return zh if lang == "zh" else en

    na = tr("N/A", "不适用")

    def pct(v):
        return na if v is None else f"{v:.2%}"

    def pp(v):
        return na if v is None else f"{v:.2f} " + tr("pp", "个百分点")

    if not case.get("as_of"):
        raise ValueError("Supply the case cutoff in as_of.")
    output = ["", tr(f"**Information cutoff** {case['as_of']}", f"**信息截止日** {case['as_of']}")]
    if case.get("retrospective"):
        output += ["", tr("> Retrospective check using originally reported figures. The outcome was known when the rules were chosen. The thresholds have no independent validation.",
                          "> 本次回看使用原始披露。选择规则时已知事后结果，阈值尚未经过独立验证。")]
    if "annual" in case:
        rows = case["annual"]
        if not rows or rows[-1]["year"] != case["year"]:
            raise ValueError("Annual data must end in the case year.")
        limits = DEFAULTS | case.get("thresholds", {})
        results = series(rows, limits)
        output += ["", tr("## Liquidity and earnings", "## 流动性与盈利质量"), "",
                   tr("Amounts are in yuan. Spreads are in percentage points. N/A means a denominator was nonpositive.",
                      "金额单位为元。利差按百分点列示。分母非正时比率不适用。"), "",
                   tr("| Check | Measure |", "| 规则 | 指标 |") + "".join(f" {r['year']} |" for r in rows),
                   "|---|---|" + "---:|" * len(rows)]
        lines = [
            ("CASH-01", "Cash / assets", "货币资金占总资产", lambda r: pct(r["CASH-01"][0])),
            ("CASH-01", "Selected debt / assets", "所列有息债务占总资产", lambda r: pct(r["CASH-01"][1])),
            ("CASH-02", "Implied deposit yield", "估算存款收益率", lambda r: pct(r["CASH-02"])),
            ("CASH-03", "Estimated financing cost", "估算融资成本率", lambda r: pct(r["CASH-03"][0])),
            ("CASH-03", "Cost minus yield", "融资成本率减存款收益率", lambda r: pp(r["CASH-03"][1])),
            ("CASH-04", "Net financing / cash increase", "筹资净流入占现金净增加额", lambda r: pct(r["CASH-04"])),
            ("CASH-05", "Cash and equivalents / cash balance", "现金及现金等价物占货币资金", lambda r: pct(r["CASH-05"][0])),
            ("CASH-05", "Residual after restricted cash", "扣除受限资金后差额", lambda r: f"{r['CASH-05'][1]:,.2f}"),
            ("EARN-01", "Operating cash flow / net income", "经营现金流净额占净利润", lambda r: pct(r["EARN-01"])),
            ("EARN-02", "Cumulative profit less operating cash flow", "累计净利润减累计经营现金流净额", lambda r: f"{r['EARN-02']:,.2f}"),
        ]
        for code, en, zh, fmt in lines:
            output.append(f"| {code} | {tr(en, zh)} |" + "".join(f" {fmt(r)} |" for r in results))
        states = {None: na, True: tr("Review", "待复核"), False: tr("No trigger", "未触发")}
        output.append(tr("| **Joint screen** | All four conditions |", "| **联合筛查** | 四项同时满足 |") +
                      "".join(f" **{states[r['trigger']]}** |" for r in results))
        a, b, c, d = (f"{(amount(limits[k])*100).normalize():f}%" for k in DEFAULTS)
        output += ["", tr(f"Review when cash/assets > {a}, debt/assets > {b}, implied yield < {c}, and cash conversion < {d}. Compare daily balances, restrictions, financing terms and cash budgets by entity.",
                          f"货币资金占比 > {a}、债务占比 > {b}、估算收益率 < {c} 且利润现金含量 < {d} 时提示复核。请按主体核查日均余额、受限情况、融资条款和资金预算。"), "",
                   tr("Rates use opening and closing balances. Net financing can exceed the increase in cash when other flows are negative. A zero cash residual reconciles disclosures but cannot confirm bank balances.",
                      "利率按期初期末平均余额估算。其他现金流为负时，筹资净流入可能超过现金净增额。差额为零仅说明披露数字相符，不能证明银行余额真实。"), ""]
        for row in rows:
            output.append(f"- {row['year']} · " + references(case, row["pages"]))

    for fact in case.get("facts", []):
        a, b = fact["values"]
        if len(fact["pages"]) != 2:
            raise ValueError("Provide two page references per fact.")
        status = tr("Different", "存在差异") if comparison(fact) else tr("Matches", "一致")
        output += ["", f"## CROSS-01 · {fact['label']} · {status}", "",
                   f"{a} → {b}", "", tr("Check the original record for a possible transcription error.",
                                        "请核对原始凭证，排除录入错误。"), "", references(case, fact["pages"])]
    for group in case.get("groups", []):
        r = reconcile(group)
        a, b, c, d = r["components"]
        unit = group["base_unit"]
        scope = tr("Row labels changed", "行标签有变化") if r["CROSS-02"] else tr("Same row labels", "行标签一致")
        status = tr("Within tolerance", "在容差内") if r["CROSS-03"] else tr("Review", "待复核")
        output += ["", f"## CROSS-02 · {group['label']} · {scope}", "",
                   ", ".join(group["opening"]) + " → " + ", ".join(group["closing"]), "",
                   tr("Verify the proposed grouping before combining rows.", "合并前请复核分组口径。"), "",
                   f"## CROSS-03 · {group['label']} · {status}", "",
                   tr("Closing stock less expected stock", "期末数量减推算数量") +
                   f" = {d:,} − ({a:,} + {b:,} − {c:,}) = **{r['residual']:,} {unit}**. " +
                   tr("Tolerance", "容差") + f" ±{group['tolerance']} {unit}.", "",
                   references(case, group["pages"])]
    return output
