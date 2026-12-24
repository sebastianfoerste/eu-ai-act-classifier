# Contributing

This is a personal, public-safe prototype. Issues and corrections are welcome. Everyone taking part is expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ground rules

1. **Synthetic data only.** Never add real client data, privileged material, negotiation history, or personal data.
2. **Deterministic by default.** Same input, same output. No network or model calls in the core checks/evaluation.
3. **Cited / grounded findings.** Every regulatory finding carries a specific, verifiable citation.
4. **Not legal advice.** Keep the framing as a review / evaluation artifact.

## Working on it

```bash
uv sync --extra dev
uv run ruff check . && uv run ruff format --check .
uv run pytest                                  # must pass before any PR
uv run python scripts/build_playground.py      # after any rule change, then commit the result
uv run python scripts/build_tokens.py          # after editing design/tokens.json, then commit both stylesheets
```

## Reporting an issue

Be specific: the rule or step, what you expected, and — for regulatory checks — the corrected citation. Citation fixes are the most valuable contribution. The [correction form](.github/ISSUE_TEMPLATE/citation_correction.yml) also asks for the observed and the expected tier and disposition. Accepted reports may become examples and tests, so the profile must be synthetic.
