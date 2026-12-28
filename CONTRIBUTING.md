# Contributing to FinPeer

Start with a small, reproducible example. Use fictional data throughout, including in screenshots, document metadata, URLs, and filenames. Keep personal details, original filings, and credentials out of public issues and commits.

## Ways to help

- **Show a false positive.** Include a minimal table, units, the command you ran, and the result you expected.
- **Add a check.** Register a function in `finpeer/core.py`. Explain the formula, units, assumptions, tolerance, and plausible alternative explanations. Test both a match and a discrepancy.
- **Improve extraction.** Add a fixture for the layout and a test for ambiguous rows. If column positions are uncertain, stop with an actionable error.
- **Improve the wording.** Keep English as the default and update the Chinese version when the meaning changes.

## Before opening a pull request

```bash
python3 -m unittest discover -s tests -v
```

If you change the report format, regenerate the sample with `python3 -m finpeer examples/demo.json > examples/report.md`. Review the diff and explain any change in results.
