"""Run deterministic checks on a local JSON case. No network or PDF dependency."""
from decimal import Decimal, ROUND_HALF_UP

from .review import render_review, references
from .screen import render_screen


def money(s):
    if not isinstance(s, str) or not Decimal(s).is_finite():
        raise ValueError("Use finite decimal strings for amounts and percentages.")
    return Decimal(s)


def units(d, lang="en"):
    values = [d[k] for k in ("opening", "made", "sold", "ending")]
    if any(type(v) is not int or v < 0 for v in values):
        raise ValueError("Quantities must be nonnegative integers.")
    start, made, sold, end = values
    other = d["other_net"]
    if other is not None and type(other) is not int:
        raise ValueError("Other net movements must be an integer or null.")
    base = start + made - sold
    delta = end - base - (other or 0)
    if lang == "en":
        note = ("Other stock movements are unknown and excluded from this estimate."
                if other is None else f"Other net movements add {other:+,} to the estimate.")
        return ("QTY-01", "Inventory quantities", "Needs explanation" if delta else "Matches",
                f"{d['product']} ({d['unit']}). Opening stock {start:,} + production {made:,} "
                f"− sales {sold:,} = {base:,}. {note} "
                f"Reported closing stock is {end:,}. Reported minus expected is **{delta:,} {d['unit']}**.",
                "Verify the product scope and units. Check for samples, internal transfers, returns, "
                "research use, and write-offs before inferring a physical shortage.")
    detail = "其他净变动未知，按简式比较" if other is None else f"另计其他净变动 {other:+,}"
    return ("QTY-01", "产销存数量", "待解释" if delta else "算术一致",
            f"{d['product']}（{d['unit']}）期初 {start:,} + 生产 {made:,} − 销售 {sold:,} = {base:,}。"
            f"期末披露 {end:,}。{detail}，披露减推算为 **{delta:,} {d['unit']}**。",
            "先核对产品范围与计量单位，再查研发领用、赠样、内部转用、退货及报废。差额不能推定为实物短缺。")


def clients(d, lang="en"):
    revenue = money(d["revenue_yuan"])
    top = money(d["top5_wan"])
    details = d.get("new_in_top5_wan")
    amounts = list(map(money, details if details is not None else []))
    if revenue <= 0 or len(amounts) > 5 or any(x < 0 for x in amounts) or sum(amounts) > top:
        raise ValueError("Check revenue, customer count, and the scale of the sales amounts.")
    def percent(wan):
        return (wan * 10000 * 100 / revenue).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    actual = percent(top)
    reported = money(d["reported_percent"])
    if lang == "en":
        return ("REV-01", "Customer concentration", "Matches" if actual == reported else "Review",
                f"Sales to the five largest customers totaled {top * 10000:,.2f} yuan. "
                f"Dividing by annual revenue of {revenue:,.2f} yuan gives **{actual}%**. "
                f"The report shows {reported}%. " +
                ("New customer detail is unavailable." if details is None else
                 f"New customers among the top five "
                f"({len(amounts)}) accounted for {sum(amounts) * 10000:,.2f} yuan, "
                f"or **{percent(sum(amounts))}%** of annual revenue."),
                "Check which entities are consolidated and how related customers are grouped. "
                "The calculation rounds to two decimal places. Published amounts may also be rounded.")
    return ("REV-01", "前五大客户销售占比", "算术一致" if actual == reported else "待复核",
            f"{top:,} 万元 × 10,000 ÷ {revenue:,} 元 = **{actual}%**，披露 {reported}%。"
            + ("未提供新增客户明细。" if details is None else
               f"其中 {len(amounts)} 家新增客户合计 {sum(amounts):,} 万元，占全年营收 **{percent(sum(amounts))}%**。"),
            "核对合并范围、关联方合并列示口径和分母。占比按两位小数比较，销售额本身也可能经过舍入。")


def inventory(d, lang="en"):
    start, end, loss, reported = (money(d[k]) for k in
        ("opening_net_yuan", "closing_net_yuan", "signed_loss_yuan", "cash_adjustment_yuan"))
    expected = start - end + loss
    if lang == "en":
        return ("CF-01", "Inventory adjustment to operating cash flow",
                "Matches" if expected == reported else "Review",
                f"Opening net inventory {start:,} − closing net inventory {end:,} "
                f"+ signed inventory gain or loss ({loss:,}) = **{expected:,} yuan**. "
                f"The cash flow reconciliation shows {reported:,} yuan.",
                "This check uses the indirect method. Changes in consolidation, currency translation, "
                "or noncash transfers may affect the adjustment.")
    return ("CF-01", "经营现金流中的存货调整", "算术一致" if expected == reported else "待复核",
            f"期初存货净额 {start:,} − 期末净额 {end:,} + 带符号的存货跌价损益（{loss:,}）"
            f"= **{expected:,} 元**，现金流补充资料列示 {reported:,} 元。",
            "这是间接法调节项。跨公司使用前需检查合并范围变化、汇率折算、非现金转用等影响。")


RULES = {"units": units, "clients": clients, "inventory": inventory}


def render(case, lang="en"):
    if lang == "en":
        out = [f"# {case['company']} · {case['year']} annual report checks", "",
               "These checks compare reported figures. A match cannot verify a transaction, "
               "and a discrepancy alone cannot establish wrongdoing."]
        if case.get("synthetic") is True:
            out.extend(["", "> Synthetic example. All entities and figures are fictional."])
    elif lang == "zh":
        out = [f"# {case['company']} · {case['year']} 年报复核", "",
               "仅检查披露数据之间的关系。算术一致不能验证交易真实，待解释也不代表造假。"]
        if case.get("synthetic") is True:
            out.extend(["", "> 教学用合成数据，所有数值及主体均为虚构。"])
    else:
        raise ValueError("Choose en or zh.")
    used = "annual" in case or bool(case.get("facts") or case.get("groups"))
    if used:
        out.extend(render_review(case, lang))
    if "screen" in case:
        out.extend(render_screen(case, lang))
        used = True
    for key, fn in RULES.items():
        if key not in case:
            continue
        used = True
        d = case[key]
        code, name, status, calc, context = fn(d, lang)
        if "as_of" in case and not case.get("synthetic"):
            references(case, d["pages"])
        refs = []
        for loc in d["pages"]:
            source, page = loc.split(":")
            if case.get("synthetic") is True and source == "demo" and page.isdigit() and int(page)>0:
                refs.append(f"Synthetic example · page {page}" if lang == "en" else f"合成示例 · 第 {page} 页")
                continue
            url = case["sources"][source]["url"]
            if not url.startswith("https://") or not page.isdigit() or int(page) < 1:
                raise ValueError("Use an HTTPS source and a positive page number.")
            year = case["year"] - (source == "previous")
            label = f"{year} annual report, page {page}" if lang == "en" else f"{year} 年报第 {page} 页"
            refs.append(f"[{label}]({url}#page={page})")
        if not refs:
            raise ValueError("Each check needs at least one source.")
        out.extend(["", f"## {code} · {name} · {status}", "", calc, "", context, "", " · ".join(refs)])
    if not used:
        raise ValueError("No supported checks were supplied.")
    return "\n".join(out) + "\n"
