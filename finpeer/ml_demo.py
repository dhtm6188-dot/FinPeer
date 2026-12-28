"""Make an offline, fictional benchmark to exercise the CLI and CI."""
import argparse
import json
import random
from pathlib import Path

from .experiment import digest


def demo():
    rng = random.Random(503)
    plan = {"cutoffs": {"train": "2019-12-31", "calibration": "2021-06-30",
                        "test": "2022-06-30"}}
    outcomes = []
    for phase, year, count in [("train", 2017, 50), ("calibration", 2020, 25), ("test", 2021, 20)]:
        batch = []
        for n in range(count):
            key = f"fictional-{year}-{n}"
            v = dict(assets="10000000", cash=str(rng.randint(5, 40)*100000),
                     debt=str(rng.randint(5, 40)*100000),
                     opening_deposits="1400000", interest_income=str(rng.randint(10000, 70000)),
                     inventory=str(rng.randint(1, 45)*100000),
                     receivables=str(rng.randint(1, 35)*100000),
                     prior_receivables=str(rng.randint(1, 35)*100000),
                     revenue=str(rng.randint(500, 1500)*10000),
                     prior_revenue=str(rng.randint(500, 1500)*10000),
                     net_income=str(rng.randint(10, 100)*10000),
                     operating_flow=str(rng.randint(-20, 130)*10000),
                     prior_net_income="500000", prior_operating_flow=str(rng.randint(-20, 110)*10000))
            v["deposits"] = str(int(v["cash"])*9//10)
            r = dict(issuer=key, group=key, year=year, published=f"{year+1}-04-15",
                     source_sha256=digest(key), inputs=v)
            label = n % 5 == 0
            if phase == "train":
                r.update(positive=label, label_as_of="2019-12-31")
            if phase == "test":
                r["beneish"] = dict(ar=v["receivables"], prior_ar=v["prior_receivables"],
                    prior_assets="9200000", current_assets="5500000", prior_current_assets="5000000",
                    ppe="2400000", prior_ppe="2000000", cost=str(int(v["revenue"])*7//10),
                    prior_cost=str(int(v["prior_revenue"])*6//10), sga="730000", prior_sga="700000",
                    liabilities="4300000", prior_liabilities="4000000", dep="200000", prior_dep="190000")
                outcomes.append(dict(issuer=key, positive=label, label_as_of="2024-12-31"))
            batch.append(r)
        plan[phase] = batch
    return plan, outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for name, data in zip(("plan.json", "labels.json"), demo()):
        with (args.directory / name).open("x", encoding="utf-8") as f:
            json.dump(data, f, indent=2)


if __name__ == "__main__":
    main()
