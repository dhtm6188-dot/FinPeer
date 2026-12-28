# Check a management explanation

The optional reviewer separates interpretation from calculation. It retrieves Chinese management explanations about operating cash flow, asks a language model to identify a direction for each target, then uses local tables to decide whether that direction agrees with the numbers. No trained model or API key is bundled.

[Compare two recorded API runs](api-demo.md) · [Use your own provider](providers.md)

## Start without a network connection

From the repository root, run the following with Python 3.10+.

```bash
mkdir -p local
python3 -m finpeer.claim_demo > local/records.json
python3 -m finpeer.claim_review prepare local/records.json --as-of 2031-03-31 > local/plan.json
python3 -m finpeer.claim_review predict local/plan.json --model keyword > local/predictions.json
python3 -m finpeer.claim_review review local/records.json local/plan.json local/predictions.json --format md
```

This intentionally weak baseline takes the first direction word. In the demo it misses that the sentence describes two different movements. Use a model below to test the distinction. Markdown defaults to English. Add `--lang zh` for Chinese, or omit `--format md` for JSON.

## Extract from a real filing

Install the optional PDF dependency in an isolated environment, review its license and use a text-based report.

```bash
python3 -m pip install -r requirements-claims.txt
python3 -m finpeer.claim_extract local/annual.pdf --issuer my-id --year 2025 --published 2026-04-28 > local/records.json
python3 -m finpeer.claim_review prepare local/records.json --as-of 2026-06-30 > local/plan.json
```

Replace the example dates, issuer and filename with the actual version information. The extractor scans the first 80 pages for explanations and looks for two-column consolidated financial tables. It expects current-year then prior-year amounts in yuan with two decimals. Check units, column order and pages before relying on results. Scanned pages, split rows, alternative layouts, multi-period restatements and dissimilar scopes require manual review. Only aligned two-year evidence is eligible. A missing or ambiguous line must remain unresolved. The signed cash flow contribution is arithmetic and cannot establish causality.

## Choose an inference provider

Review the plan before any cloud call. The transport sends only the target and a numerically masked short statement. Automatic number masking cannot remove every name or sensitive fact embedded in prose. Redact identifiers in the input text before preparing the plan, or keep the analysis local. Never commit keys, private reports or billing ledgers.

For local inference, serve the [Qwen2.5 1.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) using llama.cpp on loopback.

```bash
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 38471 --alias qwen2.5-1.5b-instruct
python3 -m finpeer.claim_review predict local/plan.json --model qwen2.5-1.5b-instruct > local/qwen.json
```

For paid inference set the corresponding environment variable outside the repository. The CLI uses HTTPS with redirects disabled. Use a distinct new ledger for each run. These are alternative commands.

```bash
# OPENAI_API_KEY
python3 -m finpeer.claim_review predict local/plan.json --model gpt-6-luna --allow-cloud --budget-cny 2 --ledger local/luna.jsonl > local/luna.json
# DEEPSEEK_API_KEY
python3 -m finpeer.claim_review predict local/plan.json --model deepseek-flash --allow-cloud --budget-cny 2 --ledger local/flash.jsonl > local/flash.json
python3 -m finpeer.claim_review review local/records.json local/plan.json local/flash.json --format md --lang zh
```

**Budget behavior.** Each invocation requires explicit opt-in, a new ledger and a cap up to CNY 2. It reserves all batches before calling the provider, does not automatically retry paid requests and stops on malformed output or unexpected usage. It estimates input using serialized UTF-8 bytes plus 1,024 per request and reserves the full output limit. Assumed upper rates per million tokens are CNY 2.5/7.5 for Luna and CNY 2/8 for Flash. Review [OpenAI pricing](https://developers.openai.com/api/docs/models/gpt-6-luna) and [DeepSeek pricing](https://api-docs.deepseek.com/quick_start/pricing/) before use. This is a per-run estimate, not a provider-enforced lifetime cap. A new ledger starts a new reservation.

## Interpret results

- **Supported** means the direction agrees with the chosen line. It does not verify the proposed cause or underlying transaction.
- **Conflict** requests review of the reporting scope, time period, restatements, noncash settlement and possible extraction error.
- **Insufficient** means the record cannot support a like-for-like comparison. A subsidiary, an export segment or collections of old debt may have moved differently from the consolidated total.

Record and plan digests detect accidental changes. They are not third-party timestamps. The extractor does not establish legal or audit findings.
