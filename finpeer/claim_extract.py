"""Candidate retrieval for Chinese annual filings with a selectable text layer."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path
import re

from .claims import PATTERNS, normalize, template_key

LINES = {
    "collections": r"销售商品[、,和]?提供劳务收到的现金",
    "purchases": r"购买商品[、,和]?接受劳务支付的现金",
    "staff": r"支付给职工以及为职工支付的现金",
    "taxes": r"支付的各项税费",
    "refunds": r"收到的税费返还",
    "revenue": r"(其中[:：])?营业收入",
    "receivables": r"应收账款(?!融资)",
    "inventory": r"存货(?!跌价)",
    "operating": r"经营活动产生的现金流量净额",
    "inflow": r"经营活动现金流入小计",
    "outflow": r"经营活动现金流出小计",
}
HEAD = re.compile(r"^(?:\d+、)?(合并|母公司)(资产负债表|利润表|现金流量表)$")
MONEY = re.compile(r"(?<![\d,])[-−]?(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}(?![\d%])")


def read_pdf(path):
    import fitz
    pages = []
    with fitz.open(path) as doc:
        for page in doc:
            fragments = []
            for block in page.get_text("dict", flags=0)["blocks"]:
                for line in block.get("lines", []):
                    x, top, _, bottom = line["bbox"]
                    t = "".join(s["text"] for s in line["spans"]).strip()
                    if t:
                        fragments.append(((top+bottom)/2, x, t))
            rows = []
            for y, x, t in sorted(fragments):
                if not rows or y-rows[-1][0] > 3.8:
                    rows.append((y, []))
                rows[-1][1].append((x, t))
            pages.append([" ".join(t for _, t in sorted(row)) for _, row in rows])
    return pages


def financials(pages):
    """Use consolidated tables only and fail closed on ambiguous numeric columns."""
    found = {}
    table = None
    start = 0
    for page, lines in enumerate(pages, 1):
        for line in lines:
            text = normalize(line)
            header = HEAD.fullmatch(text)
            if header:
                scope, table = header.groups()
                start = page
                if scope != "合并":
                    table = None
                continue
            if not table or page-start > 2:
                continue
            if text.startswith(("单位:万元", "单位:千元", "单位:百万元")):
                table = None
                continue
            for k, pat in LINES.items():
                expected = ("利润表" if k == "revenue" else "资产负债表"
                            if k in ("receivables", "inventory") else "现金流量表")
                if table != expected or not re.match(pat, text):
                    continue
                numbers = MONEY.findall(line)
                if len(numbers) != 2 or re.search(r"[(（]\s*\d[\d,]*\.\d\d\s*[)）]", line):
                    continue
                values = [s.replace(",", "").replace("−", "-") for s in numbers]
                current, prior = values
                found.setdefault(k, []).append(dict(page=page, current=current, prior=prior))
    facts = {k: v[0] for k, v in found.items() if len(v) == 1}
    if all(k in facts for k in ("inflow", "outflow", "operating")):
        if any(Decimal(facts["inflow"][p])-Decimal(facts["outflow"][p]) !=
               Decimal(facts["operating"][p]) for p in ("current", "prior")):
            for k in ("inflow", "outflow", "operating"):
                facts.pop(k)
    return facts


def bridge(facts, target):
    """Signed arithmetic contributions to the change in operating cash flow."""
    if target not in ("collections", "purchases", "staff", "taxes", "refunds"):
        return None
    keys = ("inflow", "outflow", "operating", target)
    if not all(k in facts for k in keys):
        return None
    def delta(key):
        return Decimal(facts[key]["current"]) - Decimal(facts[key]["prior"])
    if delta("operating") != delta("inflow") - delta("outflow"):
        return None
    sign = -1 if target in ("purchases", "staff", "taxes") else 1
    contribution = sign * delta(target)
    return dict(net_change=str(delta("operating")), inflow_effect=str(delta("inflow")),
                outflow_effect=str(-delta("outflow")), item_effect=str(contribution),
                remaining_effect=str(delta("operating") - contribution),
                net_page=facts["operating"]["page"])


def sentences(pages):
    for p, lines in enumerate(pages[:80], 1):
        for j, line in enumerate(lines):
            if not re.search(PATTERNS["operating"], normalize(line)):
                continue
            text = normalize("".join(lines[j:j+4]))
            text = re.split(r"[。；;]|投资活动|筹资活动|[2-9]、", text)[0]
            text = re.sub(r"^[（(0-9）)、.]*", "", text)
            if not 12 <= len(text) <= 200 or not re.search("主要|所致|原因|系因|由于", text):
                continue
            if re.search("净利润|是否|追溯调整|重大差异|立案|处罚|证监|调查|退市", text):
                continue
            if not re.search(PATTERNS["operating"], text):
                continue
            yield p, text


def extract(pages, issuer, year, digest):
    facts = financials(pages)
    candidates = []
    seen = set()
    for page, text in sentences(pages):
        for target, pattern in PATTERNS.items():
            if not re.search(pattern, text):
                continue
            key = template_key(target, text)
            if key in seen:
                continue
            seen.add(key)
            base = dict(issuer=issuer, year=year, source_sha256=digest, target=target)
            ev = None
            if target in facts:
                ev = dict(**base, **facts[target], scope="consolidated", prior_year=year-1, unit="CNY")
            uid = hashlib.sha256((digest+key).encode()).hexdigest()[:20]
            candidates.append(dict(**base, id=uid, text=text, page=page, evidence=ev, bridge=bridge(facts, target)))
    return candidates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--issuer", required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--published", required=True, help="Filing version date, YYYY-MM-DD")
    args = parser.parse_args()
    pages = read_pdf(args.pdf)
    if not any(pages):
        parser.error("No text layer. Verify OCR before using these checks.")
    data = extract(pages, args.issuer, args.year, hashlib.sha256(args.pdf.read_bytes()).hexdigest())
    for r in data:
        r["published"] = args.published
    print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
