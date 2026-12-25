# Inventory mode

`eu-ai-act-classify --inventory` classifies every AI system in an inventory CSV and prints one portfolio report: tier, role, obligations and application dates per system, with the rows that need review marked. Each row runs through the same engine as a single profile and is projected by the same code as the cockpit's inventory, so the batch mode decides nothing of its own.

```bash
uv run eu-ai-act-classify --inventory examples/inventory/systems.csv
uv run eu-ai-act-classify --inventory examples/inventory/systems.csv --json
uv run eu-ai-act-classify --inventory examples/inventory/systems.csv --portfolio-dir ./portfolio --strict
```

The report is a draft for legal review. It is not legal advice, not a conformity assessment and not a filing.

## The CSV

A comma-separated UTF-8 file with a header row and one system per row. A row gives its profile in one of two ways: a path in `profile`, or the profile fields as columns.

```csv
system_id,profile,name,roles,interacts_with_natural_persons
sys-001,../credit_scoring.json,,,
sys-006,,Sample X,provider,true
```

| Column | Meaning |
|---|---|
| `system_id` | Optional. Your label for the system. Without it the id is derived from the system's name, as in the cockpit. |
| `profile` | Path of a `SystemProfile` JSON file. A relative path starts at the CSV's directory. |
| any `SystemProfile` field | The value of that field. `eu-ai-act-classify --schema profile` lists the fields. |

How a cell is read:

- An empty cell leaves the field at its default, as if it were missing from a JSON profile. A default is not a confirmed fact: check that "no" was meant.
- `null` states that a fact is not established, for a boolean, number or enum field that accepts null.
- A list, such as `roles`, takes values separated by `;` or a JSON array.
- An object, such as `derogation`, takes a JSON object.

The whole file is refused, with exit code 2, when it has an unknown or repeated column, no header or no system row. An unknown column is an error because a misspelt field name would otherwise drop out of the classification unnoticed.

## The report

The systems table for the sample inventory, [`examples/inventory/systems.csv`](../examples/inventory/systems.csv):

| CSV line | System | Role | Risk tier | Disposition | Needs review | Obligation graph items | Application dates |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | sys-001 | provider | high_risk | determined | no | 25 (13 review_required) | 2025-02-02, 2026-08-02, 2027-12-02 |
| 3 | sys-002 | deployer | high_risk | determined | no | 3 (1 review_required) | 2025-02-02, 2027-12-02 |
| 4 | sys-003 | provider | limited_risk | determined | no | 2 | 2025-02-02, 2026-08-02 |
| 5 | sys-004 | provider | prohibited | determined | yes: prohibited | 1 (1 review_required) | 2025-02-02 |
| 6 | sys-005 | provider | high_risk | requires_review | yes: requires_review | 25 (13 review_required) | 2025-02-02, 2026-08-02, 2027-12-02 |
| 7 | sys-006 | provider | limited_risk | determined | no | 2 | 2025-02-02, 2026-08-02 |

One section per system follows, with its open facts, its obligations, documentation and transparency duties, and its [obligation timeline](report-options.md#obligation-timeline). `--portfolio-dir` writes three files:

| File | Content |
|---|---|
| `portfolio.md` | The report as printed. |
| `portfolio.json` | The same data, schema `eu-ai-act-classifier.portfolio-report.v1`. `--json` prints it. |
| `portfolio.csv` | One line per obligation graph item, with the system's columns repeated, for a spreadsheet. A system without items, or a row that was not classified, keeps one line. |

The output holds no timestamp and no absolute path and keeps the row order of the CSV, so the same inventory gives the same report with the same version of the classifier.

## Rows that need review

| Reason | When |
|---|---|
| `prohibited` | The system is classified as prohibited. |
| `requires_review` | The classification turns on facts or readings the engine cannot settle. |
| `not_classified` | The profile is missing or invalid, or the row gives both a path and profile columns. The report gives the reason. |
| `duplicate_system_id` | Another row has the same id. |

A row that cannot be classified stays in the report and does not stop the others. With `--strict` the command exits 1 when at least one row needs review, for the reasons a single profile fails `--strict` and for the last two.

"Needs review: no" is not a clearance. Such a system can have obligations open, and single obligations can still be marked `review_required`; the table counts them, as in `25 (13 review_required)`. Every result needs a qualified human before anyone relies on it.

## Limits

- `--inventory` does not combine with the options for one system: `--advisory`, `--sources`, `--timeline`, `--artifact`, `--artifacts-dir`, `--dossier-dir`, `--readiness-dir` and `--format`. Run those per profile.
- The report repeats names and facts from the profiles. Treat it as you treat the inventory itself.

Implementation: `src/eu_ai_act_classifier/inventory_csv.py`, with tests in `tests/test_inventory_csv.py`.
