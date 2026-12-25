# Report options: timeline, readiness file and locale

Three options of `eu-ai-act-classify` for a single profile. None of them changes a classification, and the report without them is the same text as before.

## Obligation timeline

`--timeline` adds a section to the text report that lists the obligations under the date each applies from:

```bash
uv run eu-ai-act-classify examples/credit_scoring_deployer.json --timeline
```

```text
Obligation timeline (obligation graph items by application date):
  Assessment date: not given
  2025-02-02:
    - literacy.deployer.4: Art. 4 AIA (deployer)
  2027-12-02:
    - high-risk.deployer.26: Art. 26 AIA (deployer)
    - high-risk.deployer.27: Art. 27 AIA (deployer)
```

- Every date is the `application_date` the report already carries for that item. The section computes none. The dates and their sources are in the [claim ledger](REGULATORY_CLAIM_LEDGER.md).
- "see the date note" means that the obligation graph has a note on that date, for example on a contested reading or a transitional rule. Read it before relying on the date.
- "Date open" collects the items whose date turns on a fact the profile does not give.
- Whether an item applies is said only for a profile with an `assessment_date`, and it is the engine's own answer. The classifier never reads today's date.

The JSON report has the same data on each `obligation_graph` item, so `--timeline` does not combine with `--json` or `--sources`. The [playground](surfaces.md#browser-playground) shows the same timeline, and `tests/playground/timeline.test.mjs` checks that both place every item alike.

## Readiness file

`--readiness-dir` writes a draft readiness file for a system the engine classifies as high-risk:

```bash
uv run eu-ai-act-classify examples/credit_scoring.json --readiness-dir ./readiness
```

| File | Content |
|---|---|
| `<system>.readiness.md` | The evidence tracker as tables to fill in, the date notes, the obligation timeline, the open questions and the source manifest. |
| `<system>.readiness.json` | The same data, schema `eu-ai-act-classifier.readiness-file.v1`. |
| `<system>.annex-iv-checklist.md` | The existing draft Annex IV checklist, only where the report holds the provider's Art. 11 item. |

The file only collects what the report, the [evidence tracker](adr/0006-evidence-model.md) and the draft artifacts already hold. It adds no requirement and no date. It opens with the draft notice, carries the status `draft_only_human_review_required` and records no evidence: every item starts as `not_started`, without an owner or a reviewed-on date. A complete checklist does not show that the system complies.

For any other risk tier nothing is written; the command says why and keeps its exit code.

## Locale

`--locale` selects the language of the text report's own headings and labels. English (`en`) is the default and the only locale. Any other value ends with exit code 2, so a report never falls back to English unnoticed.

German output needs translations of the legal terminology that a qualified reviewer has checked ([ADR 0002](adr/0002-labels-and-i18n.md)). None is in the repository, and none is machine-translated. To add a locale:

1. Follow ADR 0002: each legal term gets a `PENDING` row in the [claim ledger](REGULATORY_CLAIM_LEDGER.md), and a lawyer confirms it against the German text of the Regulation.
2. Add the confirmed wording as a second table in `src/eu_ai_act_classifier/report_labels.py`. The import fails if a key or a placeholder is missing.
3. Have the catalog texts reviewed as well. Findings, obligations, date notes, open questions and the disclaimer come from the rule catalog and stay in English until then.
