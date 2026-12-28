"""Deterministic annual narrative features and point-in-time external checks."""
from datetime import date
from decimal import Decimal
from math import isfinite, log
import re
from statistics import pstdev

from .experiment import identifier

TERMS = {
    "collections": r"回款|应收账款|应收款项|收款|资金周转",
    "distress": r"逾期|拖欠|坏账|减值|违约|诉讼|仲裁|冻结",
    "stock": r"存货|库存|积压|滞销|跌价",
    "uncertainty": r"不确定|可能|预计|或将|风险|尚未",
}
TEXT = (*TERMS, "numeric_density", "repeat_share")
EXTERNAL = ("excess_return", "drawdown", "volatility", "growth_price_gap")
START = re.compile(r"第[二三四五六七八九十0-9]+节(?:管理层讨论与分析|经营情况讨论与分析|董事会报告|管理层分析与讨论)")
STOP = re.compile(r"第[一二三四五六七八九十0-9]+节(?:重要事项|公司治理|环境|重大事项|社会责任|股份变动|监事会报告)")
HAN = re.compile(r"[\u4e00-\u9fff]")


def narrative(text):
    """Select a management section, skipping table-of-contents matches."""
    lines = [re.sub(r"\s+", "", line) for line in text.splitlines()]
    start = next((i for i, s in enumerate(lines)
                  if START.fullmatch(s.strip("：:、。"))), None)
    if start is None:
        return ""
    selected = []
    count = 0
    for line in lines[start+1:]:
        if STOP.match(line):
            break
        if not line or re.fullmatch(r"[0-9/]+", line):
            continue
        # Ignore explicit investigation and sanction language, even in contemporary text.
        if re.search(r"处罚|立案|证监|警示函|调查通知|纪律处分|退市|会计差错更正", line):
            continue
        selected.append(line)
        count += len(HAN.findall(line))
        if count >= 28000:
            break
    body = "".join(selected)
    matches = list(HAN.finditer(body))
    if len(matches) < 300:
        return ""
    return body[:matches[27999].end()] if len(matches) >= 28000 else body


def text_features(text):
    section = narrative(text)
    if not section:
        return [None] * len(TEXT)
    n = len(HAN.findall(section))
    rates = [1000 * len(re.findall(pattern, section))/n for pattern in TERMS.values()]
    sentences = [s for s in re.split(r"[。！？；]", section) if len(HAN.findall(s)) >= 12]
    repeats = 1 - len(set(sentences))/len(sentences) if sentences else 0.0
    return rates + [1000 * len(re.findall(r"\d[\d,.]*%?", section))/n, repeats]


def _series(values, year):
    series = {}
    last = None
    for stamp, value in values:
        day = date.fromisoformat(stamp)
        price = float(value)
        if day.year != year or (last is not None and day <= last):
            raise ValueError("Require unique, increasing closes within the fiscal year.")
        if not isfinite(price) or price <= 0:
            raise ValueError("Expected a positive close.")
        series[day] = price
        last = day
    return series


def market_features(row, evidence):
    if identifier(row["issuer"]) != identifier(evidence["issuer"]) or row["year"] != evidence["year"]:
        raise ValueError("Mismatched evidence identity or fiscal year.")
    stock = _series(evidence["closes"], row["year"])
    index = _series(evidence["index"], row["year"])
    overlap = sorted(stock.keys() & index.keys())
    if len(overlap) < 120 or overlap[0].month > 3 or overlap[-1].month < 10:
        return [None]*len(EXTERNAL)
    a, b = overlap[0], overlap[-1]
    excess = log(stock[b]/stock[a]) - log(index[b]/index[a])
    peak = stock[a]
    drawdown = 0.0
    returns = []
    for prior, current in zip(overlap, overlap[1:]):
        peak = max(peak, stock[current])
        drawdown = max(drawdown, 1-stock[current]/peak)
        returns.append(log(stock[current]/stock[prior]))
    growth = log(float(row["inputs"]["revenue"])/float(row["inputs"]["prior_revenue"]))
    return [excess, drawdown, pstdev(returns), growth-excess]


def reconcile_quarters(row, evidence, tolerance="1.00"):
    """Compare separately filed nine-month sales with the first three annual-table quarters."""
    if identifier(row["issuer"]) != identifier(evidence["issuer"]) or row["year"] != evidence["year"]:
        raise ValueError("Mismatched Q3 evidence.")
    t = date.fromisoformat(evidence["published"])
    if not date(row["year"], 9, 30) < t <= date(row["year"], 12, 31) or t >= date.fromisoformat(row["published"]):
        raise ValueError("Q3 release must precede the annual report and be in fiscal Q4.")
    if not evidence["source_sha256"] or evidence["source_sha256"] == row["source_sha256"]:
        raise ValueError("Use a distinct Q3 filing.")
    def number(s):
        v = Decimal(s)
        if not v.is_finite():
            raise ValueError("Non-finite amount.")
        return v
    q = list(map(number, evidence["quarters"]))
    tol = number(tolerance)
    if len(q) != 4 or tol < 0:
        raise ValueError("Supply four quarters and a nonnegative tolerance.")
    if abs(sum(q)-number(row["inputs"]["revenue"])) > tol:
        raise ValueError("Annual table does not reconcile. Review scope, units or extraction.")
    gap = sum(q[:3])-number(evidence["nine_month_revenue"])
    return {"difference": str(gap), "within_tolerance": abs(gap) <= tol}
