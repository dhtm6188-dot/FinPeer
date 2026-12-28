"""Transport and cost estimates for optional Chat Completions providers."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING
import json
import os
import re
from urllib.parse import urlsplit
import urllib.request


@dataclass(frozen=True)
class Provider:
    model: str
    endpoint: str
    key_env: str
    input_rate: Decimal
    output_rate: Decimal

    def reserve(self, payload):
        # CNY per million tokens is also micro-CNY per token.
        amount = (input_bound(payload) * self.input_rate +
                  output_bound(payload) * self.output_rate)
        return int(amount.to_integral_value(rounding=ROUND_CEILING))


CLOUD = {
    "gpt-6-luna": Provider("gpt-6-luna", "https://api.openai.com/v1/chat/completions",
                           "OPENAI_API_KEY", Decimal("2.5"), Decimal("7.5")),
    "deepseek-flash": Provider("deepseek-flash", "https://api.deepseek.com/chat/completions",
                               "DEEPSEEK_API_KEY", Decimal("2"), Decimal("8")),
}
LOCAL = "qwen2.5-1.5b-instruct"


def input_bound(payload):
    return len(json.dumps(payload, ensure_ascii=False).encode()) + 1024


def output_bound(payload):
    return payload.get("max_tokens", payload.get("max_completion_tokens"))


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Set {name} before using this provider.")
    return value


def rate(name):
    try:
        value = Decimal(required(name))
    except InvalidOperation:
        raise ValueError(f"Invalid price in {name}.") from None
    if not value.is_finite() or not 0 < value <= 1_000_000:
        raise ValueError(f"Set a positive CNY price per million tokens in {name}.")
    return value


def custom_provider():
    base = required("FINPEER_BASE_URL").rstrip("/")
    url = urlsplit(base)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.port == 0 or re.search(r"[\\?#\s]", base)
            or url.path.endswith("/chat/completions")):
        raise ValueError("Use an HTTPS base URL without credentials, query, fragment or /chat/completions.")
    model = required("FINPEER_MODEL")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/@-]{0,199}", model):
        raise ValueError("Invalid FINPEER_MODEL.")
    return Provider(model, base + "/chat/completions", "FINPEER_API_KEY",
                    rate("FINPEER_INPUT_CNY_PER_M"), rate("FINPEER_OUTPUT_CNY_PER_M"))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def submit(payload, provider):
    headers = {"Content-Type": "application/json"}
    if provider is not None:
        url = provider.endpoint
        headers["Authorization"] = "Bearer " + required(provider.key_env)
    elif payload["model"] == LOCAL:
        url = "http://127.0.0.1:38471/v1/chat/completions"
    else:
        raise ValueError("Unsupported model.")
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode(),
                                 headers=headers, method="POST")
    with urllib.request.build_opener(NoRedirect).open(req, timeout=100) as response:
        return json.load(response)
