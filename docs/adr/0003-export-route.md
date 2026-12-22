# 0003 Export route

Status: Accepted. Parts 1 and 3 built on 16 November 2026; part 2 (DOCX) built on 22 December 2026

## Context

The seven draft artifacts and the dossier are Markdown and JSON, each with `DRAFT_NOTICE`. The cockpit's "Word package" lists only JSON, Markdown and draft artifacts. No inspected peer keeps a draft status on exported documents. Running page headers in print CSS (`@page` margin boxes) work only in Chromium.

## Decision

1. PDF through a print stylesheet on the artifact preview, with `DRAFT_NOTICE` as the first block in the page flow and "DRAFT" in the document title. No dependency. (As built, a separate printable section carries the artifact and repeats the notice at the top of every page; see Implementation.)
2. DOCX through `python-docx` (MIT) in an optional `[docx]` extra, never in the core install, with the notice as the first paragraph and in the core properties title.
3. Until DOCX exists, rename the cockpit's "Word package" to "Draft package". (As built, the cockpit keeps "Draft package" after part 2; see Implementation.)

## Implementation

- Part 1: the cockpit's Export Pack has a print button. `web/lib/print.ts` builds what is printed: the dossier's `draft_notice` (or, if it is missing, a copy of `DRAFT_NOTICE` that a test keeps equal to the engine's) and the selected artifact, under a document title that starts with "DRAFT". The title is set on `beforeprint` and restored on `afterprint`, so it also applies when printing starts from the browser menu. `web/components/printable-artifact.tsx` puts the notice in the header group of a layout table, which browsers repeat at the top of every printed page, and the artifact in its body; no `@page` margin boxes are used. The `@media print` rules in `web/app/globals.css` hide the rest of the cockpit only while a printable section exists; nothing is printable while a classification runs, so the previous system's artifact cannot be printed then.
- Part 3: the tile reads "Draft package". The inventory field keeps its name, `wordExportPackage`, because renaming it would change the inventory JSON that integrations read.
- Tests: `web/components/printable-artifact.test.tsx` renders the printable section once per artifact name, with synthetic content, and checks that the notice comes before the artifact and sits in the repeating header; it checks the print rules, and it pins in `cockpit.tsx` that the printable section is a direct child of `.shell` (which the print rules need) and that nothing is printable while a classification runs; `web/lib/print.test.ts` checks the notice value, its fallback and the title; `tests/test_review_dossier.py` checks that every artifact of every bundled example contains `DRAFT_NOTICE`.
- Part 2: `src/eu_ai_act_classifier/docx_export.py` turns the Markdown of each draft artifact and of the dossier into a DOCX file. It covers what those renderers emit: `#` and `##` headings (Heading 1 and 2), plain lines (one paragraph per block, a line break per line), `- ` bullets (List Bullet) and `  - ` nested bullets (List Bullet 2). `DRAFT_NOTICE` is the first paragraph, ahead of the heading, the core properties title is "DRAFT: " plus the heading, and the core properties comment is the notice. `write_artifacts_docx` and `write_review_dossier_docx` mirror the Markdown writers with the same file names ending in `.docx`; the dossier bundle keeps its JSON files, and `dossier.json` lists the `.docx` names. The CLI takes `--format docx` for `--artifacts-dir` and `--dossier-dir` (default `md`, unchanged). python-docx (MIT) comes from the `[docx]` extra, `python-docx>=0.8.11`, the first release that imports on Python 3.13. It is imported only when a document is written. Without the extra, the CLI prints `pip install 'eu-ai-act-classifier[docx]'` and exits 2 before it writes anything.
- Part 2, tests: `tests/test_docx_export.py` renders every artifact and the dossier of every bundled example to DOCX and checks that the notice is the first paragraph, appears once and is the core comment, and that the core title starts with "DRAFT: "; that headings, bullets and nested bullets keep their styles; that `--format docx` writes files python-docx opens and that `dossier.json` names them; that importing the package and the CLI does not import `docx` (in a subprocess); and that a missing extra gives the install hint and exit 2. Removing the notice from `render_docx` fails these tests. CI installs the extra in the test job and tests the floor in the lowest-direct job; the package job still installs only the core wheel.
- The cockpit keeps "Draft package". A DOCX download there would need the `[docx]` extra in the Python bridge, which `web/lib/python.ts` runs with `uv run` and no extras.
- Checked by hand in Chromium only: print media and saved PDFs of all seven real artifacts on A4 (the notice opens every page; the full artifact prints, with its source manifest), a held-back classification (no printable section, print button disabled) and a blank intake (the page prints as it is). Firefox and WebKit, which S8's acceptance names, were not available where this was built and remain to be checked.

## Consequences

- The core stays Pydantic-only. python-docx and lxml arrive only with the `[docx]` extra.
- A browser-side DOCX library (npm `docx`, about 131 KB gzip minified) is not needed.
