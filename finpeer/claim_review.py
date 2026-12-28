"""Separate blind direction inference from local comparison of annual filing amounts."""
import argparse
from datetime import date
import json
import os
from pathlib import Path
import random
import re
from decimal import Decimal, InvalidOperation

from .claims import TARGETS, keyword, parse_answers, request_body, verdict
from .experiment import digest
from .claim_provider import (CLOUD, LOCAL, custom_provider, input_bound, output_bound,
                             required, submit)

DIRECTIONS = {"U", "D", "F", "X"}


def mask(text):
    return re.sub(r"\d[\d,.]*", "N", text)


def prepare(records, as_of):
    cutoff = date.fromisoformat(as_of)
    prompts, ids = [], set()
    for r in records:
        if r["id"] in ids or not r["id"] or r["target"] not in TARGETS:
            raise ValueError("Duplicate ID or invalid target.")
        ids.add(r["id"])
        day = date.fromisoformat(r["published"])
        if day > cutoff or r["year"] >= day.year:
            raise ValueError("Check the filing date against the evaluation window.")
        if not r["text"].strip() or len(r["text"]) > 400:
            raise ValueError("Supply short, nonempty statements.")
        # Never send the underlying row, its evidence, labels or identifiers.
        prompts.append({"id": r["id"], "target": r["target"], "text": mask(r["text"])})
    if not ids:
        raise ValueError("No candidate statements.")
    random.Random(707).shuffle(prompts)
    return {"as_of": as_of, "facts_digest": digest(records), "prompts": prompts}


def batches(plan, model, provider=None):
    step = 12 if model in CLOUD or model == "custom" else 1
    for n in range(0, len(plan["prompts"]), step):
        group = plan["prompts"][n:n+step]
        payload = request_body(group, model)
        if model == "custom":
            # Build a generic payload even if a gateway reuses a preset's model ID.
            payload["model"] = provider.model
        if model == LOCAL:
            payload["response_format"]["schema"] = {
                "type": "object", "properties": {"answers": {"type": "array",
                "items": {"type": "string", "enum": ["U", "D", "F", "X"]},
                "minItems": 1, "maxItems": 1}}, "required": ["answers"],
                "additionalProperties": False}
        yield group, payload


def predict(plan, model, *, cloud=False, budget=0, log=None, send=None):
    if len({r["id"] for r in plan["prompts"]}) != len(plan["prompts"]):
        raise ValueError("Duplicate prompt ID.")
    if model not in (*CLOUD, LOCAL, "keyword", "custom"):
        raise ValueError("Unknown inference method.")
    provider = custom_provider() if model == "custom" else CLOUD.get(model)
    jobs = list(batches(plan, model, provider))
    if not jobs:
        raise ValueError("No statements.")
    if provider:
        if not cloud or log is None or not 0 < budget <= 2_000_000:
            raise ValueError("Explicit cloud consent, a fresh ledger and a positive cap up to CNY 2 are required.")
        maximum = sum(provider.reserve(p) for _, p in jobs)
        if maximum > budget:
            raise ValueError("Estimated upper bound exceeds this run's budget. No requests sent.")
        if send is None:
            required(provider.key_env)
        # Reserve the complete batch before the first request. Never retry a failed paid call.
        with Path(log).open("x", encoding="utf-8") as f:
            f.write(json.dumps(dict(model=provider.model, reserved_micro_cny=maximum,
                                    request_count=len(jobs), plan_digest=digest(plan)))+"\n")
            f.flush()
            os.fsync(f.fileno())
    answers = {}
    for group, payload in jobs:
        if model == "keyword":
            out = [keyword(g["text"]) for g in group]
        else:
            response = send(payload) if send is not None else submit(payload, provider)
            if not isinstance(response, dict) or not isinstance(response.get("model", ""), str):
                raise ValueError("Invalid provider response.")
            returned = response.get("model", "")
            if provider and not (returned == provider.model or returned.startswith(provider.model+"-")):
                raise ValueError("Provider returned an unexpected model.")
            if provider:
                usage = response["usage"]
                receipt = {k: usage[k] for k in ("prompt_tokens", "completion_tokens")}
                if any(type(n) is not int or n < 0 for n in receipt.values()):
                    raise ValueError("Invalid usage from provider.")
                with Path(log).open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(model=returned, **receipt))+"\n")
                if (receipt["prompt_tokens"] > input_bound(payload)
                        or receipt["completion_tokens"] > output_bound(payload)):
                    raise ValueError("Provider exceeded a reserved token bound. Stopping.")
            out = parse_answers(response["choices"][0]["message"]["content"], len(group))
        for r, a in zip(group, out, strict=True):
            if r["id"] in answers:
                raise ValueError("Duplicate record.")
            answers[r["id"]] = a
    result = dict(model=provider.model if provider else model, plan_digest=digest(plan), answers=answers)
    return dict(result=result, digest=digest(result))


def join(records, plan, sealed):
    data = sealed["result"]
    if (sealed["digest"] != digest(data) or data["plan_digest"] != digest(plan)
            or plan["facts_digest"] != digest(records)):
        raise ValueError("Inspection inputs or predictions changed.")
    if {r["id"] for r in records} != set(data["answers"]):
        raise ValueError("Missing or extra predictions.")
    return [{**r, "direction": data["answers"][r["id"]],
             "verdict": verdict(r, data["answers"][r["id"]])} for r in records]


def cost(value):
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("Invalid CNY amount.") from None
    if not amount.is_finite() or not Decimal("0.000001") <= amount <= 2:
        raise argparse.ArgumentTypeError("CNY cap must be in (0, 2].")
    return int(amount * 1_000_000)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="stage", required=True)
    sub.add_parser("demo", help="Replay two recorded API results offline.")
    run = sub.add_parser("run", help="Review a sample or extracted filing in one pass.")
    source = run.add_mutually_exclusive_group(required=True)
    source.add_argument("--sample", action="store_true", help="Use a fictional two-target example.")
    source.add_argument("--records", type=Path, help="JSON from finpeer.claim_extract")
    run.add_argument("--as-of", help="Cutoff date for filing records, YYYY-MM-DD")
    prep = sub.add_parser("prepare")
    prep.add_argument("records", type=Path)
    prep.add_argument("--as-of", required=True)
    infer = sub.add_parser("predict")
    infer.add_argument("plan", type=Path)
    for parser in (infer, run):
        parser.add_argument("--model", choices=[*CLOUD, LOCAL, "keyword", "custom"], default="keyword")
        parser.add_argument("--allow-cloud", action="store_true")
        parser.add_argument("--budget-cny", type=cost, default=0)
        parser.add_argument("--ledger", type=Path)
    review = sub.add_parser("review")
    for field in ("records", "plan", "predictions"):
        review.add_argument(field, type=Path)
    review.add_argument("--format", choices=("json", "md"), default="json")
    run.add_argument("--format", choices=("json", "md"), default="md")
    for parser in (review, run):
        parser.add_argument("--lang", choices=("en", "zh"), default="en")
    args = p.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))
    try:
        if args.stage == "demo":
            from .api_demo import replay
            print(replay(), end="")
            return
        if args.stage == "run":
            from .claim_demo import demo
            if args.records and not args.as_of:
                p.error("--records requires --as-of YYYY-MM-DD")
            rows = demo() if args.sample else read(args.records)
            plan = prepare(rows, args.as_of or "2031-03-31")
            sealed = predict(plan, args.model, cloud=args.allow_cloud,
                             budget=args.budget_cny, log=args.ledger)
            payload = join(rows, plan, sealed)
        elif args.stage == "prepare":
            payload = prepare(read(args.records), args.as_of)
        elif args.stage == "predict":
            payload = predict(read(args.plan), args.model, cloud=args.allow_cloud,
                              budget=args.budget_cny, log=args.ledger)
        else:
            payload = join(read(args.records), read(args.plan), read(args.predictions))
        if args.stage in ("run", "review") and args.format == "md":
            from .claim_report import render
            print(render(payload, args.lang), end="")
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
    except (OSError, TypeError, ValueError, KeyError, IndexError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
