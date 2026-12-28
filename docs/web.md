# FinPeer in your browser

[Open the review workspace](https://dhtm6188-dot.github.io/FinPeer/) · [Explore the model demo](https://dhtm6188-dot.github.io/FinPeer/#demo)

Use a current browser with JavaScript enabled. You do not need an installation, a terminal or a FinPeer account.

## First review

1. Choose **Try a sample report** for a fictional example, or drop a Chinese annual report onto **Choose PDF**. The file needs selectable text. The limits are 80 MB and 800 pages.
2. Confirm the fiscal year and check how many statements have a matching table line. If automatic detection misses the year, select it manually.
3. Keep **Local keywords** to work without a key. Choose **Run review**. This baseline uses the first direction word and can misread a sentence with two targets. In the sample, it misses the payment discrepancy.
4. Filter the results by **Supported**, **Conflict** or **Insufficient**. Open the page links for your own PDF to inspect the original wording and table. Some PDF viewers open at the first page. Use the printed page link number in that case.
5. Choose **Export JSON** to save the findings locally. The file contains the original excerpts, amounts, file name and page references. It excludes API credentials. **New report** clears the current report.

## Connect a provider

Open **API settings**. Choose GPT-6 Luna, DeepSeek Flash or a custom HTTPS Chat Completions service. For a custom service, enter the base URL without `/chat/completions`, model ID and conservative input and output prices in CNY per million tokens. FinPeer appends the route. The provider must allow requests from your browser origin and support the [response format](providers.md).

Use a restricted, low-limit key for the selected provider. Review the endpoint and per-run estimate. **Use provider** only changes the current tab. **Preview review** shows the proposed destination, system instructions and masked excerpts. Enter a provider key for this run, confirm the destination and choose **Send & review** to make a paid request. Items without matching table evidence skip cloud inference. The key goes directly to the selected service. No FinPeer proxy is involved.

FinPeer clears the key field on submission or cancellation and keeps no reusable key in the app. One run can include multiple requests to the same endpoint. Enter your own key again for the next run. The app does not put keys in URLs, browser storage, reports or exports. **Reset settings** switches back to local review. Use a trusted browser and device. Browser extensions, password managers and other scripts with page access may see credentials. Never enter a shared production secret. For sensitive material, use the local baseline or the [local workflow](claim-review.md).

The estimate uses the byte length of each request plus an input allowance, the full output limit and the selected token rates. The app permits up to CNY 2 estimated per run. Providers control final charges. A new run has its own budget. The web app does not maintain a persistent spending ledger. Stop or failure prevents further batches, and submitted batches may still incur charges. No automatic retries are made.

## What the app checks

The browser reads the PDF locally. It looks for explanations of operating cash flow changes within the first 80 pages and matches up to nine consolidated metrics across the filing. It expects two amounts in yuan, with two decimal places, current year first. Confirm the period, units, scope and column order in the cited pages. Scans, unusual layouts, restatements or split rows can cause omissions or mismatches.

Numeric masking does not remove every identifier or confidential fact in prose. Cancel if the preview contains material you cannot send. A direction match does not establish a cause. A conflict warrants inspection and does not establish misconduct.

## Compare the recorded models

**Model demo** reads 125 recorded comparisons. Search for a metric or filter for disagreements, reference conflicts and false alarms. Both runs used the same masked Chinese inputs. The public English paraphrases were written later. See the [study](v07-study.md) for sample selection and limitations. No API calls are made in the demo.

## Deployment

GitHub Pages serves static assets. The build imports the Python prompt, metric patterns, endpoint presets and public predictions. The browser uses a JavaScript port of the matching logic with integer cents. PDF.js and PyMuPDF can group rows differently. The site includes [PDF.js](https://github.com/mozilla/pdf.js) and its license, character maps and standard font notices. It fetches no third-party scripts at runtime.

For contributors, run `python3 web/build.py _site` and `node web/test.cjs _site`. Serve the resulting directory from a local HTTP server for development. The build verifies the pinned PDF.js archive before copying assets.
