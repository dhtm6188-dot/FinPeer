"""Run deterministic checks on a local JSON case. No network or PDF dependency."""
from decimal import Decimal, ROUND_HALF_UP


def money(s):
    if not isinstance(s, str) or not Decimal(s).is_finite():
        raise ValueError("金额和百分比须使用有限十进制字符串")
    return Decimal(s)


def units(d):
    values = [d[k] for k in ("opening", "made", "sold", "ending")]
    if any(type(v) is not int or v < 0 for v in values):
        raise ValueError("数量应为非负整数")
    start, made, sold, end = values
    other = d["other_net"]
    if other is not None and type(other) is not int:
        raise ValueError("其他净变动应为整数或 null")
    base = start + made - sold
    delta = end - base - (other or 0)
    detail = "其他净变动未知，按简式比较" if other is None else f"另计其他净变动 {other:+,}"
    return ("QTY-01", "产销存数量", "待解释" if delta else "算术一致",
            f"{d['product']}（{d['unit']}）期初 {start:,} + 生产 {made:,} − 销售 {sold:,} = {base:,}。"
            f"期末披露 {end:,}。{detail}，披露减推算为 **{delta:,} {d['unit']}**。",
            "先核对产品范围与计量单位，再查研发领用、赠样、内部转用、退货及报废。差额不能推定为实物短缺。")


def clients(d):
    revenue = money(d["revenue_yuan"])
    top = money(d["top5_wan"])
    amounts = list(map(money, d["new_in_top5_wan"]))
    if revenue <= 0 or len(amounts) > 5 or any(x < 0 for x in amounts) or sum(amounts) > top:
        raise ValueError("检查营收、客户数量与金额口径")
    def percent(wan):
        return (wan * 10000 * 100 / revenue).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    actual = percent(top)
    reported = money(d["reported_percent"])
    return ("REV-01", "前五大客户销售占比", "算术一致" if actual == reported else "待复核",
            f"{top:,} 万元 × 10,000 ÷ {revenue:,} 元 = **{actual}%**，披露 {reported}%。"
            f"其中 {len(amounts)} 家新增客户合计 {sum(amounts):,} 万元，占全年营收 **{percent(sum(amounts))}%**。",
            "核对合并范围、关联方合并列示口径和分母。占比按两位小数比较，销售额本身也可能经过舍入。")


def inventory(d):
    start, end, loss, reported = (money(d[k]) for k in
        ("opening_net_yuan", "closing_net_yuan", "signed_loss_yuan", "cash_adjustment_yuan"))
    expected = start - end + loss
    return ("CF-01", "经营现金流中的存货调整", "算术一致" if expected == reported else "待复核",
            f"期初存货净额 {start:,} − 期末净额 {end:,} + 带符号的存货跌价损益（{loss:,}）"
            f"= **{expected:,} 元**，现金流补充资料列示 {reported:,} 元。",
            "这是间接法调节项。跨公司使用前需检查合并范围变化、汇率折算、非现金转用等影响。")


RULES = {"units": units, "clients": clients, "inventory": inventory}


def render(case):
    out = [f"# {case['company']} · {case['year']} 年报复核", "",
           "仅检查披露数据之间的关系。算术一致不能验证交易真实，待解释也不代表造假。"]
    if case.get("synthetic") is True:
        out.extend(["", "> 教学用合成数据，所有数值及主体均为虚构。"])
    used = False
    for key, fn in RULES.items():
        if key not in case:
            continue
        used = True
        d = case[key]
        code, name, status, calc, context = fn(d)
        refs = []
        for loc in d["pages"]:
            source, page = loc.split(":")
            if case.get("synthetic") is True and source == "demo" and page.isdigit() and int(page)>0:
                refs.append(f"合成示例 · 第 {page} 页")
                continue
            url = case["sources"][source]["url"]
            if not url.startswith("https://") or not page.isdigit() or int(page) < 1:
                raise ValueError("需要 HTTPS 来源及有效页码")
            year = case["year"] - (source == "previous")
            refs.append(f"[{year} 年报第 {page} 页]({url}#page={page})")
        if not refs:
            raise ValueError("检查必须提供来源")
        out.extend(["", f"## {code} · {name} · {status}", "", calc, "", context, "", " · ".join(refs)])
    if not used:
        raise ValueError("没有可运行的规则")
    return "\n".join(out) + "\n"
