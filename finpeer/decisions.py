"""Inventory public enforcement records. Discovery flags never become labels automatically."""
import argparse
from collections import Counter
import csv
from datetime import date
import hashlib
import html
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ANNUAL = re.compile(r"年报|年度报告|年度财务报告|年度财务报表|年财务报告|年财务报表")
ACCOUNTING = re.compile(r"虚[增减构]|少[计列]|多[计列]|提前确认|推迟确认|未入账|未计提|"
                        r"虚假.{0,3}(销售|交易|收入|贸易)|财务造假|调节利润|少提|低估|高估")
DECISION = re.compile(r"处罚决定|行政处罚书|行政处罚决字|处罚.*决定")
EXCLUDE = re.compile(r"事先告知|决定书送达公告|征求意见|市场禁入决定|复议决定|送达公告")


def classify(title, body):
    if not DECISION.search(title) or EXCLUDE.search(title):
        return "other_title"
    if len(body) < 600:
        return "short_or_missing"
    if ANNUAL.search(body) and ACCOUNTING.search(body):
        return "review"
    return "other_text"


def build(documents, start, end):
    if start > end:
        raise ValueError("Start year must not exceed end year.")
    index = {}
    hashes = set()
    for d in sorted(documents, key=lambda x: (x["published"], x["url"])):
        pub = date.fromisoformat(d["published"])
        if not start <= pub.year <= end:
            continue
        u = urlsplit(d["url"])
        if u.scheme != "https" or u.hostname != "www.csrc.gov.cn":
            raise ValueError("Expected an official CSRC HTTPS URL.")
        url = u._replace(fragment="", query="").geturl()
        if url in index:
            continue
        body = re.sub(r"\s+", "", html.unescape(re.sub("<[^>]*>", "", d["body"])))
        digest = hashlib.sha256(body.encode()).hexdigest() if body else ""
        status = classify(d["title"], body)
        if digest and len(body) >= 600 and status != "other_title":
            if digest in hashes:
                status = "duplicate_text"
            hashes.add(digest)
        index[url] = dict(published=pub.isoformat(), office=d["office"], url=url,
                          reference=d.get("reference", ""), title=d["title"],
                          source=d.get("extraction", "html"), characters=len(body),
                          text_sha256=digest, status=status)
    return list(index.values())


def summarize(records):
    grouped = {}
    for item in records:
        key = (item["published"][:4], item["office"])
        grouped.setdefault(key, Counter())[item["status"]] += 1
    keys = ["review", "other_text", "duplicate_text", "short_or_missing", "other_title"]
    return [dict(year=y, office=office, links=sum(count.values()),
                 **{k: count[k] for k in keys}) for (y, office), count in sorted(grouped.items())]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="Local JSON array of public notices")
    p.add_argument("output", type=Path, help="New CSV path for counts by year and office")
    p.add_argument("--start", default=2007, type=int)
    p.add_argument("--end", default=2026, type=int)
    args = p.parse_args()
    records = build(json.loads(args.input.read_text(encoding="utf-8")), args.start, args.end)
    rows = summarize(records)
    if not rows:
        p.error("No in-window records.")
    with args.output.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
