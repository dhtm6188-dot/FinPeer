# Connect your own model

FinPeer runs locally. The provider reads short Chinese statements and returns direction codes. FinPeer compares each answer with the consolidated figures and generates a report with page references. There is no hosted FinPeer account, shared API key or bundled credit.

## 1. See both recorded results

Use Python 3.10+ in the repository root. No installation, network or key is needed for these commands.

```bash
python3 -m finpeer.claim_review demo
python3 -m finpeer.claim_review run --sample
```

The first command [compares two recorded API runs](api-demo.md). The second runs the keyword baseline on fictional data. To send that sample to a model, choose one setup below.

## 2. Choose a provider

| CLI model | Secret environment variable | Endpoint |
|---|---|---|
| `gpt-6-luna` | `OPENAI_API_KEY` | Built-in OpenAI preset |
| `deepseek-flash` | `DEEPSEEK_API_KEY` | Built-in DeepSeek preset |
| `custom` | `FINPEER_API_KEY` | Your HTTPS Chat Completions base URL |

Use your own secret manager or shell environment. Never include a key in a command argument, URL, filing, configuration file or Git commit. Use a key issued for the selected service. A custom endpoint only receives the dedicated custom key. Presets ignore the custom URL.

**For a preset**, set its key and skip to step 3.

**For another compatible provider**, copy the [settings template](../examples/provider.env.example) and edit all four values. The example host is a placeholder. Use the input and output prices in CNY per million tokens, including any provider markup. The CLI checks a cost estimate before sending. It cannot enforce a limit at the provider.

```bash
mkdir -p local
cp examples/provider.env.example local/provider.env
# Edit local/provider.env, check the destination and rates, then load it.
. ./local/provider.env
```

Set `FINPEER_API_KEY` separately. FinPeer appends `/chat/completions` to the base URL. For example, `https://gateway.example/v1` becomes `https://gateway.example/v1/chat/completions`. Use a trusted host without credentials, query strings or fragments. Redirects are disabled.

## 3. Run one live example

These commands can incur charges on your account. Run only the one you need. Each requires a new ledger path, explicit cloud consent and an estimated budget of at most CNY 2 per run. The ledger tracks reserved cost and reported token counts. Check [cost assumptions](claim-review.md) before use.

```bash
mkdir -p local
python3 -m finpeer.claim_review run --sample --model gpt-6-luna --allow-cloud --budget-cny 1 --ledger local/luna.jsonl
python3 -m finpeer.claim_review run --sample --model deepseek-flash --allow-cloud --budget-cny 1 --ledger local/flash.jsonl
python3 -m finpeer.claim_review run --sample --model custom --allow-cloud --budget-cny 1 --ledger local/custom.jsonl
```

The sample says operating cash flow increased because payments fell. The table shows both increased. A correct reading should flag the payment explanation and support the cash flow direction. Live responses can vary. Add `--lang zh` for a Chinese report or `--format json` for integration.

## 4. Review your filing

Follow the [PDF extraction instructions](claim-review.md) to create `local/records.json`. Inspect and redact the text before sending anything. Number masking alone cannot remove names or sensitive context. Replace the cutoff date with your own.

```bash
python3 -m finpeer.claim_review run --records local/records.json --as-of 2026-06-30 --model custom --allow-cloud --budget-cny 2 --ledger local/filing.jsonl > local/review.md
```

For audit trails, the separate `prepare`, `predict --model custom` and `review` stages remain available. Keep the plan and predictions local. The PDF, amount fields and reference labels are excluded from API messages.

## Compatibility

Custom endpoints must support Bearer authorization, non-streaming Chat Completions, system and user messages, `temperature=0`, `max_tokens` and JSON object mode. Each batch has up to 12 targets. The response must include the requested model ID (or a hyphenated version), nonnegative integer usage counts and a JSON string in the first message. Here is an illustrative response for two targets.

```json
{
  "model": "your-model-id",
  "usage": {"prompt_tokens": 250, "completion_tokens": 10},
  "choices": [{"message": {"content": "{\"answers\":[\"D\",\"U\"]}"}}]
}
```

The codes are U for increase, D for decrease, F for flat and X for insufficient scope or direction. FinPeer rejects malformed responses and does not retry paid calls. A failed call may still be billed. Services that only implement other protocols need a compatible gateway.
