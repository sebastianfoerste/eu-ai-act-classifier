# Adaptation plan

What this project takes from the [competitive landscape](2026-10-competitive-landscape.md), what it deliberately does differently, and what was built in this change. Patterns are re-implemented for the deterministic Python engine, the static Pyodide playground and the local cockpit; nothing is copied. Research date 2026-10-20, network-limited (see the landscape banner). Not legal advice.

## Baseline

Measured on `main` at `dea9675` before any change, and after the three built items.

| Measure | Before | After |
|---|---|---|
| Python tests (pytest, collected) | 230, all passing | 277, all passing |
| Playground tests (`node --test`) | 9 | 16 |
| Cockpit tests (vitest) | 3 | 6 |
| Cockpit build | passes | passes |
| axe, WCAG 2.2 AA tags, playground (5 states, 1280 and 375 px) | 1 rule each: `label-content-name-mismatch` on the brand link | unchanged; every guided page adds none. Since D1 (16 November 2026): 0 in the light and the dark scheme (4 states, 1280 and 375 px) |
| axe, cockpit `/` | color-contrast (17), label (1), scrollable-region-focusable (6 at 1280, 8 at 375) | unchanged (not in scope). Since D1 (16 November 2026): 0 in both schemes |
| axe, cockpit `/workspace` | 0 (page unstyled) | 0 (styled) |
| axe, cockpit `/self-assessment` | label (4), page unstyled | 0 (styled) |
| Playground time to ready, CDN bytes | not reachable: cdn.jsdelivr.net returned 403 in the capture environment | not reachable |
| Playground same-origin bytes (all files in `docs/playground/`) | 309,538 | 373,644 (+64,106: intake definition 27.5 KB, interpreter and wizard 22 KB, regenerated wheel, styles) |
| Guided intake on the wire | n/a | `intake.json` 4.4 KB gzip; `intake.mjs` 2.6 KB and `wizard.mjs` 3.8 KB gzip |
| README words | 339 | 339 (README untouched) |
| `guidance_eval` agreement | 3 of 3 scored examples; 3 stored checker results echoed | unchanged |
| `--verify-sources` | every URL failed (proxy 403); logged, not updated | unchanged |
| Flaky test seen | `test_collaboration_workspace.py::test_comments_and_overrides_persist_without_changing_deterministic_baseline` failed once in about six full runs while the cockpit dev server was running, then passed; not reproduced | not investigated further |

Captures (git-ignored, not committed) cover the playground empty, example, field guide, invalid JSON and runtime-error states and the three cockpit routes; classified playground states could not be captured because Pyodide did not load. CLI transcripts for `--strict`, `--json`, `--sources`, `--artifact all`, `--dossier-dir` and `guidance_eval` were recorded locally.

## Candidates

Impact 1 to 5 on the counsel, reviewer or legal-engineer job. Fit names the non-negotiable it passes or fails. Effort S/M/L. Evidence is the strongest tag behind the pattern. Differentiation: table stakes (T) or differentiator (D).

| # | Candidate | Inspiration | Impact | Fit | Effort | Evidence | Diff. |
|---|---|---|---|---|---|---|---|
| 1 | Guided one-question intake from one Python definition (H1) | GOV.UK patterns; DanielHuette generated flow; AbdelStark (counter-example) | 5 | pass, rules 2, 5, 10 | M | Observed | D |
| 2 | One label catalog, EN now, DE after review (H2) | EuConform and AbdelStark dictionaries; IATE | 4 | pass, rule 4 (no new citations) | S | Observed | T |
| 3 | Style `/workspace` and `/self-assessment` (H4a) | baseline gap | 3 | pass, rule 9 | S | Observed | T |
| 4 | Obligation evidence state, owner, freshness (H6) | OpenComplAI (pattern), ComplianceLint, Stripe Tax (Claimed) | 4 | pass if state stays outside the binding result, rule 6 | M | Observed | D |
| 5 | Annex III synthetic benchmark scored per source (H8) | DanielHuette 207/217 | 4 | pass, rule 3 | M | Observed | D |
| 6 | Shareable profile in the URL hash (H5) | Svelte native compression; TypeScript playground | 3 | pass, rules 9 and privacy | S | Observed | T |
| 7 | Source text content hash for `--verify-sources` (Q9) | Lexbeam manifest | 3 | pass if hashes are recorded, never auto-updated, rule 8 | M | Observed | D |
| 8 | Print stylesheet PDF, then DOCX (H3) | Attestor, EuConform PDFs; npm `docx`; python-docx | 3 | pass if `DRAFT_NOTICE` in flow and DOCX optional, rules 3 and 7 | M | Observed | T |
| 9 | Dark mode on both surfaces (H4b) | EuConform, DanielHuette | 2 | pass | M | Observed | T |
| 10 | Art. 5(1)(ba)/(bb), 5(1a)/(1b), Art. 4 screens (H7) | Lexbeam, Attestor | 4 | **built in part** (unparked 2026-11-16; Art. 6(1a) to (1c) are facts since 2026-12-23, and the SME and SMC simplifications wording since the same date (owner decision 10); the gaps `docs/omnibus-coverage.md` lists stay open); originally parked: EUR-Lex not reachable, rule 8. Update 2026-10-31: the Art. 5(1)(ba)/(bb) screens (codes `5.1.ba`, `5.1.bb`, with the Art. 5(1a)/(1b) text quoted in the finding) are encoded since PR #30 (merged 22 October 2026), and the Art. 4 AI literacy duty is encoded for every provider and deployer (claim ledger; checked in the Official Journal text on 2026-11-14). Update 2026-11-15: #66 tests points (ba) and (bb) element by element. Update 2026-11-16: unparked; the screens named here are built. The wording was checked in the Official Journal texts pinned in `sources/` (confirmed identical to EUR-Lex on 2026-11-10) instead of on EUR-Lex; #63 asks a generator that declares neither point, and its question now quotes Art. 5(1a) and (1b). Update 2026-12-23: Art. 6(1a), (1b) and (1c) are optional profile facts (`annex_i_component_non_safety_aspects_only`, `annex_i_failure_endangers_health_safety`, `annex_i_assessment_solely_non_health_safety`), read where both Art. 6(1) facts are true; an unknown answer goes to review and keeps the route unless another of these facts, answered, takes the system off it (literal reading, confirm with counsel) | M | Observed | T |
| 11 | GitHub Action and SARIF | Systima, legalithm | 2 | pass; **Action built** ([guide](../github-action.md)), SARIF open | S | Observed | T |
| 12 | Free-text or document intake drafting a profile | Luxgap, legalithm, Lexbeam | 2 | **fail** in the core, rule 3; optional only if a human confirms each field | L | Claimed | n/a |
| 13 | Readiness or compliance score | AbdelStark, EuConform, Aguardic | 1 | **fail**, rules 1 and 5: a score implies compliance | S | Observed | n/a |

## Anti-patterns

Each is something this project does not do. Observed unless tagged.

| Anti-pattern | Example | Rule it breaks |
|---|---|---|
| Unknown defaults to "no" | AbdelStark boolean defaults (`classify.ts`, `ClassifierWizard.tsx`, `@fff58f6`); Attestor optional fields (`model.py`, `@cc70eec`); a NuGet classifier that defaults to Minimal (Claimed, nuget.org) | 5 |
| Unsure lowers the tier | EuConform `risk-classifier.ts` (`@011a5ad`) | 5 |
| Two question trees for one engine | AbdelStark CLI versus web | 10 |
| Pre-amendment Annex III date | AbdelStark, DanielHuette, Systima, ArkForge (code or README); Prefactor, Aguardic pages (Claimed) | 8 |
| LLM in the classification path | Luxgap (Claimed); ComplianceLint judges evidence with an LLM (`evidence.py`, `@a3fec46`) | 3 |
| Hosted keys or sign-up for core checks | legalithm `init` and `check` (Claimed in README); ComplianceLint detection logic (Claimed) | 3 |
| Readiness score implying compliance | AbdelStark `scoring.ts`; EuConform level scores; Aguardic readiness and penalty figure (Claimed) | 1, 5 |
| Uploading system descriptions to a server | Luxgap technical documents (Claimed) | privacy, "nothing you paste leaves the page" |
| Auto-applied Art. 6(3) | not found; IsHighRiskAI asks it as its own stage (Claimed) | 5 |
| Uncited one-word verdicts | not confirmed for any product | 1 |
| Keyword matching for prohibitions | legalithm `risk_map.json`; compliance kit `PROHIBITED_KEYWORDS` | 2 |
| Default-on telemetry in a compliance tool | legalithm `telemetry.ts`; ArkForge `server.py` | privacy |

## Positioning

Hypothesis tested: the only free, offline, deterministic classifier whose citations and dates are ledger-verified against the 27 July 2026 consolidation, which fails closed to lawyer review and runs one engine in browser, CLI, CI and MCP. **Modified.** "Only" cannot be supported: other open-source projects are free, offline and deterministic, and some show the amended dates (Observed). What the research supports is narrower: this project combines a claim ledger with per-claim review status, a fail-closed disposition that never maps unknown to no, never applies Art. 6(3) automatically, and, after this change, a single Python-generated intake that every surface shares and that tests prove cannot drop or reinterpret an answer. Proposed wording for the overview, without comparison: "A free, offline and deterministic first pass. Every citation and date is tracked in a review ledger, unknown facts go to a lawyer rather than to a default, and one engine and one question set run in the browser, the CLI, CI and MCP."

## Hypothesis verdicts

| | Verdict | Evidence |
|---|---|---|
| H1 Guided questionnaire | **Confirmed, built.** Modified: three unknown policies (null routed to review, `III.unsure`, block); `significant_change_after_application_date` is asked only where the engine reads it and records null on "I don't know" (owner decision 1), and `deployer_public_authority` is asked only of a deployer on a high-risk route (item 9; update 2026-11-16: only where it changes the result, and "I don't know" writes null) | GOV.UK (Observed); peers' unknown handling (Observed); checks in `tests/test_intake.py` |
| H2 Label catalog EN/DE | **Confirmed; EN built.** DE parked: German legal terms cannot be checked against the DE Official Journal text from this environment | EuConform, AbdelStark DE terms (Observed); IATE and EUR-Lex not reachable |
| H3 DOCX/PDF export | **Modified; PDF and DOCX built; print checked in Chromium only, Firefox and WebKit open.** Print stylesheet first (no dependency), built; DOCX as an optional Python extra (`[docx]`, `--format docx`), built; the cockpit label stays "Draft package", since a DOCX download there would need the extra in the bridge (the `wordExportPackage` field keeps its name) | No peer keeps draft status (Observed); `@page` margin boxes Chrome only (Observed) |
| H4 Cockpit styling, then dark mode | **Styling confirmed and built** without Tailwind ([ADR 0004](../adr/0004-cockpit-styling-without-tailwind.md)). Dark mode built on both surfaces (D1, #72) | Baseline captures |
| H5 Shareable URL hash | **Confirmed and built** (S6). Native `deflate-raw` plus base64url, written only on "Create share link"; no dependency | Svelte, TypeScript playground (Observed); 163 to 418 characters per example (measured 19 November 2026; 160 to 316 when specified) |
| H6 Evidence tracker | **Confirmed, built** (S4). Minimal state, owner and reviewed-on date on the cockpit side only | OpenComplAI, ComplianceLint (Observed) |
| H7 Legal coverage gaps | **Built in part** (since 16 November 2026). Originally parked: every change needed the EUR-Lex check this run could not make. Update 2026-11-16: unparked and built (Art. 5(1)(ba)/(bb) and (1a)/(1b) by #30, #63 and #66, Art. 4 by #55), checked in the Official Journal texts pinned in `sources/`. Update 2026-12-23: Art. 6(1a) to (1c) are facts the engine reads on the Art. 6(1) route; the gaps `docs/omnibus-coverage.md` lists stay open | Network |
| H8 Annex III synthetic benchmark | **Confirmed, specified.** Report tier and disposition separately per source; never count an unresolved result as agreement | DanielHuette `showcase.py` (Observed) |

## Specs

### S1. Guided intake (built)

- **User story.** As counsel without the schema in my head, I answer one plain question at a time and see every answer, and every value I was not asked about, before I classify.
- **References.** GOV.UK question pages and check answers (`alphagov/govuk-design-system@2508866a`); DanielHuette generated flow and parity script; AbdelStark as the counter-example of drifting trees.
- **Adapted versus different.** One question per page, question as heading, article under it, error summary with focus, check-answers page with Change links. Different: questions, order and skip rules are Python data; the browser only interprets them; "I don't know" never becomes false and can block the run.
- **Acceptance.** All 19 examples round-trip; every fail-closed unknown yields `requires_review`; every answer to each skipped question is tried over two grids of intake-reachable states (1,041 and 4,870 distinct states) without changing the classification report, apart from the engine's own "not used" statements, and, in scope, without changing the advisory notes; the browser interpreter matches Python on the generated fixtures, including padded text and unanswered questions; every question article is a pinpoint the engine already cites; a profile whose values the questions would drop is refused; no new axe violations.
- **Files.** `src/eu_ai_act_classifier/intake.py`, `scripts/build_playground.py`, `docs/playground/{intake.json,intake.mjs,wizard.mjs,app.mjs,index.html,styles.css}`, `tests/test_intake.py`, `tests/playground/{intake.test.mjs,intake-fixtures.json}`.
- **Risk.** Rule 10 (no legal logic outside Python): the conditions are data and their effect is tested in Python. Rule 5: covered by tests. Follow-ups: split the 26-option Annex III page into area then point; map `/self-assessment` and the cockpit toggles onto the same definition; update `document.title` per page.

### S2. Label catalog (built, EN)

- **Story.** As a reviewer I read "Annex III(5)(b): Creditworthiness evaluation and credit scoring of natural persons", not "III 5 B".
- **References.** EuConform and AbdelStark dictionaries (Observed); IATE (not reachable).
- **Adapted.** One generated catalog (`labels.py` to `web/lib/labels.json` and `fields.json`) with titles taken from `catalog.py`. Different: no new citation is introduced by a label.
- **Acceptance.** Every enum value labelled; generated file current; no raw value as a label. DE: add `locale: "de"` entries only after each term has a `PENDING` ledger row and a lawyer confirms it.
- **Files.** `labels.py`, `scripts/build_playground.py`, `web/lib/labels.{ts,json,test.ts}`, `web/components/cockpit.tsx`, `tests/test_labels.py`.

### S3. Cockpit page styling (built)

- **Story.** As a reviewer on the portfolio and self-assessment pages I get the same readable layout as the cockpit home.
- **Acceptance.** No Tailwind class left; axe clean at 1280 and 375 px; no page overflow at 375 px; labelled inputs.
- **Files.** `web/app/globals.css`, `web/app/workspace/page.tsx`, `web/app/self-assessment/*`. See [ADR 0004](../adr/0004-cockpit-styling-without-tailwind.md).

### S4. Obligation evidence state (built)

- **Story.** As a governance lead I mark each obligation graph item with an evidence state, an owner and the date it was last reviewed, grouped in lanes placed against the assessment date.
- **References.** OpenComplAI control states and TTL (pattern only, AGPL); ComplianceLint commit-bound evidence (pattern only, BSL); Stripe Tax status chips (Claimed).
- **Different.** State lives in the cockpit's local workspace, keyed by cockpit system, `obligation_id` and actor; the engine's `ObligationGraphItem` stays unchanged, so the binding result never depends on tracker state (rule 6). States: `not_started`, `in_progress`, `evidence_attached`, `reviewed`, `stale`, derived and never stored, for three reasons: the report changed, the item changed, or the reviewed-on date is before the source's retrieval date ([ADR 0006](../adr/0006-evidence-model.md) D3, D5). No LLM judges evidence.
- **Acceptance.** Lanes derive first from the engine's `applies_on_assessment_date`, then from `application_date` and `application_date_note`, placed against the assessment date (ADR 0006 D6); any change of the report digest marks every saved item of that system that is past `not_started` stale (ADR D5); export carries `DRAFT_NOTICE`.
- **Built.** The cockpit's Obligation Tracker shows one table per lane that can hold an item for the assessment date given, with each item's evidence state, owner and reviewed-on date, saved per row with a revision. The bridge derives the lanes, the report and item digests, the retrieval date and the stale reasons; the browser computes no date. The intake has an assessment-date control; with a date the engine says, where every reading agrees, whether an item applies on it, and an item with a date note or no date stays in Contested or open unless the engine says it applies on that date, which places it under Applies on the assessment date. The tracker downloads as JSON with `draftNotice` first.
- **Files.** `src/eu_ai_act_classifier/evidence_tracker.py`, `src/eu_ai_act_classifier/collaboration_workspace.py` (local persistence), `src/eu_ai_act_classifier/labels.py`, `web/lib/evidence.ts`, `web/components/obligation-tracker.tsx`, `web/components/cockpit.tsx`, `web/app/self-assessment/workspace-client.tsx`; tests in `tests/test_evidence_tracker.py`, `tests/test_collaboration_workspace.py`, `tests/test_local_api.py`, `web/lib/evidence.test.ts`, `web/components/obligation-tracker.test.tsx`. [ADR 0006](../adr/0006-evidence-model.md).

### S5. Annex III synthetic benchmark (built; expectations confirmed by the owner on 25 December 2026)

- **Story.** As a legal engineer I see per-source agreement on synthetic profiles for each of the 21 Annex III rows that have no example today.
- **References.** DanielHuette benchmark, `@88e9710:data/evaluation/*` and `showcase.py` (Observed).
- **Different.** `examples/guidance/annex_iii_synthetic_benchmark.json` with `source_status: "synthetic"`; `expected` written from the legal text, never from the engine, then reviewed (planned by counsel; on 25 December 2026 confirmed and verified by the owner, not by counsel); `guidance_eval.py` reports tier and disposition separately per source; an unresolved result never counts as agreement.
- **Acceptance.** One profile per uncovered Annex III row; each `expected` cites its Annex III point; `guidance_eval` prints agreement per source and per field; `docs/coverage.md` shows the new examples.
- **Files.** `examples/guidance/annex_iii_synthetic_benchmark.json`, `src/eu_ai_act_classifier/guidance_eval.py`, `scripts/build_coverage.py` output, `docs/coverage.md`.
- **Tests.** `tests/test_guidance_eval.py`: the file loads with the file-level `review_status` (`PENDING counsel` until 25 December 2026, then `confirmed by the owner on 25 December 2026`), every row has an `expected` with tier, disposition and Annex III citation, each quote is a whole point of the Official Journal snapshot, scoring separates tier from disposition, and a `requires_review` result never counts as a match for `determined`, for a field or for an entry.
- **Risk.** Rule 8: each expectation rests on the legal text. The expectations were drafted from the pinned Official Journal snapshot, and the file stayed `PENDING counsel` until the owner confirmed and verified it on 25 December 2026; its `review_status` is now `confirmed by the owner on 25 December 2026`. No existing golden, expectation or example outcome changes.
- **Status.** `examples/guidance/annex_iii_synthetic_benchmark.json` holds 20 profiles, not 21. `examples/life_insurer_pricing.json` (added 14 November 2026) now covers point 5(c), so 20 of the 25 points lack a bundled example; the test computes this set from `AnnexIII` and `examples/*.json`. Each entry quotes its area and point from the pinned Official Journal snapshot (`sources/oj/32024R1689.en.xhtml`), and the test finds each quote in the snapshot's text. The expectations were written from that text, not from the classifier, but not by a lawyer; the owner confirmed and verified them on 25 December 2026 (`review_status` `confirmed by the owner on 25 December 2026`). `guidance_eval` scores tier, disposition and the Annex III finding citation separately, per source, and an entry agrees only when every field agrees. The engine agrees with all 20 on every field. This is weak evidence: each profile names its point directly, so the run mainly checks the point-to-citation mapping. `docs/coverage.md` lists the benchmark for the 20 points.

### S6. Share link in the URL hash (built)

- **Story.** As a user I share a synthetic profile with a colleague without a server.
- **References.** Svelte playground native compression; TypeScript playground hash (Observed); Ruff stores shares on a server (Observed), which this project rejects.
- **Different.** Only on "Create share link": compact profile, `deflate-raw` via `CompressionStream`, base64url, prefix `#p1.`; plain base64url fallback (`#j1.`); refuse above 8,000 characters and offer download; validate before loading; never auto-classify; warn that history sync and chat services keep links. No dependency. [ADR 0005](../adr/0005-url-state-encoding.md).
- **Acceptance.** All bundled examples encode below 450 characters (400 until 16 November 2026, when `life_insurer_pricing` went from 393 to 418 by stating `deployer_public_authority`) and decode to the same compact profile; a corrupted or oversized hash shows an error summary and loads nothing; the hash is written only by the button; no network request carries the profile.
- **Files.** `docs/playground/share.mjs` (pure encode and decode), `docs/playground/app.mjs`, `docs/playground/index.html`, `docs/playground/styles.css`.
- **Tests.** `tests/playground/share.test.mjs`: round trip for every example, version prefix, size cap, invalid input. That loading a share link does not classify automatically was checked in the browser when S6 was built; no Playwright test in the repository pins it.
- **Risk.** Privacy: links persist in history and chat logs, so the warning is required and the feature stays opt-in. Rule 9: no server, no build step.

### S7. Source content hash (partly built)

- **Story.** As a legal engineer I can tell whether the consolidated text changed since the ledger was reviewed.
- **References.** Lexbeam `@efcbae2:law/manifest.json` (Observed).
- **Different.** Record sha256 of the retrieved HTML alongside each source in the manifest; `--verify-sources` reports a mismatch as review needed and never updates on its own (rule 8).
- **Acceptance.** Each binding source in `citations.py` carries a recorded hash and retrieval date; a changed page prints "content changed, review required" and exits non-zero under `--strict`; `--update` is never run by CI.
- **Files.** `src/eu_ai_act_classifier/citations.py`, `src/eu_ai_act_classifier/verify_sources.py`, `docs/REGULATORY_CLAIM_LEDGER.md` (a `PENDING` row per recorded hash).
- **Tests.** `tests/test_verify_sources.py` with a stubbed fetch: same content passes, changed content flags review, network failure is reported and does not pass.
- **Risk.** Rule 3: the check stays outside the classification path and is never required for a result. Recording the first hashes needs EUR-Lex access.
- **Status.** `sources/` pins byte-exact Official Journal snapshots with their SHA-256 in `sources/manifest.json`, and `tests/test_sources.py` fails on drift. Each snapshot's text and element structure were confirmed identical to EUR-Lex on 10 November 2026; the manifest records digests of both and of the EUR-Lex response, and `scripts/compare_sources.py` repeats the comparison on request ("text changed, review required", exit 1; a bot challenge, network failure or incomplete answer is unverified, exit 2). Open: the byte digests of the Publications Office responses have not been recomputed against a fresh download, and `--verify-sources` itself still checks only that each URL answers.

### S8. Draft PDF via print stylesheet, then DOCX (PDF and DOCX built; PDF checked in Chromium only, Firefox and WebKit next)

- **Story.** As counsel I send a draft artifact to a colleague as PDF or Word without losing the draft notice.
- **References.** Attestor and EuConform PDFs (Observed); npm `docx` and python-docx licences and sizes (Observed); MDN data on `@page` margin boxes (Observed).
- **Different.** PDF: a print stylesheet on the artifact preview with `DRAFT_NOTICE` as the first block of the page flow (not a running header). DOCX: `python-docx` in an optional `[docx]` extra, outside the core; rename the cockpit's "Word package" to "Draft package" until then. [ADR 0003](../adr/0003-export-route.md).
- **Acceptance.** The printed preview shows `DRAFT_NOTICE` first and "DRAFT" in the title in Chromium, Firefox and WebKit; the DOCX has the notice as its first paragraph and in its core title; the core install stays Pydantic-only.
- **Files.** `web/app/globals.css` (print rules), `web/components/cockpit.tsx`, `src/eu_ai_act_classifier/docx_export.py` (extra only), `pyproject.toml` (`[docx]` extra), an ADR update.
- **Tests.** A test that every artifact rendered for print or DOCX contains `DRAFT_NOTICE`; a test that importing the core package does not import `docx`.
- **Risk.** Rule 7: the notice must survive every format, so the test covers each. Rule 3: the new dependency sits in an extra, with an ADR.
- **Status.** The PDF route and the "Draft package" label are built ([ADR 0003](../adr/0003-export-route.md), Implementation). The notice opens every printed page, as the repeating header of a layout table. `web/components/printable-artifact.test.tsx` renders the printable section once per artifact name (synthetic content) and checks that the notice comes first and sits in the repeating header, and pins the section's place in `cockpit.tsx` and the guard while classifying; `web/lib/print.test.ts` checks the notice value, that it is never empty and equals the engine's `DRAFT_NOTICE`, and that the title starts with "DRAFT"; `tests/test_review_dossier.py` checks that every artifact of every bundled example contains `DRAFT_NOTICE`. The DOCX export is built in the optional `[docx]` extra (ADR 0003, part 2): `--format docx` writes each artifact and the dossier as DOCX with the notice as the first paragraph and "DRAFT: " at the start of the core title. `tests/test_docx_export.py` checks this for every artifact and dossier of every bundled example, and that importing the core package does not import `docx`. The cockpit keeps "Draft package". Print is checked in Chromium only; Firefox and WebKit are open.

## Design upgrades

D1 to D5 are built.

### D1. Dark mode on both surfaces (built)

- **Story.** As a reviewer working at night I read results without glare, with the same tier colours and labels.
- **References.** EuConform `ThemeToggle.tsx`; DanielHuette `prefers-color-scheme` (Observed).
- **Spec.** Replace `color-scheme: light` with token sets under `prefers-color-scheme: dark`, plus a manual override stored per viewer. Text at least 4.5:1, borders and focus rings at least 3:1, tier colours always paired with a text label.
- **Acceptance.** axe clean in both schemes at 1280 and 375 px; contrast checked per token pair.
- **Files.** `docs/playground/styles.css`, `web/app/globals.css`, a small toggle in each header.
- **Risk.** None to the non-negotiables; no web fonts or dependencies.
- **Built.** Every colour in both stylesheets is a token (49 in the playground, 30 in the cockpit) with a light and a dark value; the cockpit's `--print-ink` is black in every set, and both dark sets are for screens only, so print uses the light set. The dark set applies with the system setting, and a Theme button in each header cycles System, Light and Dark; the choice is one word in the browser's local storage, applied before the first paint. With its light tokens the playground sheet resolves to the sheet before, except that eight near-identical surface tints fold into two (seven declarations move by at most 2 of 255 per channel); the cockpit's light values are unchanged apart from muted text on its tinted surface, which now uses `--muted-on-tint`. `tests/playground/theme.test.mjs` and `web/lib/theme.test.ts` check, for each set, that text reaches 4.5:1 on its surface and the focus ring 3:1, and for the dark set that the control-line tokens (`--control-line`, `--input-line`; `--control-border`, `--input-border`) reach 3:1 on their surfaces. "Borders" is read as those control lines: dividers are decorative, and the light control lines stay as they were, below 3:1. Not on a control-line token, in either set: the playground's search field and guided-answer cards, which keep the divider line, and its JSON field, which has no line. axe (WCAG 2.2 AA tags, headless Chromium, 16 November 2026) reports no violation on the playground (empty, classified in both modes, field guide) or on the cockpit's three routes, in either scheme at 1280 and 375 px. For that, the brand link's label, the cockpit's unlabelled review-note field and its scroll regions that a keyboard could not reach were fixed. Update 2026-12-23 (token convergence, owner decision 7): both token sets are generated from `design/tokens.json` by `scripts/build_tokens.py`, and the cockpit now has 33 tokens: `--focus`, `--accent` and `--accent-tint` are new, and the roles it shares with the playground take the playground's values (see Design direction).

### D2. Separate tier and link colours (built)

- **Story.** As a reader I do not mistake a link for a limited-risk badge.
- **Spec.** Split `--blue` (limited tier) from `--accent` (links and primary actions); both were `#2c4f7c`. Built: `--accent` is `#5a3e85` (8.5:1 on white), `--blue` stays `#2c4f7c`, and nonbinding source badges use the grey tone instead of the tier blue.
- **Acceptance.** No element uses the tier token for interaction; badges keep their text labels.
- **Files.** `docs/playground/styles.css`.
- **Risk.** None.

### D3. Application-date timeline (built)

- **Story.** As counsel I see which obligations apply now, which are upcoming and which rest on a contested reading.
- **References.** legalithm `appliesFrom` (Observed); Stripe Tax status chips (Claimed).
- **Spec.** A horizontal timeline from the report's `timeline` and graph dates, with contested readings marked and a text list as the accessible alternative; a vertical list at 375 px.
- **Acceptance.** Every date shown is one the report already carries; the text list states the same content; axe clean.
- **Files.** `docs/playground/app.mjs`, `docs/playground/styles.css`.
- **Risk.** Rule 4 and 8: no date is computed in the browser; the view only displays report data.
- **Status.** Built. `docs/playground/timeline.mjs` arranges the report's own dates and renders the view: one column per date from `timeline` and the graph's `application_date`, in date order (ISO strings sort as text), a "Date open" column for items without a date, a "see the date note" marker where an item carries an `application_date_note`, and the engine's `applies_on_assessment_date` in words. The note can record, for example, a contested Art. 113 reading, an Art. 111 condition, a scope question (Art. 2(2) for a Section B product, Art. 4 for a prohibited system), a missing input the date depends on (a general-purpose AI model's own placing date) or an explanation of the date, so the marker only points to it; the obligation graph section shows the note and the assessment answer for every item, also during a search, which hides the timeline. The view is an ordered list, so a screen reader reads it as text. `tests/playground/timeline.test.mjs` runs the engine on every bundled example and checks the model and the rendered view, column by column (each date with its own milestones and items, their article, actor, marker and answer), a synthetic report with an open date and both assessment answers, and that no playground module other than `intake.mjs` (which validates dates the user types) builds, parses or formats a date. Checked in Chromium with axe at 1280 and 375 px: no violation in the timeline; the page keeps one existing finding, `label-content-name-mismatch` on the header brand link (WCAG 2.1 A tag), which this change does not touch. Update 2026-11-19: the brand link's label was fixed with D1; axe reports no violation on the classified playground in either scheme at 1280 and 375 px.

### D4. Binding result apart from the advisory overlay (built)

- **Story.** As a reviewer I never confuse nonbinding guidance notes with the binding classification.
- **Spec.** Group findings, open questions and obligations under "Binding result"; show advisory notes in a separate, visibly nonbinding box after them.
- **Acceptance.** The advisory box appears only when the toggle is on, carries "Nonbinding" in its heading, and sits after the binding sections in DOM and visual order.
- **Files.** `docs/playground/app.mjs`, `docs/playground/styles.css`.
- **Risk.** Supports rule 6.

### D5. Annex III in two steps (built)

- **Story.** As counsel on a phone I choose the Annex III area first, then the point, instead of scanning 26 options.
- **Spec.** Split the Annex III question into area then point in `intake.py`; "I don't know" on either step writes `III.unsure`.
- **Acceptance.** The skip-rule and round-trip tests still pass; the point page lists only the chosen area's points.
- **Files.** `src/eu_ai_act_classifier/intake.py`, generated `intake.json`, tests.
- **Risk.** Rule 10: the split lives in Python; the area step must not become a profile field of its own.
- **Status.** Built. `intake.py` gives the Annex III question `groups`: the eight areas, headed as in Annex III (a test checks each heading against `sources/oj/32024R1689.en.xhtml`), each with its points. The playground's wizard shows the area page, then a page with that area's points, "None of these" and "I don't know which point"; point 2, the one-point area, gets the second page too, so its safety-component condition is read before it is chosen. "I don't know" on either page writes `III.unsure`. Area radios are page state until Continue; Back from another area's point page restores the saved point, and Back from the next question returns to the point page the answer was given on, after None of these or I don't know which point too. The answer stays the point, so the interpreters, the profile and the parity rules are unchanged, and the area is page state only. `tests/test_intake.py` checks that the groups hold every point once under its own area; `tests/playground/wizard.test.mjs` walks both pages, the one-point area, "I don't know" and "None of these" on the point page, the refusals, Back in both directions (also after None of these and I don't know which point), browsing the radios, peeking at another area's points, reopening a saved or unsettled point, a reload of answers and the progress line. Checked in Chromium at 375 and 1280 px in both themes with axe (no violations).

## Design direction

- **Tokens.** Keep the playground palette and tier colours, always with a text label. `--blue` (limited tier) and `--accent` (links and primary actions) are separate colours since D2. Converged (owner decision 7, resolved by the owner's choice of 22 December 2026): `design/tokens.json` is the one source of the colour roles of both surfaces, with a light and a dark value each, and `scripts/build_tokens.py` writes the token blocks of `docs/playground/styles.css` and `web/app/globals.css` (committed output, no build step). The shared roles take the playground's values; each surface keeps its own variable names through a name map, and the roles only one surface has stay in the JSON as that surface's entries. In the cockpit `--focus` draws the focus ring and `--accent` the primary button and selected states, so `--blue` draws only the limited-risk badge, as D2 did for the playground. `tests/test_tokens.py` checks that both stylesheets are current and that a shared role has one value on both surfaces; both contrast suites keep their thresholds.
- **Type and layout.** Georgia headings with system sans; tabular numerals for counts and dates (already on metric tiles and wizard progress); single-column wizard inside the existing two-panel layout and its 1050/800/520 breakpoints.
- **Dark mode.** Built (D1): tokens redefined under `prefers-color-scheme: dark` and under a stored choice, text at least 4.5:1 and control lines and focus rings at least 3:1, on both surfaces.
- **States.** Empty, loading, runtime error and stale states exist; the guided mode adds blocked ("Counsel must answer before classification") and missing states on the check-answers page.
- **Microcopy.** Plain and hedged; "A cited first pass. A lawyer confirms." stays.
- **Shared design system.** `sebastianfoerste/legal-ai-design-system` was not attached and was not read.

## ADRs

- [0001 Guided intake source of truth](../adr/0001-guided-intake-source-of-truth.md)
- [0002 Labels and i18n](../adr/0002-labels-and-i18n.md)
- [0003 Export route](../adr/0003-export-route.md)
- [0004 Cockpit styling without Tailwind](../adr/0004-cockpit-styling-without-tailwind.md)
- [0005 URL state encoding](../adr/0005-url-state-encoding.md)
- [0006 Evidence model](../adr/0006-evidence-model.md)
- [0007 SystemProfile change proposals](../adr/0007-systemprofile-change-proposals.md)

## Needs owner decision

1. **Unknown on `significant_change_after_application_date`.** Resolved (owner decision, 28 October 2026): the intake asks the question only for a high-risk system with a date before its Chapter III date, where a null value already raises the engine's Art. 111(2) open question, so "I don't know" records null and the run proceeds to review. Elsewhere the engine reports a given answer as not used, and the bundled examples, which give no date, no longer open with the question unanswered.
2. **Nullable screens.** Most screens are non-nullable booleans, so the intake blocks on "I don't know". Making more fields nullable with engine-side review questions would let more runs proceed ([ADR 0007](../adr/0007-systemprofile-change-proposals.md)).
3. **Art. 50(2) grace period.** Resolved (19 November 2026): Art. 111(4) AIA reads "by 2 December 2026" in the Official Journal text pinned in `sources/` and in the pinned consolidated text (`sources/consolidated/02024R1689-20260727.en.xhtml`, marked ▼M1), so 2026-12-02 stands. Originally: secondary sources disagreed (2 December 2026 versus 2 December 2027, both Claimed); the engine and ledger used 2026-12-02 and the owner was asked to re-check against the consolidated text, which the pinned text now answers. Nothing was changed. Update 2026-10-31: checked in the Publications Office snapshot of the OJ text on `feat/source-snapshots`: Art. 111(4) AIA reads "by 2 December 2026" and recital (38) calls it a transitional period of four months. 2026-12-02 stands.
4. **Art. 5(1)(ba)/(bb), Art. 5(1a)/(1b) and Art. 4 screens (H7).** Resolved in part (19 November 2026): the screens are built and checked in the Official Journal texts (see the updates below); the gaps in the coverage map stay open (Art. 6(1a) to (1c) are built since 23 December 2026, see the last update). Originally parked until the wording can be checked on EUR-Lex; each needs a `PENDING` ledger row and a test. Update 2026-10-31: the Art. 5(1)(ba)/(bb) screens are encoded since PR #30 (merged 22 October 2026; codes `5.1.ba` and `5.1.bb`, `CORRECTED` ledger row, `tests/test_prohibited.py`), with Art. 5(1a)/(1b) quoted in the finding; the Art. 4 AI literacy duty is encoded for every provider and deployer, with a ledger row (`VERIFIED` since 2026-11-14) and `tests/test_ai_literacy.py`; the Section B and prohibited readings are `PENDING` rows. Update 2026-11-15: #66 tests points (ba) and (bb) element by element (profile fields `intimate_imagery` and `child_sexual_abuse_material`, decided on the profile's `assessment_date`). See [docs/omnibus-coverage.md](../omnibus-coverage.md) for every amending point. Update 2026-11-16: unparked. The wording was checked in the Official Journal texts pinned in `sources/` (confirmed identical to EUR-Lex on 2026-11-10) instead of on EUR-Lex. #63 asks a generator that declares neither point (`LATER_SCREEN_QUESTION`), and the question now quotes Art. 5(1a) and (1b); the claim ledger's "in part" row records it. Still open: the gaps the coverage map lists are not encoded. Update 2026-12-23: Art. 6(1a), (1b) and (1c) are optional profile facts read where both Art. 6(1) facts are true: Art. 6(1a) with Art. 6(1b) false, or Art. 6(1c), takes the system off the Art. 6(1) route (`HIGHRISK.6.1a`, `HIGHRISK.6.1c`); Art. 6(1b) true keeps it (`HIGHRISK.6.1b`); an unknown answer goes to review and keeps the route unless another of these facts, answered, takes the system off it. The intake asks them after the third-party assessment, with "I don't know" writing null; `ART_6_1A` and `ART_6_1B` are VERIFIED ledger rows read in the pinned Official Journal text. Literal reading of Art. 6(1a)-(1c) AIA; confirm with counsel.
5. **German labels.** Proposed terms (Anbieter, Betreiber, Hochrisiko-KI-System) match what two peers use (Observed) but were not checked against the DE Official Journal text.
6. **Positioning wording** for the overview (see above).
7. **Token convergence** between playground and cockpit. Resolved (owner decision, 22 December 2026: the owner chose token convergence): one source, `design/tokens.json`, generated into both stylesheets by `scripts/build_tokens.py`, with the playground palette for the shared roles and new cockpit `--focus` and `--accent` tokens that split the focus ring and the primary action from the limited-tier `--blue` (see Design direction, Tokens). The cockpit's visible colours change accordingly (CHANGELOG, "Token convergence"); the playground's do not. Recorded on 23 December 2026 from the workflow task that carried the decision; the owner confirmed and verified the detail on 25 December 2026.
8. **Optional natural-language intake.** Rejected for the core; acceptable only as an optional extra that drafts a profile a human confirms field by field.
9. **Art. 49(3) public-authority status (#54).** Resolved (owner decision, 1 November 2026): the intake asks `deployer_public_authority` only of a deployer on a high-risk route, and the engine reads it only for the profile's own deployer role: for a profile without that role the Art. 111(2) public-authority caveat turns on `public_authority_use` alone. So the provider examples no longer open with the question unanswered. "I don't know" still blocks, because a missing status reaches review only in some contexts (some Annex III points, public-authority use or a body governed by public law); `credit_scoring_deployer.json` and `life_insurer_pricing.json` open with it unanswered (item 2). Update 2026-11-16: the intake asks the status only where it changes the result (every Annex III point; on an Annex I route a legacy or undated system without `public_authority_use` that is no Section B product), and there "I don't know" writes null, which raises an open question; the two examples state `false`.
10. **SME and SMC simplifications (H7).** Resolved (owner decision, 22 December 2026: the owner chose "all four" open items, among them these simplifications): the optional profile field `enterprise_size` (`sme`, `smc`, `other`, default null) states the provider's size under Art. 3(14a) and (14b) AIA. With `sme` or `smc` the Art. 11 item and the Annex IV checklist name the simplified technical documentation form (Art. 11(1), second subparagraph) and the Art. 17 item the proportionality for SMEs and SMCs (Art. 17(2)); with `sme` the Art. 17 item also states Art. 63(1) on the condition that the enterprise has no partner or linked enterprises (literal reading, confirm with counsel). Wording only: no tier or disposition changes. The intake asks it of a provider on a high-risk route; "I don't know" writes null and, as the first wording-only question, is not routed to review (`tests/test_intake.py` checks that no answer changes the tier or the disposition). Recorded on 23 December 2026 from the workflow task that carried the decision; the owner confirmed and verified the detail on 25 December 2026. The penalties of Art. 99 (point (38)) stay out of scope.

## Rejected

- Readiness or compliance scores (implies compliance; rules 1 and 5).
- Confidence numbers for a deterministic result.
- LLM or keyword classification in the core path (rule 3).
- Server-side share storage (the playground stays static).
- Hosted keys or sign-up for core checks; telemetry.
- Code reuse from AGPL (OpenComplAI), BSL (ComplianceLint), GPL (CNIL PIA) or EUPL sources; patterns only. No third-party code was reused, so no `THIRD_PARTY_NOTICES.md` is needed.
