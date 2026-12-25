# Design

## Goal

Turn EU AI Act intake into a deterministic, cited and review-gated function that
can be called from a CLI, MCP tool, local API route or optional web cockpit.

## Data Flow

```text
SystemProfile
  -> scope
  -> prohibited practices
  -> high-risk classification
  -> GPAI
  -> transparency
  -> engine resolution
  -> ClassificationReport
```

`ClassificationReport` is the stable output. It keeps the older lists for
compatibility and adds source manifest, scope assessment, obligation graph,
advisory notes and draft artifact support.

## Module Boundaries

`models.py` defines typed inputs, outputs and enums.

`citations.py` defines the source registry and binding application dates,
including the dates introduced by Regulation (EU) 2026/1744.

`catalog.py` maps legal duties and Annex III references to structured
obligations.

`rules/` contains pure gate modules.

`engine.py` aggregates gates, resolves tier and builds the report.

`obligation_graph.py` writes each legal duty once, as a review workflow item,
and derives the report's obligations list from those items.

`artifacts.py` renders draft work products from the report.

`obligation_timeline.py` arranges the obligation graph items by the application
date each one carries. It computes no date and reads no clock.

`report_labels.py` holds the text report's own wording by locale. English is the
only table.

`inventory_csv.py` is the CLI's batch mode: it classifies the rows of an
inventory CSV and renders the portfolio report from the inventory projection in
`inventory.py`.

`readiness.py` exports the draft readiness file of a high-risk system from the
evidence tracker, the timeline and the Annex IV checklist.

`advisory.py` adds optional nonbinding guidance notes.

`intake.py` defines the guided intake: questions, order, skip conditions and
the handling of "I don't know". The playground interprets the generated
definition and holds no legal logic of its own.

`labels.py` is the one display-label catalog for the playground and cockpit.

`guidance_eval.py` evaluates the Commission-derived guidance corpus and the
synthetic Annex III benchmark.

`local_api.py` is the JSON bridge for the optional web cockpit.

`web/` contains the local Next.js App Router cockpit and route handlers.

## Product Surfaces

The CLI is the fastest deterministic interface and remains the regression
anchor.

The MCP server lets agents call the classifier without changing legal logic.

The local API bridge exposes schema, classify, sources and artifacts commands.

The Next.js cockpit gives reviewers an intake workspace with inventory,
questionnaire, risk map, open questions, notes, provenance, obligation tracker
and export preview.

## Key Decisions

Architecture decisions are recorded in [docs/adr/](adr/README.md).

The Python classifier remains the source of legal truth.

Guidance overlays are advisory only. They remain separate from Level 1 logic.

Amended application dates are tied to Regulation (EU) 2026/1744 and displayed as binding source data.

Draft work products always include a review notice and source manifest.

The web cockpit keeps no state of its own. The collaboration bridge saves the review workspace, with reviewer names, overrides and comments, and the obligation tracker's evidence states, owners and reviewed-on dates, to `runtime-data/collaboration-workspace.json` under the repository root.

Obligation evidence state lives in that workspace, keyed by cockpit system, obligation and actor, never in the report ([ADR 0006](adr/0006-evidence-model.md)). The Python bridge derives the tracker's lanes, digests, retrieval dates and stale reasons; the browser displays and posts them.

## Cockpit Source-of-Truth Boundary

The cockpit is a local review workspace. It may help a reviewer inspect intake
facts, open questions, obligations and draft artifacts, but it does not contain
separate legal logic. The route bridge calls the Python package and renders the
returned `ClassificationReport`.

## Testing

The base eval set has 19 synthetic examples. The guidance corpus adds
Commission-derived examples and stored beta Compliance Checker comparisons as
nonbinding review evidence.

Unit tests cover the scope gate, FRIA edge cases, obligation graph, artifact
generation, advisory overlay, local API bridge, docs integrity and compatibility
with the original examples.
