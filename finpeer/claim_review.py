"""Separate blind direction inference from local comparison of annual filing amounts."""
import argparse
from datetime import date
import json
import os
from pathlib import Path
import random
import re
import urllib.request

from .claims import TARGETS, keyword, parse_answers, request_body, verdict
from .experiment import digest, identifier

CLOUD = {
    "gpt-6-luna": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY"),
    "deepseek-flash": ("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY"),
}
LOCAL = "qwen2.5-1.5b-instruct"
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


def batches(plan, model):
    step = 12 if model in CLOUD else 1
    for n in range(0, len(plan["prompts"]), step):
        group = plan["prompts"][n:n+step]
        payload = request_body(group, model)
        if model == LOCAL:
            payload["response_format"]["schema"] = {
                "type": "object", "properties": {"answers": {"type": "array",
                "items": {"type": "string", "enum": ["U", "D", "F", "X"]},
                "minItems": 1, "maxItems": 1}}, "required": ["answers"],
                "additionalProperties": False}
        yield group, payload


def reserve_micro_cny(payload):
    """Conservative estimate using UTF-8 bytes plus overhead and full output allowance."""
    n = len(json.dumps(payload, ensure_ascii=False).encode()) + 1024
    m = payload.get("max_tokens", payload.get("max_completion_tokens"))
    if payload["model"] == "deepseek-flash":
        return 2*n + 8*m
    if payload["model"] == "gpt-6-luna":
        return (5*n + 15*m + 1)//2
    raise ValueError("No cloud price for this model.")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def submit(payload):
    model = payload["model"]
    headers = {"Content-Type": "application/json"}
    if model in CLOUD:
        url, key = CLOUD[model]
        if not os.environ.get(key):
            raise ValueError(f"Missing {key}.")
        headers["Authorization"] = "Bearer " + os.environ[key]
    elif model == LOCAL:
        url = "http://127.0.0.1:38471/v1/chat/completions"
    else:
        raise ValueError("Unsupported model.")
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode(),
                                 headers=headers, method="POST")
    with urllib.request.build_opener(NoRedirect).open(req, timeout=100) as response:
        return json.load(response)


def predict(plan, model, *, cloud=False, budget=0, log=None, send=submit):
    if len({r["id"] for r in plan["prompts"]}) != len(plan["prompts"]):
        raise ValueError("Duplicate prompt ID.")
    if model not in (*CLOUD, LOCAL, "keyword"):
        raise ValueError("Unknown inference method.")
    jobs = list(batches(plan, model))
    if not jobs:
        raise ValueError("No statements.")
    if model in CLOUD:
        if not cloud or log is None or not 0 < budget <= 2_000_000:
            raise ValueError("Explicit cloud consent, a fresh ledger and a positive cap up to CNY 2 are required.")
        maximum = sum(reserve_micro_cny(p) for _, p in jobs)
        if maximum > budget:
            raise ValueError("Estimated upper bound exceeds this run's budget. No requests sent.")
        # Reserve the complete batch before the first request. Never retry a failed paid call.
        with Path(log).open("x", encoding="utf-8") as f:
            f.write(json.dumps(dict(model=model, reserved_micro_cny=maximum,
                                    request_count=len(jobs), plan_digest=digest(plan)))+"\n")
            f.flush()
            os.fsync(f.fileno())
    answers = {}
    for group, payload in jobs:
        if model == "keyword":
            out = [keyword(g["text"]) for g in group]
        else:
            response = send(payload)
            returned = response.get("model", "")
            if model in CLOUD and not (returned == model or returned.startswith(model+"-")):
                raise ValueError("Provider returned an unexpected model.")
            if model in CLOUD:
                usage = response["usage"]
                receipt = {k: int(usage[k]) for k in ("prompt_tokens", "completion_tokens")}
                with Path(log).open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(model=returned, **receipt))+"\n")
                if (receipt["prompt_tokens"] > len(json.dumps(payload, ensure_ascii=False).encode())+1024
                        or receipt["completion_tokens"] > payload.get("max_tokens", payload.get("max_completion_tokens"))):
                    raise ValueError("Provider exceeded a reserved token bound. Stopping.")
            out = parse_answers(response["choices"][0]["message"]["content"], len(group))
        for r, a in zip(group, out, strict=True):
            if r["id"] in answers:
                raise ValueError("Duplicate record.")
            answers[r["id"]] = a
    result = dict(model=model, plan_digest=digest(plan), answers=answers)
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
    from decimal import Decimal
    amount = Decimal(value)
    if not amount.is_finite() or not 0 < amount <= 2:
        raise argparse.ArgumentTypeError("CNY cap must be in (0, 2].")
    return int(amount * 1_000_000)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="stage", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("records", type=Path)
    prep.add_argument("--as-of", required=True)
    infer = sub.add_parser("predict")
    infer.add_argument("plan", type=Path)
    infer.add_argument("--model", choices=[*CLOUD, LOCAL, "keyword"], default="keyword")
    infer.add_argument("--allow-cloud", action="store_true")
    infer.add_argument("--budget-cny", type=cost, default=0)
    infer.add_argument("--ledger", type=Path)
    review = sub.add_parser("review")
    for field in ("records", "plan", "predictions"):
        review.add_argument(field, type=Path)
    review.add_argument("--format", choices=("json", "md"), default="json")
    review.add_argument("--lang", choices=("en", "zh"), default="en")
    args = p.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))
    try:
        if args.stage == "prepare":
            payload = prepare(read(args.records), args.as_of)
        elif args.stage == "predict":
            payload = predict(read(args.plan), args.model, cloud=args.allow_cloud,
                              budget=args.budget_cny, log=args.ledger)
        else:
            payload = join(read(args.records), read(args.plan), read(args.predictions))
        if args.stage == "review" and args.format == "md":
            from .claim_report import render
            print(render(payload, args.lang), end="")
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
    except (OSError, TypeError, ValueError, KeyError, IndexError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
