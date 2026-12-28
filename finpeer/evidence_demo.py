"""Generate entirely fictional documents and time series for the research CLI."""
import argparse
from datetime import date, timedelta
import json
from pathlib import Path

from .ml_demo import demo
from .experiment import digest


def make():
    plan, labels = demo()
    evidence = {}
    for split in ("train", "calibration", "test"):
        for i, row in enumerate(plan[split]):
            year, key = row["year"], row["issuer"]
            report = "第三节 管理层讨论与分析\n" + ("本期公司按计划交货，并跟进客户的验收进度。" * 20
                      + "公司核查了存货、应收账款和回款进度。" * (2+i%5)
                      + "预计下期收入增长约3%。" * (i%4))
            days = [(date(year, 1, 1) + timedelta(days=j)).isoformat() for j in range(0, 360, 2)]
            item = dict(text=report, source_sha256=row["source_sha256"],
                        market=dict(issuer=key, year=year,
                                    index=[[d, str(1000+j)] for j, d in enumerate(days)],
                                    closes=[[d, str(100+j*(i%7-3)/10)] for j, d in enumerate(days)]))
            if i == 0:
                sales = int(row["inputs"]["revenue"])
                item["q3"] = dict(issuer=key, year=year, published=f"{year}-10-22",
                                  source_sha256=digest(key + "q3"),
                                  quarters=[str(sales//4)] * 4,
                                  nine_month_revenue=str(3*(sales//4)))
            evidence[key] = item
    return plan, labels, evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    folder.mkdir(parents=True, exist_ok=True)
    for fname, data in zip(("plan", "labels", "evidence"), make()):
        with (folder / (fname+".json")).open("x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
