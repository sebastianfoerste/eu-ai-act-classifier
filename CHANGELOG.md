# Changelog

Notable changes to the classifier. Earlier releases are described in their
pull requests.

## Unreleased

### Inventory mode, obligation timeline and readiness file

#### Added

- `eu-ai-act-classify --inventory systems.csv` classifies an inventory CSV with
  one AI system per row, given as a profile path or as profile columns, and
  prints a portfolio report with tier, role, obligations and application dates
  per system. Rows that are prohibited, require review, cannot be classified or
  repeat an id are marked, and `--strict` exits 1 for them. `--portfolio-dir`
  writes `portfolio.md`, `portfolio.json` and `portfolio.csv`. The output has no
  timestamp. `docs/inventory-mode.md` describes the columns and the limits, and
  `examples/inventory/systems.csv` is a synthetic sample.
- `--timeline` adds the obligation timeline to the text report: each obligation
  graph item under the application date the report already carries for it, and
  the items without one in an open group. No date is new.
- `--readiness-dir` writes a draft readiness file for a high-risk system: the
  evidence tracker with no saved record, the obligation timeline and, for a
  provider with the Art. 11 item, the existing Annex IV checklist. It is
  review-gated, adds no requirement and is not written for another risk tier.
- `--locale` and `report_labels.py`: the text report's own headings and labels
  come from a table per locale. English is the only one, and another value ends
  with exit code 2. German needs reviewed terminology first (ADR 0002).
- `tests/test_surface_parity.py` runs every example, with and without the
  advisory notes, through the CLI, the committed playground wheel, the MCP tools
  and the local API and compares the results, and checks that all of them refuse
  an invalid profile for the same fields. `tests/playground/timeline.test.mjs`
  compares the Python timeline with the playground's.

#### Changed

- The playground wheel is rebuilt with the new modules. Classification rules,
  the JSON report and the default text report do not change.

### Owner confirmation of 25 December 2026

#### Changed

- The owner confirmed and verified the open points of the 0.5.0 work on
  25 December 2026. The claim ledger records it in a note of that date: the
  rows added or changed on 23 December 2026 (Art. 6(1a) to (1c), Arts. 3(14),
  4a(1) with 10, 25(2) and (4), 27(4) and (5), 42(3), 43(3), and the SME and
  SMC rows), including the literal readings they record. Their review notes,
  and owner decisions 7 (token convergence) and 10 (SME and SMC) in
  `docs/research/adaptation-plan.md`, no longer say that the owner has not
  reviewed the detail.
- `examples/guidance/annex_iii_synthetic_benchmark.json`: `review_status` is
  `confirmed by the owner on 25 December 2026` instead of `PENDING counsel`.
  The `guidance_eval` report's `annex_iii_benchmark.review_status` and its
  notice show the new value; nothing else in any output changes. The
  classifier's findings, items and intake hints still say "confirm with
  counsel", because they address every user of the report.

### The MCP tools tell the agent how to fill a profile

#### Changed

- The descriptions of `classify_ai_system` and `classify_ai_system_text`
  carry six rules for the calling agent (`mcp_server.PROFILE_RULES`): use only
  facts the user stated; set `annex_iii_area` to the listed use the system
  itself performs, and to `III.unsure` when the point is unclear; never assert
  `prohibited_practices` or a `derogation` fact on the user's behalf; ask the
  user about each of the twelve booleans that do not allow null, because an
  omitted one is false; pass null for `is_ai_system`, `eu_nexus`,
  `used_for_financial_fraud_detection`,
  `annex_i_component_non_safety_aspects_only` and
  `annex_i_assessment_solely_non_health_safety` when the user does not know;
  and relay every entry of `open_questions`. A profile that holds only a name
  still comes back as minimal risk and `determined`, so the agent has to ask
  first.
  The input schema, the engine and the reports do not change. The wording of
  each question stays in `intake.py` (ADR 0001). The playground wheel is
  rebuilt.
- `docs/mcp-configuration-guide.md` lists the rules and says that nothing
  enforces them.
- `tests/test_mcp_server.py` checks that every field the descriptions name
  exists, that each rule gives its instruction, that the list of booleans is
  complete, and that each value the rules give for "not known" is the one the
  guided intake writes and goes to review.

### GitHub Action for the `--strict` gate

#### Added

- `action.yml`, a composite action that runs the `--strict` gate over one or
  more profiles in a GitHub Actions job. It takes the profile paths and one
  exact package version, which has no default, and runs that release from PyPI
  through uvx. The job summary shows each text report, or the reason why there
  is none, and a job artifact keeps the JSON reports. The step exits 1 when a
  profile is prohibited or requires review, and 2 when a profile, the version
  or the profile list cannot be used, also where uvx or the CLI itself ends
  with 1. The actions it uses are pinned by commit, inputs reach the script
  through environment variables, and the log prints profile text with workflow
  commands stopped. The action reads only the profiles from the checkout and
  ignores a virtual environment or uv configuration there.
- `docs/github-action.md` describes the inputs, the result and what a pass does
  not mean. The README, the docs index, `docs/SETUP.md`, `docs/surfaces.md`,
  `docs/FEATURES.md` and `docs/TESTING.md` point to it, and `PRIVACY.md` says
  who can read the reports.
- `tests/test_github_action.py` runs the gate step's shell line from
  `action.yml` without the network, and `.github/workflows/action-smoke.yml`
  runs the whole action on a hosted runner when a change touches it.

### Tier and disposition in the correction form

#### Added

- The issue form "Citation or classification correction" asks for the observed
  and the expected tier and disposition, with the values the engine returns or
  "Not applicable (the report is about a citation or wording)", and requires
  the reporter to confirm that the profile is synthetic. It says that
  maintainers may turn accepted reports into examples and tests.
  `tests/test_issue_forms.py` keeps the options equal to the `RiskTier` and
  `Disposition` enums.

### Python 3.12 support and a Code of Conduct

#### Added

- The package supports Python 3.12: `requires-python` is `>=3.12` (it was
  `>=3.13`), the classifiers name 3.12 and CI runs the suite on it. The PyPI
  releases up to 0.5.0 still need Python 3.13. No classifier output changes.
- `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), linked from
  `CONTRIBUTING.md` and the docs index.

#### Changed

- The README and `docs/surfaces.md` link `docs/omnibus-coverage.md` where they
  say that Regulation (EU) 2026/1744 is encoded in part.

### Python 3.15

No classifier output changes, and Python 3.12 stays the minimum.

#### Changed

- CI runs the suite on Python 3.15 too, and the package classifiers name it
  (#111). The package and cockpit jobs use 3.15; the lowest-direct job stays
  on 3.13.
- The release workflow builds and smoke-tests the package on Python 3.15.

## 0.5.0 (2026-12-23)

#### Upgrade notes

Every profile that classifies on 0.4.0 keeps its tier and disposition on
0.5.0: the new input fields are optional, and their defaults change neither.
Some requirement and finding texts are longer. What a client can notice, with
the detail in the sections below:

- New optional profile fields: `annex_i_component_non_safety_aspects_only`,
  `annex_i_failure_endangers_health_safety` and
  `annex_i_assessment_solely_non_health_safety` (Art. 6(1a) to (1c)), and
  `enterprise_size` (SME and SMC simplifications). Where both
  `annex_i_safety_component` and `annex_i_third_party_assessment` are true, a
  client that sets `annex_i_component_non_safety_aspects_only` to true must
  also answer `annex_i_failure_endangers_health_safety`, or the report goes
  to review; elsewhere these facts are not read and are reported as not used
  ("Art. 6(1a) to (1c) as facts").
- Changed requirement strings, for clients that match them: the Art. 10, 25,
  27 and 43 graph items and their `report.obligations` entries, the
  `HIGHRISK.6.1` finding detail, the FRIA draft, and, where `enterprise_size`
  is `sme` or `smc`, the Art. 11 and 17 items and obligations and the Annex IV
  checklist ("Remaining Regulation (EU) 2026/1744 coverage gaps").
- Every Chapter III provider graph has one more item,
  `high-risk.provider.42.3` (`review_required`). Obligation counts are
  unchanged; graph item and review counts go up by one.
- Intake clients: a question may carry `"wording_only": true`, whose unknown
  answer is not routed to review.
- New optional extra `[docx]` and `--format docx` for the draft artifacts and
  the review dossier; the core install is unchanged. Artifact file names now
  cut the system name to 80 characters ("DOCX export").
- The cockpit takes the playground's colours, and its focus rings and primary
  actions have their own tokens ("Token convergence").
- `guidance_eval` scores a synthetic Annex III benchmark; its existing results
  are unchanged ("Annex III synthetic benchmark").
- The cockpit in `web/` uses Next.js 16.5.3, which includes the fixes of the
  Next.js security release of 15 December 2026 (#99); the published playground
  contains no Next.js. CI can now
  re-run a failed Pages deploy ("A failed playground deploy can be re-run").

### Token convergence (owner decision 7)

On the owner's choice of 22 December 2026. No classifier output changes; the
playground looks as before, the cockpit takes the playground's colours.

#### Added

- `design/tokens.json`, the one source of the colour roles of both UI
  surfaces, each with a light and a dark value. A role is shared, so both
  surfaces draw it in the same colour, or belongs to one surface
  (`cockpit.`/`playground.` ids). Each surface keeps its CSS variable names
  through a name map, so the existing theme tests read the stylesheets as
  before.
- `scripts/build_tokens.py` (standard library only) writes the three token
  blocks of `docs/playground/styles.css` and `web/app/globals.css` (light,
  dark by system setting, dark by stored choice; both dark blocks still
  screen-only, so print uses the light set) between generated-region
  comments. The output is committed; there is no build step. `--check` exits
  1 when a stylesheet is stale.
- `tests/test_tokens.py`: both generated regions equal what the script
  writes from the JSON, every token in either stylesheet comes from the JSON,
  a shared role has one value on both surfaces in each scheme, and the source
  rejects a role on the wrong surface.
- Cockpit tokens `--focus` (the focus ring), `--accent` (the primary button,
  the selected inventory item, the active tri-state button, checkboxes and
  the page eyebrow) and `--accent-tint` (behind the active tri-state button).
  `web/lib/theme.test.ts` pins every focus ring to `--focus`, the primary
  actions to `--accent` and `--blue` to the limited-risk badge alone, and
  checks the new text pairs (`--accent` on `--background`, `--surface` and
  `--accent-tint`, `--on-primary` on `--accent`) at 4.5:1 and the focus ring
  on its four surfaces at 3:1.

#### Changed

- `--blue` in the cockpit drew the limited tier, the primary button and the
  focus ring; it now draws only the limited-risk badge (and the evidence
  states that share its pill), as D2 did for the playground.
- The cockpit's shared roles take the playground's values, so its colours
  change visibly: warmer grey surfaces and lines, a purple primary button
  instead of a bright blue one, a muted blue focus ring, and the
  playground's tier tones and tints on the status pills. Token by token
  (light; dark):
  `--background` #f6f7f8 to #f4f5f2; #0f1419 to #101b21.
  `--surface` unchanged; #171d24 to #17262e.
  `--surface-muted` #f0f3f5 to #eef2f7; #1f2730 to #1f3039 (the playground's
  `--hover`, whose dark value keeps `--control-border` at 3:1 on it).
  `--border` #d7dde3 to #dce2df; #2e3945 to #2b3d47.
  `--control-border` #d7dde3 to #cfd8d3; #6a7786 to #667b84.
  `--input-border` #7a8794 to #7b8783; #7a8794 to #6b818a.
  `--text` #17202a to #172b35; #e7ecf1 to #e6ecea.
  `--muted` #63707e to #5d6a70; #9aa7b4 to #9fb0b3.
  `--on-primary` unchanged; #0c1730 to #1c1230.
  `--blue` #1f5eff to #2c4f7c; #8fb0ff to #9dbcec.
  `--green` #147a53 to #28634e; #5ecb9c to #7fcaa6.
  `--amber` #9a6400 to #876013; #e3b04b to #e0b354.
  `--red` #b42318 to #a44033; #f59a8e to #f0958a.
  `--success-bg` #e9f7ef to #eaf2e9; #12301f to #17332a.
  `--info-bg` #eaf1ff to #e9eef6; #17274a to #1c2c45.
  `--warning-bg` #fff5db to #faf3e0; #33270c to #35290f.
  `--danger-bg` #fff0ee to #f9eee9; #3a1c18 to #3a1f1c.
  The cockpit-only tokens (`--muted-on-tint`, `--violet`, the pill border
  tones, `--info-bg-soft`, `--info-text`, `--info-muted`, `--code-bg`,
  `--code-text`, `--shadow`, `--print-ink`) keep their values.
- The light control-line ratios pinned in `web/lib/theme.test.ts` move with
  the new values (1.37, 1.23, 1.28, 1.24 to 1.46, 1.30, 1.33, 1.28) and stay
  below 3:1, as the owner decided; no contrast threshold changes.
- The playground's token blocks are generated too; their values are the
  same, with `#fff` written `#ffffff`.
- `docs/playground.png` and `docs/cockpit.png` are recaptured (1440 x 1180
  and 1180 px wide, as before); the cockpit capture shows the new colours and
  the obligation tracker's 26 graph items, and its alt text says 26.
- ADR 0004 records the shared token source; the adaptation plan marks D1's
  token note, the Tokens line of the design direction and owner decision 7
  as resolved. axe-core (WCAG 2.2 AA tags, headless Chromium, 23 December
  2026) reports no violation on the playground (empty, classified, field
  guide, guided) or the cockpit's three routes, light, dark and stored dark,
  at 1280 and 375 px.

### Remaining Regulation (EU) 2026/1744 coverage gaps

Wording only: no tier, disposition or listed obligation changes for any
existing profile, and no golden report changes.

#### Added

- The definition of safety component in Art. 3(14) AIA, as replaced by
  Regulation (EU) 2026/1744, Art. 1, point (4), is stated in the description
  of `annex_i_safety_component`, the hint of its intake question, the
  playground field guide and the `HIGHRISK.6.1` finding on the Annex I route
  (`models.SAFETY_COMPONENT_DEFINITION`). The field stays a fact the profile
  states; the classifier does not apply the definition.
- A review task for the Cyber Resilience Act presumption in Art. 42(3) AIA
  (Art. 1, point (18)): the graph item `high-risk.provider.42.3`, after the
  Art. 42 item in every Chapter III provider graph, `review_required`, dated
  like the other Section 5 items and, like the Arts. 40, 42 and 44 items, not
  listed in `report.obligations` (`GRAPH_ONLY_ITEMS`).
- The FRIA draft (`--artifact fria`) states the Art. 27(4) cross-references
  to a data protection impact assessment and the Art. 27(5) questionnaire
  template.
- Six VERIFIED ledger rows quote the pinned Official Journal text for
  Art. 3(14), Art. 4a(1) with Art. 10(1) and (6), Art. 25(2) and (4),
  Art. 27(4) and (5), Art. 42(3) and Art. 43(3); `tests/test_omnibus_gaps.py`
  checks every quoted fragment against the snapshot, and
  `tests/legal/fixtures/art40_art43_1_harmonised_standards.json` has three new
  Art. 43(3) cases.
- The SME and SMC simplifications (Art. 1, points (4)(b), (10), (11) and
  (26)), on the owner's decision of 22 December 2026: a new optional profile
  field `enterprise_size` (`sme`, `smc` or `other`; default null, so no
  existing profile changes) states the provider's size under Art. 3(14a) and
  (14b) AIA, whose definitions its description quotes. With `sme` or `smc` the
  Art. 11 item and the Annex IV checklist name the simplified technical
  documentation form (Art. 11(1), second subparagraph) and the Art. 17 item
  the proportionality for SMEs, including start-ups, and SMCs (Art. 17(2));
  with `sme` the Art. 17 item also states the Art. 63(1) simplification on the
  condition that the enterprise has no partner or linked enterprises (literal
  reading, confirm with counsel). With null or `other` the wording is
  unchanged. No value changes a tier, a disposition, a finding, an open
  question or a review status. The Art. 99 penalties (point (38)) stay out of
  scope.
- The intake asks `enterprise_size` of a provider on a high-risk route that is
  not a Section B product without an Annex III area, after the value-chain
  question. It is the first wording-only question (`"wording_only": true` in
  `intake.json`): "I don't know" writes null and is not routed to review, the
  check-answers text and the wizard say so, and a profile that leaves the size
  null opens with "I don't know" selected. `tests/test_intake.py` checks on
  its grids that no answer to it changes anything but the requirement texts.
  The cockpit has a select for it; `labels.json` has the `enterprise_size`
  namespace.
- Four VERIFIED ledger rows quote the pinned Official Journal text for
  Art. 3(14a) and (14b), Art. 11(1), second subparagraph, Art. 17(2) and
  Art. 63(1); `tests/test_enterprise_size.py` checks every quoted fragment
  against the snapshot and each item's wording with `sme`, `smc`, `other` and
  null.

#### Changed

- The Art. 10 item states Art. 10(1) and (6) as replaced by Art. 1,
  point (9), and the Art. 4a(1) conditions for special categories of personal
  data in bias detection and correction (Art. 1, point (6)); it does not cite
  the deleted Art. 10(5).
- The Art. 25 item states the initial provider's cooperation duties under
  Art. 25(2) and the written-agreement duty under Art. 25(4), first
  subparagraph, which now also covers a third party supplying an AI model
  (Art. 1, point (12)). The Art. 99(4)(da) fines stay out of scope.
- The Art. 27 item states the Art. 27(4) DPIA cross-references and the
  Art. 27(5) AI Office template (Art. 1, point (13)).
- The Art. 43 item states the Art. 43(3) procedure (Art. 1, point (19)): the
  sectoral procedure with the Section 2 requirements as part of it, the
  Art. 17 quality management system assessment with the Annex VII points, the
  condition on the no-third-party option, and that an Art. 6(1)
  classification does not affect the choice of procedure or by itself
  require a third-party procedure. It is stated without a condition for a
  Section A product on the Art. 6(1) route, and on the condition that the
  legislation is in Section A where none is named or the system is off the
  route, followed by `Literal reading of Art. 43(3) AIA; confirm with
  counsel.`; not for a Section B product on the route or a system Art. 6(1a)
  takes out. Off the route the engine has not classified the system under
  Art. 6(1), so the Art. 6(1) classification sentence is left out there
  (`obligation_graph._ART_43_3_OFF_ROUTE`). For a system on the Art. 6(1)
  route, and under Art. 6(1c), the last-subparagraph logic is unchanged.
- The Art. 43(1) choice for an Annex III, point 1 system is stated on the
  condition that the product is not covered by Annex I, Section A legislation
  wherever the system is covered by Annex I legislation but off the Art. 6(1)
  route, not only under Art. 6(1c): also for want of a third-party conformity
  assessment, where the item used to state only `Complete the applicable
  conformity assessment.` (`transitions.annex_i_section_open_for_art_43`).
  Such a system thus no longer reads as following Section A legislation's
  own procedure under the last subparagraph of Art. 43(3) (literal reading,
  confirm with counsel). The condition now reads
  `(Art. 43(3) AIA; off the Art. 6(1) route the section is not used)`.
- `docs/omnibus-coverage.md` lists points (4) (Art. 3(14a) and (14b)), (6),
  (9), (10), (11), (12), (13), (19) and (26) as encoded and points (4)
  (Art. 3(14)) and (18) as flagged for review; point (12) is stated only in
  the value-chain item, so Art. 25(4) for a high-risk provider without an
  Art. 25(1) trigger, and Art. 25(2) for an initial provider, are recorded as
  a gap. Its "Gaps in one place" keeps that limit and the reach of Art. 6(1a)
  to Annex III, point 2, each with its reason.
- The classification packet, the sample output and dossier, the worked
  examples, `CASE_STUDY.md`, `docs/demo.png`, the schemas, `fields.json`,
  `intake.json` and the playground wheel are regenerated.

#### Upgrade notes

- Changed requirement strings, for clients that match them:
  - Art. 10 (`high-risk.provider.10`): was `Apply data governance to
    training, validation and testing data sets.`; now begins with that
    sentence and continues with Art. 10(1), Art. 10(6) and Art. 4a(1)
    (`catalog.ART_10_REQUIREMENT`).
  - Art. 25 (`high-risk.value-chain.25`): was `Assess whether a name or
    trademark, a substantial modification or a changed intended purpose
    makes the operator a provider (Art. 25(1)).`; now begins with that
    sentence and continues with Art. 25(2) and (4)
    (`obligation_graph._ART_25_REQUIREMENT`).
  - Art. 27 (`high-risk.deployer.27`): was `Perform and maintain a
    fundamental rights impact assessment before first use.`; now followed by
    `catalog.ART_27_DPIA_NOTE` and `catalog.ART_27_TEMPLATE_NOTE`.
  - Art. 43 (`high-risk.provider.43`): `Complete the applicable conformity
    assessment.` is now followed by the Art. 43(3) procedure wherever
    Section A is not ruled out (Annex I profiles only; no bundled example
    changes): `obligation_graph._ART_43_3_SECTION_A` on the Art. 6(1) route,
    `obligation_graph._ART_43_3_OFF_ROUTE` off it, each conditional variant
    followed by `Literal reading of Art. 43(3) AIA; confirm with counsel.`
    For an Annex III, point 1 system off the Art. 6(1) route, the Art. 43(1)
    condition was `(Art. 43(3) AIA; off the Art. 6(1) route under Art. 6(1c)
    the section is not used)` and is now `(Art. 43(3) AIA; off the Art. 6(1)
    route the section is not used)`; without a third-party assessment the
    item now has the Art. 43(1) sentence as well.
  - The `HIGHRISK.6.1` finding detail adds the Art. 3(14) definition after its
    first sentence, and the FRIA draft's DPIA checklist line is followed by
    the Art. 27(4) note and a new line for the Art. 27(5) template.
- Every Chapter III provider graph has one more item,
  `high-risk.provider.42.3`, which is `review_required`; it is not in
  `report.obligations`, so obligation counts are unchanged. Graph item counts
  and review counts go up by one.
- The `annex_i_safety_component` field now has a description in the profile
  schema; its type and default are unchanged.
- New optional input field `enterprise_size` (default null). Profiles without
  it give the same report. Changed requirement strings where it is `sme` or
  `smc`, for clients that match them:
  - Art. 11 (`high-risk.provider.11`), and the Art. 11 obligation:
    `Draw up technical documentation (Annex IV) before placing on the
    market.` is followed by the size sentence
    (`catalog.ENTERPRISE_SIZE_STATED`) and `catalog.ART_11_SIMPLIFIED_NOTE`.
  - Art. 17 (`high-risk.provider.17`), and the Art. 17 obligation: `Put in
    place a quality management system.` is followed by the size sentence and
    `catalog.ART_17_PROPORTIONATE_NOTE`, and for `sme` also by
    `catalog.ART_63_1_CONDITION`.
  - The Annex IV checklist (`--artifact annex-iv-checklist`) has one more
    line, `Record whether the provider opts to provide the Annex IV elements
    in a simplified manner.` followed by the Art. 11 note.
- Intake clients: a question may carry `"wording_only": true`; its unknown
  policy `{"value": null}` writes the model default and is not routed to
  review.

### Art. 6(1a) to (1c) as facts

#### Added

- Three optional profile facts for the paragraphs Regulation (EU) 2026/1744,
  Art. 1, point (8), inserts in Art. 6, read only where
  `annex_i_safety_component` and `annex_i_third_party_assessment` are both
  true: `annex_i_component_non_safety_aspects_only` (Art. 6(1a), default
  false; not for an AI system that is itself the Annex I product),
  `annex_i_failure_endangers_health_safety` (Art. 6(1b), default null, read
  only where the first is true) and `annex_i_assessment_solely_non_health_safety`
  (Art. 6(1c), default false). Literal reading of Art. 6(1a)-(1c) AIA;
  confirm with counsel.
- `transitions.annex_i_route` applies them, so `section_b_product`,
  `annex_i_section_unknown`, the Chapter III date and the Art. 27 route
  question follow. Art. 6(1a) true with Art. 6(1b) false takes the system off
  the Art. 6(1) route (info finding `HIGHRISK.6.1a`); Art. 6(1b) true keeps it
  (`HIGHRISK.6.1b`); Art. 6(1c) true takes it off, and `HIGHRISK.6.1c` then
  says that Art. 6(1)(b) is not met because of Art. 6(1c). Off the route the
  Annex III route and everything else apply as usual.
- An unknown answer (null) to any of the three keeps the route, high tier
  included, unless another of these facts, answered, takes the system off it;
  either way it raises an open question naming the field and the paragraph,
  so the report goes to review. Asserting Art. 6(1a) without answering
  Art. 6(1b) never leaves the route silently.
- A value given where the facts are not read is reported as not used
  (`HIGHRISK.6.1.facts_unused`); `HIGHRISK.6.1.section_unused` names the
  paragraph where Art. 6(1a) or (1c) leaves the route.
- A system that Art. 6(1a) takes out of the safety components is not treated
  as covered by Annex I, Section A legislation for the Art. 43(3) route
  either (`transitions.covered_by_annex_i`). Art. 6(1c) leaves the product
  covered, but off the route the section is not used, so the report fails
  closed: in Annex III points 2 to 8 it keeps the Art. 44 item for review,
  and in point 1 it states the Art. 43(1) choice on the condition that the
  product is not covered by Section A legislation. Literal reading of
  Art. 6(1a)-(1c) and Art. 43(3) AIA; confirm with counsel.
- `ART_6_1A` and `ART_6_1B` in `citations.py`, verified with two new VERIFIED
  ledger rows that quote the Official Journal text pinned in `sources/`. The
  VERIFIED row on Art. 6(1c), the PENDING row on the partial encoding and the
  CORRECTED row on the corrigendum say what the engine now does;
  `docs/omnibus-coverage.md` lists point (8) as encoded.
- The guided intake asks the three facts after the third-party assessment
  (Art. 6(1b) only after a yes to Art. 6(1a)); "I don't know" writes null.
  `ANNEX_I_ROUTE` now excludes the off-route answers, so the Annex I act is
  asked only on the route. The cockpit has a three-way control for each fact.
  `tests/test_intake.py` has a third grid that varies them; the schema,
  `fields.json`, `intake.json`, the intake fixtures and the playground wheel
  are rebuilt; `tests/legal/fixtures/annex_i_sections.json` has seven new
  cases.

#### Upgrade notes

- New optional input fields; existing profiles give the same result. A
  profile that sets none of the three keeps its tier, disposition, findings
  and obligations, and no bundled example or golden changes.
- A client that sets `annex_i_component_non_safety_aspects_only` to true must
  also answer `annex_i_failure_endangers_health_safety`, or the report goes to
  review.

### Annex III synthetic benchmark (S5)

#### Added

- `examples/guidance/annex_iii_synthetic_benchmark.json` has one synthetic
  profile for each of the 20 Annex III points without a bundled example. Each
  entry quotes its point from the pinned Official Journal text and states the
  expected tier, disposition and Annex III citation. The expectations were
  written from the legal text, not from the classifier. Counsel has not
  reviewed them yet (`PENDING counsel`).
- `guidance_eval` scores the benchmark too. Its report has a new
  `annex_iii_benchmark` section and an `agreement` section with counts per
  source and per field. Tier and disposition are scored separately, so a
  `requires_review` result never agrees with an expected `determined`. The
  existing `guidance_results` and `compliance_checker_comparison` are
  unchanged.
- The engine agrees with all 20 entries on every field. This is weak
  evidence: each profile names its point, and the scored result (tier,
  disposition, Annex III citation) depends only on that field and the role;
  the other facts change only finding details and transitional notes. So the
  agreement checks the point-to-citation mapping and not the exceptions or
  prohibition boundaries the notes discuss. The report's
  `annex_iii_benchmark` section states this under `limits`, and its notice
  now covers the benchmark and its review status.
- Regulation (EU) 2026/1744 does not amend the wording of Annex III, but it
  redefines "safety component" (Art. 3(14)) and adds Art. 6(1a) and (1b). The
  benchmark's amendment check records this, and the point 2 entry applies the
  amended wording.
- `docs/coverage.md` lists the benchmark as an example for the 20 points.

### DOCX export (ADR 0003, part 2)

#### Added

- `--format docx` writes the draft artifacts (`--artifact`, `--artifacts-dir`)
  and the review dossier (`--dossier-dir`) as Word files. The default stays
  `md`. File names are the same, ending in `.docx`; the dossier keeps its JSON
  files, and `dossier.json` lists the `.docx` names.
- Each DOCX opens with `DRAFT_NOTICE` as its first paragraph, ahead of the
  heading. The document title starts with "DRAFT: ", and the document comment
  is the notice.
- The writer is `eu_ai_act_classifier.docx_export` (`render_docx`,
  `write_artifacts_docx`, `write_review_dossier_docx`). It needs the new
  optional `[docx]` extra, `python-docx>=0.8.11`:
  `pip install 'eu-ai-act-classifier[docx]'`. The core install stays
  Pydantic-only, and importing the package does not import `docx`.
- Without the extra, `--format docx` prints that install command and exits 2
  before it writes anything.
- CI installs the extra in the test job and tests its floor in the
  lowest-direct job. The package job still installs only the core wheel.
- The coverage floor rises from 96 % to 97 % (`--cov-fail-under=97`), the
  integer part of the measured total, 97.01 % on 22 December 2026.
- The cockpit keeps "Draft package": a DOCX download there would need the
  extra in its Python bridge.

#### Fixed

- A system name longer than about 240 characters made `--artifacts-dir` fail
  with "File name too long", in Markdown as in DOCX, because the file names
  start with the name. The name part of an artifact file name is now cut to
  80 characters.

### A failed playground deploy can be re-run

#### Fixed

- The `deploy` job in `.github/workflows/ci.yml` names its Pages artifact
  after the run attempt. Before, a re-run uploaded a second artifact called
  `github-pages` next to the one of the first attempt, and `deploy-pages`
  stopped because it found two.

## 0.4.0 (2026-11-24)

#### Upgrade notes

Profiles, reports and CI jobs that pass on 0.3.0 can fail or change on 0.4.0.
The sections below give the detail. 0.3.0 was not published to PyPI and will
not be: 0.4.0 is the first PyPI release since 0.2.2, so an upgrade from PyPI
also brings the 0.3.0 changes. Read the 0.3.0 upgrade notes below as well.
Pinning `eu-ai-act-classifier==0.2.2` keeps the 0.2.2 behaviour while you
update.

- A breaking input change: `roles` must hold at least one role. A profile,
  playground draft, share link, MCP call or inventory file with
  `"roles": []` is rejected; the CLI exits 2 ("Operator roles reach the
  review gate").
- `--strict` exits 1 for more profiles, because each now has an open
  question and the disposition is `requires_review`:
  - a high-risk tier with no operator role for the system, `is_gpai_model`
    without the `gpai_provider` role, or `gpai_provider` without
    `is_gpai_model` ("Operator roles reach the review gate");
  - an Annex I, Section B product that also falls in an Annex III area,
    where the result is high-risk ("Section B flags reach the review
    gate");
  - a deployer whose `deployer_public_authority` is not given where it
    changes the result: every Annex III point, and an Annex I route for a
    legacy or undated system as the section on the deployer status
    describes. State the status to keep such a profile `determined`.

  The two new Art. 27 questions change no disposition.
- Every report carries `classifier_version`, and the report schema requires
  it, so a report written before 0.4.0 no longer validates against
  `schemas/classification-report.v1.schema.json` ("Version stamp").
- `report.obligations` changes shape: an Annex III provider report has 22
  entries instead of 15, entries for up to 12 articles are new and the
  requirement strings of 12 existing kinds of entry change. The obligation
  graph gains the Arts. 9 to 15 items and three GPAI items, and the
  requirement text of nine existing graph items (Arts. 16, 17, 18, 24, 25,
  26, 41, 53(1)(a) and 53(1)(c)) follows the Official Journal wording. Code
  that counts entries, matches their text or keys on the set of articles
  must be updated ("One source for the obligations list and the obligation
  graph").
- A deployer of a system that is high-risk only through Annex I no longer
  gets the Art. 27 FRIA item ("The FRIA follows Art. 27(1)").
- The example inventory run outside a clone's root reports
  `review_required` with a warning instead of an empty `determined`
  inventory ("Inventory outside a clone").
- The example inventory changes in 0.4.0, so the first collaboration action
  that saves or takes a snapshot (not the cockpit's read-only evidence view)
  sets a workspace saved by an earlier release aside as
  `collaboration-workspace.stale-<UTC time>.json` and starts a new one. Its
  review cells, overrides and comments do not carry over, and an import
  rejects the file as stale, so copy what you need from it by hand. An
  earlier release rejects a workspace saved by 0.4.0 as stale on every
  action: move `runtime-data/collaboration-workspace.json` aside before going
  back ("Collaboration store and bridge errors", "Obligation evidence tracker
  (S4)"). `local_api` prints a short error summary instead of pydantic's
  message and a traceback.
- The cockpit listens on `127.0.0.1` only (`npm run dev` and `npm run
  start`). Its POST routes answer 415 to a body that is not
  `application/json`, and every API route but `/api/health` answers 403 to a
  `Host` or `Origin` other than `localhost` or `127.0.0.1` at the server's
  port, so reach it from the same machine and send JSON. `/api/health`
  reports `persistence: "local_file"` ("Cockpit API
  routes reject cross-site requests", "Docs and the cockpit health route say
  what the code does").

### A prohibited Section B report keeps no Annex III duties

#### Fixed

- A report for an Annex I, Section B product that also falls in an Annex III
  area said in its Art. 6(1) finding, and in the open question
  "Art. 2(2) AIA and Art. 6(2) AIA" that "Section B flags reach the review
  gate" introduces, that the report keeps the Annex III duties as the
  conservative reading. Where a prohibited practice made the result
  prohibited, the report listed no Annex III duties, so both statements
  were untrue. `engine.classify` now drops that question and that clause
  where the final tier is prohibited. Where the result is high-risk,
  both stay, also when a point (ba) or (bb) is declared before it applies
  on 2 December 2026. The Art. 5 Section B question still sends a prohibited
  report to review, so no disposition changes. `catalog.py` holds the
  question's prefix and the clause as `SECTION_B_ANNEX_III_QUESTION` and
  `SECTION_B_ANNEX_III_KEPT`, and `rules/high_risk.py` writes the question
  with the constant. The playground wheel is rebuilt.
  `tests/test_obligations_and_artifacts.py` covers the prohibited result
  with and without an asserted Art. 6(3) derogation, the same facts without
  the practice, and point (ba) declared before 2 December 2026, which stays
  high-risk and keeps the question and the clause.
- `docs/methodology.md` ("High-Risk Logic"), `docs/reviewer-notes.md` and
  the PENDING claim-ledger row on Art. 2(2) and the Annex III duties say
  that the Annex III duties, the Art. 6(2) question and the kept clause hold
  where the result is high-risk, and add that a prohibited report goes to
  review through the Art. 5 question. `docs/FEATURES.md` says that the
  Annex III duties are kept where the result is high-risk and that a
  prohibited report lists none. The ledger's note of
  23 November 2026 records that the row's classifier statements were
  updated against the changed code and that the provision was not re-read.

#### Upgrade notes

- A report for an Annex I, Section B product in an Annex III area whose
  result is prohibited: its Art. 6(1) finding (`HIGHRISK.6.1`) no longer
  ends with the clause that the report keeps the Annex III duties, which
  0.2.2 and 0.3.0 wrote there. As in 0.3.0, such a report has no open
  question "Art. 2(2) AIA and Art. 6(2) AIA", and its disposition stays
  `requires_review`. Code that matches the finding detail must be updated.

### Not-yet-applicable Art. 5(1)(ba) and (bb) points

#### Changed

- Whether a system is prohibited is now the Art. 5 gate's vote
  (`transitions.prohibition_applies`), not the list of declared practices,
  wherever the engine decides whether the Art. 111(2) change answer and the
  deployer's public-authority status are used (`transitions.change_used`,
  `transitions.public_authority_status_used`) and whether the Art. 111(2)
  and Art. 111(3) checks run. A declared Art. 5(1)(ba) or (bb) point leaves
  the system at its other tier, high-risk on a high-risk route, where it
  does not yet apply on the assessment date (before 2 December 2026) or
  where the profile holds it in no provider, importer or deployer role.
  Earlier in this release ("Deployer status: 'I don't know' goes to
  review") the engine already read both answers there, except the status
  of a deployer of an undated system on an Annex I route without an
  Annex III area, and already asked for an unset change answer and, on an
  Annex III point, for an unset status. The report now runs the
  Art. 111(2) and Art. 111(3) checks there and no longer says that the
  answers are not used. The one open question this change adds is the
  status question for a deployer on an Annex I route without an Annex III
  area (the Art. 111(2) 2030 date). Against 0.3.0, see the upgrade notes
  below.
- Where the element facts in `intimate_imagery` or
  `child_sexual_abuse_material` establish point (ba) or (bb) without a
  declared practice for a provider, importer or deployer role, and the
  assessment date is on or after 2 December 2026 or not given, the result
  is prohibited, and the status and change
  answers are now not used: the reports for a status of true, false and
  unset are equal apart from the "not used" sentence, and neither the
  Art. 111(2) comparison nor the Art. 111(3) check runs.
- The two "not used" sentences of the Art. 111(2) check say "a high-risk
  system that is not prohibited" instead of "with no prohibited practice
  screened".
- The guided intake follows the engine. It asks the change answer and the
  status exactly where the engine reads them, for a declared point (ba) or
  (bb) too (`intake.HIGH_RISK_ROUTE` now reads the assessment date and the
  roles). The high-risk questions asked before the assessment date (the two
  Art. 27 status questions, establishment outside the EU, the authorised
  representative and the value chain) use a condition without the date
  (`intake.HIGH_RISK_ROUTE_EARLY`): they are asked for every declared point
  (ba) or (bb) without a point (a) to (h).
- `docs/methodology.md`, `docs/reviewer-notes.md` and the Art. 111(2) row
  of `docs/REGULATORY_CLAIM_LEDGER.md` (reworded against the code on
  23 November 2026; the provision was not re-read) say what the engine
  does now.
- `tests/test_intake.py` adds the declared points (ba), (bb), both, and (ba)
  with (c), assessed on 2026-12-01, on 2026-12-02 and undated, and a
  distributor role to both grids, so the skip check, the fail-closed check
  and the checks of the "not used" sentences cover them; the first grid
  grows from 1,041 to 3,237 states and the second from 4,870 to 9,478, and
  the file runs about two and a half times as long.
  `tests/test_deployer_status.py` covers a declared point that does not yet
  apply and a point the element facts establish on or after
  2 December 2026. `tests/test_intake.py` also checks every point (a) to
  (h) against both route conditions. The browser fixtures add
  five declared-point profiles.

#### Upgrade notes

- A deployer profile with a declared `5.1.ba` or `5.1.bb` and no point (a)
  to (h), assessed before 2026-12-02, that leaves `deployer_public_authority`
  unset now has the status open question that the section on the deployer
  status describes: on an Annex III point, and on an Annex I route without
  an Annex III area for a system placed on the market or put into service
  before its Chapter III date, or undated, that is no Section B product and
  has no `public_authority_use`. 0.3.0 had no such question. These profiles
  already ended `requires_review` in 0.3.0 on the point's own open question,
  so the disposition does not change; a reviewer who settles the point must
  now answer the status question as well to reach a determined result.
- A profile with a declared `5.1.ba` or `5.1.bb` and no point (a) to (h),
  assessed before 2026-12-02 or holding the point in none of the provider,
  importer and deployer roles, now gets the Art. 111(2) comparison where it
  is on a high-risk route and gives a placing-on-market or
  putting-into-service date, `public_authority_use` or a
  `deployer_public_authority` of true that the engine uses. It now gets the
  Art. 111(3) check where it is a general-purpose AI model, on a high-risk
  route or not. Where such a profile gave a date or `public_authority_use`,
  0.3.0 said that the Art. 111(2) check was not applied; it also said that
  a given change answer or deployer status was not used, and it gave no
  Art. 111(3) check. 0.2.2 said that the check was not applied where a date
  was given, and it gave no Art. 111(3) check.
- In the guided intake the same profiles now get the Art. 27 status, the
  establishment, authorised representative and value-chain questions, the
  change question and the status question where they apply. A profile with a
  declared point (ba) or (bb) and no point (a) to (h), held in a provider,
  importer or deployer role and assessed on or after 2026-12-02, or undated,
  is prohibited and also gets the questions asked before the assessment
  date, although its result does not change with them. 0.3.0 asked none of
  these questions where a practice was declared. 0.2.2 asked only the
  change question there, because it asked that question of every profile.
- The 0.3.0 upgrade notes below say that a declared `5.1.ba` or `5.1.bb`
  without `assessment_date` keeps the tier `prohibited`. That holds where
  the profile holds the point in a provider, importer or deployer role.
  With none of these roles, 0.3.0 and 0.4.0 report the tier of the
  profile's other facts and go to review, where 0.2.2 reported
  `prohibited`.
- A JSON profile whose element facts in `intimate_imagery` or
  `child_sexual_abuse_material` establish point (ba) or (bb) for a provider,
  importer or deployer role, assessed on or after 2026-12-02 or undated, is
  prohibited as in 0.3.0, but no longer gets the Art. 111(2) comparison or
  the Art. 111(3) check. Where it gives `deployer_public_authority` or a
  dated legacy system's `significant_change_after_application_date`, the
  report says that the answer is not used. The tier and the disposition do
  not change.

### Records say what the code does

#### Fixed

- The VERIFIED claim-ledger row "For a Section B product the report keeps
  Art. 5 and Art. 50" said that the report raises an open question for each.
  It raises the Art. 5 question where a prohibition applies or a point (ba)
  or (bb) is met, also before 2 December 2026, and the Art. 50 question
  wherever an Art. 50 duty is triggered. The row, the C6 interpretation in
  `tests/legal/fixtures/annex_i_sections.json`, the C6 item in
  `docs/methodology.md` and the row (2) quote in `docs/omnibus-coverage.md`
  now say so. A dated note in the ledger records that the provision was not
  re-read, so the row's access date and the Stand date stay.
- `docs/methodology.md` said that the transitional status names the date to
  compare with whenever the profile gives `public_authority_use` or
  `deployer_public_authority`. It names the date where `public_authority_use`
  is true, or where a deployer's `deployer_public_authority` is true and the
  engine uses it, for a high-risk system that is not prohibited and is not
  a Section B product without an Annex III area.
- `PRIVACY.md` names the empty lock file
  `runtime-data/collaboration-workspace.json.lock`, which the bridge keeps
  from the first time the workspace is opened, and says that comments,
  cell locks and the activity entries for locks, comments, reviews and
  evidence changes carry a name and a time stamp, and that the entry for a
  recovered file carries only the time.
- `docs/adr/0004-cockpit-styling-without-tailwind.md` and
  `docs/research/design-teardown.md` gave the old cockpit `--muted` on
  `--surface-muted` as 4.47:1. The measured ratio is 4.48:1. Both now also
  record the new value ("Cockpit: muted text and new guards").
- `tests/test_deployer_status.py` pins the article label of the intake's
  deployer status question, "Art. 49(3), Art. 49(5) and Art. 111(2) AIA".

### Playground: focus rings and theme tests

#### Fixed

- The mode switch (Guided questions, JSON editor) and the result's finding
  summaries clip their content, so the focus ring, drawn 3px outside a
  control, was cut off there. The ring is now drawn 3px inside a mode button
  and a finding summary, as it already was in the JSON field. On the pressed
  mode button it takes `--on-ink` and sits 6px inside, so the `--ink` fill
  shows on both sides of it.

#### Changed

- A select, the search field and a guided text field now draw their line
  with `--input-line`, and its light value changes from `#b9c6c0` to
  `#7b8783`: 3.73:1 on `--paper`, 3.41:1 on `--bg`, 3.62:1 on
  `--surface-subtle` and 3.49:1 on `--surface-sunken`. Before, a select
  used `--control-line` (1.46:1 on `--paper`), the search field the divider
  line `--line`, and a guided text field 1.76:1. Where the line alone shows
  the field, WCAG 2.2 SC 1.4.11 asks for 3:1; this is the owner's decision
  of 23 November 2026, as for the cockpit's fields. The dark value
  (`#6b818a`) already reached 3:1. Buttons and the mode switch keep
  `--control-line`.
- `tests/playground/theme.test.mjs` checks more:
  - the three token blocks are all that comes before the rules, and the
    rules declare no token and no `color-scheme`;
  - every token is an opaque colour (`#rgb` or `#rrggbb`); only `--shadow`
    may carry an alpha channel;
  - every line on a control and every focus-ring rule is one of the listed
    declarations, so a later override or a descendant rule that moves a
    control to another line or puts a clipped ring back outside fails;
  - the focus ring reaches 3:1 also on a checked guided-answer card, on a
    hovered mode button and, as `--on-ink` on `--ink`, on the pressed mode
    button;
  - the field line reaches 3:1 in both sets on the four surfaces the fields
    sit on; the other light control lines are pinned at today's ratios
    (1.46, 1.33 and 1.74:1, below 3:1), so a change shows up; the dark ones
    reach 3:1.
- Theme storage: the wiring test checks that `app.mjs` hands the Theme
  button a storage getter that returns null where reading
  `window.localStorage` throws. A
  new test runs `theme.js` and the button wiring against a recording
  storage with no stored choice, with "dark" and with a foreign value, and
  fails on any use of the storage other than reading the choice:
  `setItem`, `removeItem`, `clear()` or a property write.
- `tests/playground/timeline.test.mjs` checks that the application-date
  timeline, which scrolls sideways, has `tabIndex` 0.
- The comments in `docs/playground/styles.css` and the test file claim only
  what the tests check. Both name the controls whose line is not a
  control-line token in either set: the guided-answer cards at rest keep
  the divider line, the primary button and a checked guided-answer card take the accent,
  and the JSON field, the text buttons and the finding summaries have no
  line.

### Cockpit: muted text and new guards

#### Changed

- The light `--muted` changes from `#64717f` to `#63707e`: 4.54:1 on
  `--surface-muted`, 5.06:1 on `--surface` and 4.72:1 on `--background`.
  The old value measured 4.48:1 on `--surface-muted`, below 4.5:1.
  `--muted-on-tint` stays for muted text on tinted containers.
- Text fields, selects and text areas now draw their line with
  `--input-border`, and its light value changes from `#9aa6b2` to
  `#7a8794`, the dark value: 3.67:1 on `--surface`, 3.29:1 on
  `--surface-muted`, 3.42:1 on `--background` and 3.31:1 on `--danger-bg`.
  Before, the `input, select, textarea` rule used `--control-border`
  (1.23 to 1.37:1 in light), and `.textInput` reached 2.48:1. Where the
  line alone shows the field, WCAG 2.2 SC 1.4.11 asks for 3:1; this is the
  owner's decision of 23 November 2026. `web/lib/theme.test.ts` checks the
  field line at 3:1 in both sets on all four surfaces and that both field
  rules use it.
- The other light control lines (buttons, the tri-state buttons, the
  inventory items) stay below 3:1 at today's values, by a recorded decision
  of the owner. `web/lib/theme.test.ts` pins the four light pairs at their
  ratios; the dark pairs reach 3:1.

#### Fixed

- The tri-state buttons (`.triState button`) set a background but no text
  colour, so their text took the browser's button text colour, not a token.
  They now use `--text`.

#### Added

- New guards in `web/lib/theme.test.ts`:
  - control lines: each control rule draws its line with `--control-border`
    or `--input-border`, and any other line on a control names only those,
    `--blue`, `0` or `none`;
  - muted text in tinted containers: the tinted containers are read from
    the stylesheet, and a rule that sets `--muted` text in one fails; the
    overrides of the global muted rules there use `--muted-on-tint` or
    `--violet`;
  - every control with a background sets a token text colour;
  - tokens are declared in the three blocks only, nothing else comes before
    the rules, and every `var(--...)` names a declared token;
  - deprecated system colours such as `WindowText` and vendor keywords such
    as `-webkit-link` fail "writes no colour outside the token sets" where
    they draw a colour;
  - no component or page has an inline style;
  - restoring a stored choice and a page load only read the stored choice,
    also with a foreign value (`web/lib/theme.test.ts` and
    `web/components/theme-toggle.test.tsx`);
  - `--red` on `--surface` is a text pair and `--blue` on `--danger-bg` a
    focus pair.
- `web/components/scroll-regions.test.ts` (new) finds the scrolling table
  wrappers (`tableWrap`, `scrollX`) and the code blocks in the components
  and pages, all but the print-only one, and checks that each has a role, a
  name that resolves in its file and `tabIndex={0}`, and that the
  stylesheet keeps their focus ring.

### Documentation upkeep

#### Changed

- `docs/playground.png` is recaptured from the current playground (theme
  button, Binding result heading, the Art. 4 AI literacy item first), and its
  alt texts in `docs/overview.md` and `docs/surfaces.md` say what it shows.
- The adaptation plan marks H4 (dark mode) and H5 (share link) as built,
  owner decision 3 (the Art. 50(2) date) as resolved and decision 4 (the H7
  screens) as resolved in part; Art. 6(1c) and the coverage-map gaps stay
  open. The ADR index lists ADR 0005 as Accepted, as the record itself says.
  axe (WCAG 2.2 AA and best-practice rules, 19 November 2026) reports no
  violation on the classified playground in either scheme at 1280 and 375 px.

### Annex III question in two steps (D5)

#### Changed

- The playground's guided intake asks for the Annex III area first, headed as
  in Annex III ("Annex III(4): Employment, ..."), then lists only that area's
  points with "None of these" and "I don't know which point". Critical
  infrastructure, the area with one point, gets the second page too, so its
  safety-component condition is read before it is chosen. "I don't know" on
  either page records `III.unsure`, as before. Selecting area radios, by
  click or arrow key, changes no answer until Continue, and Back from another
  area's point page restores the saved point. Back from the next question
  returns to the point page the answer was given on. The stored answer and
  the profile are unchanged.

### One source for the obligations list and the obligation graph

#### Changed

- `report.obligations` and `report.obligation_graph` came from two places,
  `catalog.py` and `obligation_graph.py`, and listed different articles for
  the same role. For a high-risk provider the list had Arts. 9 to 15 and no
  Arts. 16, 18 to 21, 40 to 42, 43(2) or 44; the graph had the reverse. Only
  the graph had Art. 49(2), Art. 49(5), Art. 56 and the Art. 111(2) items.
  Every duty is now written once, as a graph item, and the list is the graph
  without the Art. 50 items and four review tasks, in the same order
  (`obligation_graph.listed_obligations`; titles in `catalog.DUTY_TITLES`).
  The review tasks stay in the graph only (`GRAPH_ONLY_ITEMS`): Arts. 40(1)
  and 42 grant presumptions of conformity, Art. 44 governs the certificates
  notified bodies issue and Art. 56 addresses the AI Office and the Board,
  so none of them is a provider duty.
- The graph gains items for Arts. 9 to 15 (`high-risk.provider.9` to
  `high-risk.provider.15`), with the list's wording, dated like the Art. 16
  item by the Chapter III date of the route and `determined`. Their evidence
  artifact names are new. A high-risk provider report for an Annex III
  system now has 22 obligations and 24 graph items (15 and 17 before).
- The graph gains three GPAI items, all `review_required`.
  `gpai.provider.53.4` and, with systemic risk, `gpai.provider.55.2` are
  dated like the other Chapter V items and state the third sentence of
  Art. 53(4) and of Art. 55(2): a provider that does not adhere to an
  approved code of practice or does not comply with a European harmonised
  standard demonstrates alternative adequate means of compliance for
  assessment by the Commission. `gpai.provider.41` states the Art. 41(5)
  duty of a general-purpose AI model provider: where common specifications
  cover its Chapter V obligations and are not followed, justify compliance
  with Chapter V, Section 2 (and Section 3 with systemic risk) to a level at
  least equivalent. Art. 41 is in Chapter III, Section 5, so the item takes
  the general date, 2 August 2026 (Art. 113, second paragraph), or
  2 August 2027 for a model placed before 2 August 2025 (Art. 111(3)), not
  the Chapter V date. A GPAI provider's list has 6 entries (11 with
  systemic risk), 5 (10) under Chapter V plus the Art. 41 entry, two
  (three) more than before, and the Art. 4 entry where the profile also
  holds an operator role.
- The list gains Arts. 16, 18 to 21, 41, 43(2), 49(2), 49(5), 53(4), 55(2)
  and 111(2) wherever the graph has them. The high-risk provider's Art. 41
  entry states the Art. 41(5) duty: where common specifications apply and
  are not followed, justify technical solutions that meet the Section 2
  requirements to a level at least equivalent.
- Where both had an article with different wording, the list takes the
  graph's requirement: Arts. 17, 22 to 27, 43, 47, 48, 49 and 53(1)(a). The
  Art. 43 entry now carries the Art. 43(1) sentence for an Annex III, point 1
  system, as its graph item does.
- Nine graph requirements are reworded to follow the Official Journal text
  (both lists carry them): Art. 16 names Section 2 and Art. 16(b) (name,
  registered trade name or registered trade mark and contact address, on the
  system or its packaging or documentation); Art. 17 and Art. 53(1)(c) say "Put in
  place"; Art. 18 lists the five Art. 18(1) items kept for 10 years, not the
  logs, which are Art. 19's; Art. 24 says "Before making the system
  available"; Art. 25 names the three Art. 25(1) circumstances; Art. 26 says
  "assign human oversight to natural persons"; Art. 41 states Art. 41(5);
  Art. 53(1)(a) says "Draw up and keep up to date".
- Unchanged over the 19 examples and a matrix of 7,776 further profiles
  (roles, Annex III points, Annex I sections, dates and screens): tier,
  disposition, findings, documentation items, transparency obligations,
  unverified citations and every existing graph item but the nine
  rewordings. No list entry is removed.
- `tests/test_obligation_catalog.py` holds the two lists to each other. The
  worked examples, the sample output, the sample dossier, the case study,
  the goldens and `docs/demo.png` follow the new output.

#### Upgrade notes

- `report.obligations` changes shape: an Annex III provider report has 22
  entries instead of 15, and entries for up to 12 articles are new (Arts.
  16, 18 to 21, 41, 43(2), 49(2), 49(5), 53(4), 55(2) and 111(2); Art. 41
  for both a high-risk and a GPAI model provider). The requirement strings
  of 12 existing kinds of entry change: Arts. 17, 22 to 27, 43, 47, 48, 49
  and 53(1)(a). Code that counts the entries, matches their text or keys on
  the set of articles, such as an inventory export or the cockpit's
  portfolio count, must be updated. For a conditional entry, read its graph
  item for the trigger, `review_status` and the date note.

### Art. 27 review questions for an unsettled route

#### Changed

- Two cases now add an Art. 27 open question. With `III.unsure`, a deployer
  whose status does not require a FRIA learns that Annex III, points 5(b)
  and 5(c) would require one whatever the status (Art. 27(1) AIA). With an
  asserted Art. 6(3) derogation on a system also on the Annex I route
  (Section A or not given), the FRIA stays listed and the question says it
  falls away if the derogation is established, as the system would then be
  high-risk only under Art. 6(1). Both reports were already
  `requires_review`; the disposition does not change. `docs/methodology.md`
  ("FRIA Logic") states the rule.

### Inventory outside a clone

#### Fixed

- The example inventory (`eu-ai-act-local-api inventory`, the cockpit's
  inventory and `build_example_inventory()`) reads `examples/` relative to
  the working directory, and the installed package does not include it. From
  any directory but a clone's root, it listed no systems, gave no warning and
  reported `determined`. It now warns that the directory is missing, or that
  it holds no valid system profile, says that the inventory therefore lists
  no systems, and reports `review_required` with that warning as the next
  action. Run from a clone's root, the inventory is unchanged.

### Version stamp

#### Added

- `eu-ai-act-classify --version` prints `eu-ai-act-classifier` and the
  installed version, then exits 0.
- A report did not say which classifier version produced it. Every
  `ClassificationReport` now carries `classifier_version`, the package
  version that `--version` prints. The field reaches the `--json` output, the
  MCP tool, the local API and the cockpit, the playground's JSON export and
  the review dossier (`report.json` and `dossier.json`). The text report is
  unchanged. The stamp names the version in `pyproject.toml`, which moves
  only at a release: a build from `main` between releases, the Pages
  playground included, carries the last release's number although its output
  can differ from that release's.

#### Changed

- `schemas/classification-report.v1.schema.json` lists `classifier_version`
  as a required string. A report written before this change has no such
  field, so it no longer validates against the report schema.
- `examples/classification-packet.json` carries the version as well, so a
  version bump now also regenerates it with the command in
  `docs/TESTING.md`.

### Collaboration store and bridge errors

#### Fixed

- `save_workspace` wrote `runtime-data/collaboration-workspace.json` in
  place, so a write that stopped partway left half a JSON document. It now
  writes a temporary file in the same directory and renames it over the old
  one, and a failed write leaves the previous file as it was. On POSIX
  systems the file is now readable and writable by its owner only.
- A stored workspace that was not valid JSON, or that was built for another
  inventory (for example before an example was renamed), failed every
  collaboration action, the page load included, until the file was deleted
  by hand. The bridge now renames such a file to
  `collaboration-workspace.unreadable-<UTC time>.json` or
  `collaboration-workspace.stale-<UTC time>.json`, starts a new workspace and
  records a `recovered` event that names the renamed file.
- `review_cell` compared a lock time without a time zone with one that has
  one and raised `TypeError`, for example after an import of a file with such
  a lock. It now compares both in UTC, as `lock_cell` does, and answers
  `409 Conflict` while another reviewer's lock runs.
- `local_api` printed pydantic's message, which repeats each rejected value
  and links pydantic's documentation, and a traceback for any other failure.
  It now prints the number of errors, each field path and each reason, and
  exits 1 with `{"error": "the classifier bridge failed"}` for any other
  failure. An `expectedRevision` that is not a number and `answers` that are
  not an object are now rejected as input instead of failing with a traceback.
- The cockpit routes returned the bridge's whole stderr, or the text of a
  JavaScript error, in the HTTP response. They now return local_api's message
  for rejected input and a fixed text otherwise: `classifier bridge timed out`,
  `classifier bridge failed` or `request body is not valid JSON`. The JSON
  parser's message, which quoted the start of the request body, no longer
  reaches the response.

### Tests cover every example, `--strict` and the cockpit types

#### Changed

- `tests/test_golden_json.py` locks the classification summary of all 19
  example profiles, not only `examples/credit_scoring.json`, and resolves its
  paths from the repository root. `uv run python tests/test_golden_json.py`
  rewrites the goldens after a reviewed rule change.
- `tests/test_cli.py` checks the `--strict` exit codes: 1 for a prohibited
  and for a `requires_review` report, 0 otherwise.
- `tests/test_web_types.py` fails when a type in `web/lib/types.ts` no longer
  matches the pydantic model it mirrors, field by field. It found four
  profile fields and one report field missing there (`assessment_date`,
  `annex_i_legislation`, `intimate_imagery`, `child_sexual_abuse_material`;
  `scope_assessment.assessment_date`), which `web/lib/types.ts` now declares.
- `tests/test_ci_workflow.py` also catches an inline `permissions:` value on a
  job other than `deploy` and a condition on the npm audit step.
- A test pins the effect text of the Art. 6(3) derogation finding for an
  Annex I, Section B product in an Annex III area.

### Docs and the cockpit health route say what the code does

#### Fixed

- The cockpit's `/api/health` answered `persistence: "local_in_memory"`, and
  `PRIVACY.md`, `docs/surfaces.md`, `docs/DESIGN.md` and `docs/FEATURES.md`
  described the cockpit's state as in-memory or local, while
  `/api/collaboration` saves reviewer names, overrides and comments to
  `runtime-data/collaboration-workspace.json`. The route now answers
  `persistence: "local_file"` with that path as `store`, and the four docs
  name the file.
- `docs/coverage.md` said its minimal profiles name no roles. They hold the
  default `provider` role.
- `docs/reviewer-notes.md` read as if every Annex I, Section B report were
  `requires_review`. It now says that a Section B product with no Annex III
  area and no Art. 5 or Art. 50 screen carries none of the flags.
- `docs/source-status-model.md` said `verify_sources.py` "checks the source
  boundary". It now says what the check and `--update` do.
- `DEPLOYMENT.md` and the Pages entry below said a branch-source Pages build
  publishes before CI finishes. It publishes without waiting for CI and has
  finished after it.

### The FRIA follows Art. 27(1)

#### Fixed

- A deployer of a system that is high-risk only through Annex I (no Annex III
  area) got the Art. 27 FRIA obligation and graph item when it is a body
  governed by public law or a private entity providing public services.
  Art. 27(1) AIA reaches only "a high-risk AI system referred to in Article
  6(2)", and Regulation (EU) 2026/1744 amends only its paragraphs 4 and 5.
  `engine._fria_required` and the intake's `FRIA_OPEN` condition now require
  an Annex III area, so such a report lists no Art. 27 item and the guided
  intake no longer asks the two deployer status questions there. A VERIFIED
  ledger row quotes the provision. The bundled examples do not change.

### Section B flags reach the review gate

#### Fixed

- A report for an Annex I, Section B product returned `determined` when it
  also fell in an Annex III area, although Art. 2(2) AIA does not list
  Art. 6(2) and the report keeps the Annex III duties only as the
  conservative reading. The counsel flag sat in the finding detail and on
  the graph item, which the dossier and the cockpit do not list as open
  questions. `high_risk.evaluate` now adds the open question
  "Art. 2(2) AIA and Art. 6(2) AIA", repeating the flag, as
  `prohibited.evaluate` does for Art. 5 and `transparency.evaluate` for
  Art. 50. Where the result is high-risk, such a report is now
  `requires_review` and the duties stay listed. Where a prohibited practice
  makes the result prohibited, `engine.classify` drops the question and the
  report lists no Annex III duties ("A prohibited Section B report keeps no
  Annex III duties"). Other counsel flags, such as the Art. 113 dating flags
  on a plain Annex III report and the Art. 50 flag for a high-risk system
  already on the market, do not change the disposition:
  `examples/credit_scoring.json` and a plain Annex III(5)(b) provider report
  stay `determined`.
  `docs/methodology.md` ("High-Risk Logic") states the rule.

### Cockpit sets every Art. 50 fact

#### Fixed

- The cockpit had toggles for the Art. 50(1) and Art. 50(4) facts only, so a
  reviewer could not set `generates_synthetic_content` (Art. 50(2)) or
  `deploys_emotion_or_biometric_categorisation` (Art. 50(3)). Both stayed at
  `false` from the blank profile, and a system that generates synthetic
  content classified in the cockpit without its Art. 50(2) duty. The
  "GPAI And Transparency" group now has an on/off toggle for each, in
  Art. 50 order. They send booleans only, as `SystemProfile` types both
  fields as `bool`.
- The cockpit had no control for `used_for_financial_fraud_detection`
  (Annex III(5)(b) AIA). It now has a yes, no or unknown control.
- The cockpit's yes, no or unknown controls (this one, `is_ai_system`,
  `eu_nexus` and the deployer status) showed the chosen answer only by colour
  and did not tie the buttons to their question. Each is now a group labelled
  by its question, and each button sets `aria-pressed`, so a screen reader
  announces the question and which answer is set.

#### Added

- `web/components/cockpit-controls.test.ts` fails when a key of
  `SystemProfile` in `web/lib/types.ts` has no cockpit control and is not on
  the test's hidden list, and when an Art. 50 fact is not set by an on/off
  toggle. The hidden list names four fields with the reason for each:
  `assessment_date`, `intimate_imagery`, `child_sexual_abuse_material` and
  `annex_i_legislation`. The cockpit cannot set these facts.

### npm advisories fail CI

#### Changed

- The `web` job in `.github/workflows/ci.yml` runs
  `npm audit --omit=dev --audit-level=high` right after `npm ci`. A high or
  critical advisory in a runtime dependency of `web/package-lock.json` now
  fails CI before the cockpit's tests and build run. Moderate and low
  advisories are still listed but do not fail the job. Dev dependencies are
  left out: the cockpit ships none of them, and on 17 November 2026 a dev-only
  advisory with no fixed release (picomatch 4.0.7 through vitest,
  GHSA-fc5q-39xc-vjpf) would have failed every run. The runtime tree passes
  with 0 vulnerabilities.
  `tests/test_ci_workflow.py` checks the step and its place in the job.

### Cockpit API routes reject cross-site requests

#### Fixed

- Any web page the reviewer had open could write to the local cockpit. A
  cross-site POST with `Content-Type: text/plain` reached
  `/api/collaboration`, stored a reviewer override and, as an import, emptied
  the activity list. The four POST routes (`/api/classify`,
  `/api/artifacts`, `/api/dossier`, `/api/collaboration`) now call one guard,
  `web/lib/local-request-guard.ts`, before they read the body. It answers 415
  unless the body is `application/json`, and 403 when `Sec-Fetch-Site` marks
  a request from another origin or when `Host` or `Origin` names anything but
  `localhost` or `127.0.0.1` at the server's port, which also stops DNS
  rebinding.
- A DNS-rebound page could still read what the GET routes return: the
  review workspace with reviewer names, overrides and comments
  (`/api/collaboration`), the inventory and the other bridge output. The
  five GET routes that run the bridge (`/api/collaboration`,
  `/api/workspace`, `/api/inventory`, `/api/schema`, `/api/sources`) now call
  `rejectUnsafeLocalRead` from the same guard first, which applies the
  `Sec-Fetch-Site`, `Host` and `Origin` checks and answers 403.
  `/api/health` returns fixed text and stays open.
- An import replaced the whole collaboration workspace, its activity list
  included. It still replaces the review cells, but the activity list now
  keeps every earlier entry, adds the file's entries it lacks and ends with
  an `imported` event that names the actor and counts the added entries.

#### Changed

- `npm run dev` and `npm run start` in `web/` bind to `127.0.0.1`. Next.js
  binds `0.0.0.0` by default, which put the cockpit on every network the
  machine joined.

### Operator roles reach the review gate

#### Fixed

- A profile whose roles did not match its facts returned `determined`: a
  deployer with `is_gpai_model` got the Art. 53 items for the GPAI model
  provider, and a high-risk profile holding only `gpai_provider` got no
  duty at all. Each of these mismatches now adds an open question and the
  result is `requires_review`: a high-risk tier with no operator role for
  the system, `is_gpai_model` without the `gpai_provider` role, and the
  `gpai_provider` role without `is_gpai_model`. The items stay listed.
  An Art. 50 item for a role the profile does not hold raises no question:
  the legal fixtures for Art. 5(1)(ba) and (bb) fix a deployer of a
  generating system as `determined`. `docs/methodology.md`
  ("Operator Roles") states the rule.

#### Changed

- `roles` must hold at least one role. `SystemProfile` rejects an empty list
  and `schemas/system-profile.v1.schema.json` gives `minItems: 1`. An empty
  list used to classify with no duty at all.

#### Upgrade notes

- A breaking input change: a saved profile, playground draft, share link,
  MCP call or inventory file with `"roles": []` is now rejected. The CLI
  exits 2, and the playground and the local API answer
  `roles: List should have at least 1 item after validation, not 0`. The
  example inventory skips such a file with a warning, so an inventory made
  only of such files lists no systems. Name at least one role; the old
  result, with no duty at all, matched no role.

### Playground deploys after CI passes

#### Changed

- A `deploy` job in `.github/workflows/ci.yml` publishes `docs/`, the browser
  playground, to GitHub Pages with `actions/upload-pages-artifact` 5.0.0 and
  `actions/deploy-pages` 5.0.1, both pinned to a commit SHA. It runs only on
  a push to `main` and only after the `test`, `lowest-direct`, `package` and
  `web` jobs pass for that commit, so a pull request run or a failed check
  publishes nothing. Until now Pages published `docs/` from the branch on
  every push to `main` without waiting for CI. The job skips until the
  repository variable `PAGES_SOURCE` is `actions`: the owner sets it when
  switching the Pages source to GitHub Actions, as `DEPLOYMENT.md` describes.
  Until then Pages keeps publishing from the branch. Like every other job, it has a
  15-minute timeout and its checkout does not persist credentials.
  `tests/test_ci_workflow.py` checks the job's trigger, dependencies,
  permissions and pins, and the timeout and checkout of every job.

### Deployer status: "I don't know" goes to review

#### Changed

- Where a deployer's public-authority status (`deployer_public_authority`)
  is not given, the report asks for it wherever it changes the result and
  goes to review, instead of reading the gap as "no": on every Annex III
  point (Art. 49(3) AIA; for `III.unsure`, where nothing else points to the
  status, with the note that point 2 is registered at national level), on
  point 2 with the Art. 49(5) pointer to
  national registration, and on an Annex I route without an Annex III area
  for a system placed on the market or put into service before 2 August
  2028, or undated, that is no Section B product and has no
  `public_authority_use`, where the 2 August 2030 date of Art. 111(2),
  second sentence, AIA may turn on it. That question says that a
  public-authority deployer may indicate intended use by public
  authorities, asks for the date of an undated system, and names the
  contested Art. 111(2) cut-off where the answer rests on it.
- The guided intake asks the status exactly there and records "I don't
  know" as null instead of blocking. `transitions.public_authority_status_used`
  is that test for a profile in scope; the "not used" sentence of the Art. 111(2) check
  names where the status matters, and a status the engine does not use no
  longer starts the Art. 111(2) check by itself (an undated Section B
  product).
- `examples/credit_scoring_deployer.json` and
  `examples/life_insurer_pricing.json` state `deployer_public_authority:
  false`, and the two worked examples say why; both stay determined.
  `docs/methodology.md`, `docs/reviewer-notes.md` and
  `docs/research/adaptation-plan.md` follow.
- `docs/REGULATORY_CLAIM_LEDGER.md`: the rows on Art. 49(3) and Art. 111(2)
  say what the classifier does with an unset status. Row (39) of
  `docs/omnibus-coverage.md` names `_art_111_2_questions`, and ADR 0001
  records the status as a further conditional question whose "I don't know"
  writes its null default. `docs/surfaces.md`, the field description in
  the profile schema and the playground's field guide say what an unset
  status does now.
- The bundled examples stay below 450 characters as share links, 400
  before: `life_insurer_pricing` went from 393 to 418 by stating the
  status (`tests/playground/share.test.mjs`, S6 in the adaptation plan).
- `tests/test_deployer_status.py` covers each question, both wordings of
  the Art. 111(2) one and the cases where none is asked.
  `tests/test_intake.py` names the Section B route by its act
  (`annex_i_legislation` I.B.21), as the intake records it, pins the new
  "not used" sentence, holds the intake's condition to the engine's test
  on every grid state, and adds a Section A act and dates on and after
  2 August 2028 to the second grid.

#### Known limits

- A status given as true for a legacy or undated system ends determined
  although the report asks to confirm the intended use, because
  `public_authority_use` is a plain bool, so an answer of no could not close
  a question on it without a change to the profile schema. This was so
  before this change and is left to a follow-up.
- The Art. 111(2) status question is asked after an asserted significant
  change too, where the status changes only the wording of the report.

#### Upgrade notes

- A JSON profile of a deployer with a high-risk result on an Annex III
  point that leaves `deployer_public_authority` unset now ends in
  `REQUIRES_REVIEW`
  (`--strict` exits 1), and so does an undated or legacy Annex I deployer
  profile, other than for a Section B product, that sets neither it nor
  `public_authority_use`. Set the status to keep a determined result.

### Dark mode on the playground and the cockpit

#### Added

- Both surfaces follow the system's colour scheme, and a Theme button in
  each header cycles System, Light and Dark. The choice is stored as one
  word in the browser's local storage and applied before the first paint
  (`docs/playground/theme.js`; an inline script in `web/app/layout.tsx`).
  `PRIVACY.md` names that stored value.
- Both dark sets are for screens only. A page printed from a dark screen
  uses the light set, so the draft print of the cockpit (S8) stays black
  on white; its rules use the tokens (`--print-ink`, `--surface`).
- `tests/playground/theme.test.mjs` and `web/lib/theme.test.ts` check each
  token set: text at 4.5:1 on its surface, the focus ring at 3:1, in the
  dark set also the control-line tokens at 3:1; that the two dark blocks
  are identical; and that no colour is written outside the token sets.
  The playground's guided-answer cards at rest keep the divider line,
  below 3:1 in both sets; the primary button and a
  checked guided-answer card take the accent, and the JSON field, the text
  buttons and the finding summaries have no line.

#### Changed

- Every colour in `docs/playground/styles.css` and `web/app/globals.css`
  is a token. The playground's light values are the ones it had, except
  that eight near-identical surface tints fold into two (at most 2 of 255
  per channel on seven declarations).
- Accessibility, so that axe (WCAG 2.2 AA tags) reports nothing on either
  surface in either scheme: the playground's brand link takes its name
  from its text; in the cockpit, muted text on the tinted surface uses
  `--muted-on-tint` (it was 4.48:1), the review-note field has a label,
  and tables and code blocks that scroll can be reached by keyboard.

#### Follow-up: the five points left open by the review

- A click on the Theme button is announced: each surface has a visually
  hidden `role="status"` element that reads "Theme set to Dark" (or Light,
  or System). The button holds all three names and the stylesheet shows
  the one that matches `data-theme`, so with a stored choice the label is
  right at the first paint, before the playground's module loads or the
  cockpit hydrates.
- A choice made in one tab reaches the other open tabs (`storage` event),
  without an announcement there. The button cycles from the choice the
  page shows. With blocked storage a choice in the cockpit now lasts
  across its routes until the page is reloaded.
- The placeholders of the playground's JSON field and guided date field
  use `--placeholder`, as the search field does, at full opacity (Firefox
  dims placeholders by default). This changes the light design slightly:
  those two placeholders were the browser's default colour.
- Each of the cockpit's seven scrolling tables takes its accessible name
  from its panel heading; where one heading has two tables, a visually
  hidden caption (Layers, Skills, Routes, Connectors) tells them apart.
- Tests: the playground's button wiring and the cockpit's `ThemeToggle`
  have unit tests, without a DOM test dependency. The "no colour outside
  the token sets" guards now also catch the named and system colours and
  the colour functions (`oklch()`, `color-mix()`, `light-dark()` and the
  like).

### Print a draft artifact as PDF (S8)

- The cockpit's Export Pack has a print button. The printed page, or a PDF saved
  from the print dialog, shows only the draft notice and the selected artifact;
  the notice opens every printed page. The document title starts with "DRAFT"
  while printing, also when printing starts from the browser menu. Nothing is
  printable while a classification runs. No dependency is added
  ([ADR 0003](docs/adr/0003-export-route.md), parts 1 and 3). Checked in
  Chromium only.
- The inventory tile "Word package" reads "Draft package". The inventory JSON
  field `wordExportPackage` keeps its name.

### Application-date timeline in the playground (D3)

- The playground's "Application timeline" section opens with the report's
  dates side by side: one column per date in the report's timeline and
  obligation graph, in date order, with what starts on each, a "Date open"
  column for items without a date, a "see the date note" marker on items whose
  date carries a note, and the engine's answer on whether an item applies on
  the assessment date. On narrow screens the columns stack. The view only
  arranges what the report carries; no date is computed in the browser.
- The obligation graph cards also show the assessment-date answer, so a search
  keeps it.

### Obligation evidence tracker (S4)

#### Added

- The cockpit's Obligation Tracker keeps an evidence state (`not_started`,
  `in_progress`, `evidence_attached`, `reviewed`), an owner and a
  reviewed-on date for each obligation graph item of each sample system, in
  four lanes placed against the assessment date: "Applies on the assessment
  date", "Applies after the assessment date", "Dated; no assessment date set"
  and "Contested or open". Each row saves on its own with a revision; a
  second save from an older view answers 409 and the tracker reloads. A file
  lock makes this hold across bridge processes too. A reviewed-on date may
  not be after the bridge's local calendar date. A saved item shows as `stale`, with the reason in text,
  when the report or the item has changed since it was saved, or when it was
  reviewed before its source was retrieved. The Python bridge works out the
  lanes, the digests, the retrieval dates and the reasons
  (`evidence_tracker.py`); the browser computes no date. The tracker downloads
  as JSON with `draftNotice` first. It runs the full width of the cockpit
  below the AI systems inventory. The blank intake keeps no evidence
  ([ADR 0006](docs/adr/0006-evidence-model.md), now Accepted).
- The cockpit's intake has an "Assessment date" field for
  `SystemProfile.assessment_date`, empty by default. With a date the engine
  says, where every reading agrees, whether an item applies on it; an item
  with a date note or no date stays in Contested or open unless the engine
  says it applies on that date, which places it under Applies on the
  assessment date. The tracker leaves out the lanes that cannot hold an item
  for the date given: the two placed against the date while none is set, and
  "Dated; no assessment date set" once one is. The report digest leaves out
  the date the engine writes into Art. 5(1)(ba)/(bb) prose, so a new date
  stales saved rows only where the outcome changes.
- `/api/collaboration` takes two actions, `evidence_view` and `evidence`
  (docs/API.md). `evidence_view` is read-only, and the cockpit page now reads
  the workspace through it on each classification. The label catalog gains
  `evidence_state`, `evidence_lane` and `evidence_stale_reason`.

#### Changed

- The collaboration workspace (`review.collaboration.v1`) gains an `evidence`
  list. A file saved before it loads with no evidence and is not archived.
- The collaboration snapshot carries `draftNotice`, and the self-assessment
  page's "Export local workspace" writes it first; an import ignores it.
- `/self-assessment` renders on each request instead of at build time, so
  its export carries the review cells and evidence saved since the build. An
  export from the build-time snapshot, imported back, would have replaced
  them with older ones.
- A workspace archived as stale for the inventory hands its evidence records
  to the new workspace; the `recovered` event counts them in
  `evidenceCarried`.
- An import replaces the evidence only when the file has an `evidence` key; a
  file without one keeps the current records.
- A build of `main` from before the tracker drops the `evidence` list on its
  next save; export the workspace before going back to one. A released
  version rejects a workspace saved by 0.4.0 as stale instead (see the
  upgrade notes above).
- `docs/cockpit.png` is recaptured with the lane-based tracker and the
  Assessment date field.

### CI

- The coverage floor rises from 95 % to 96 % (`--cov-fail-under=96`), the
  integer part of the measured total. The comment in
  `.github/workflows/ci.yml` gives that total, 96.90 % on 23 November 2026.

## 0.3.0 (2026-11-16, not published)

#### Upgrade notes

Profiles and CI jobs that pass on 0.2.2 can fail or change on 0.3.0. Pinning
`eu-ai-act-classifier==0.2.2` keeps the 0.2.2 behaviour while you update them.

- `application_date` on an obligation-graph item can be null where the date
  turns on a placing date the profile does not give: the Chapter V items of a
  general-purpose AI model without `gpai_model_placing_on_market_date` or
  `placing_on_market_date` (Art. 111(3)), and `transparency.1` for a provider
  with `generates_synthetic_content` and no `placing_on_market_date`
  (Art. 111(4)). It can be null while `applies_on_assessment_date` is true.
  The Python model types it `str | None`, and the 0.2.2 report schema rejects
  such a report.
- The JSON report and its models have two new keys, both null by default:
  `applies_on_assessment_date` on every obligation-graph item (true, false or
  null; null without an `assessment_date`) and `scope.assessment_date`. The
  report schema allows extra keys, so the 0.2.2 schema accepts them; key-set
  and snapshot comparisons change.
- Every report in scope lists an Art. 4 AI literacy obligation (`Art. 4 AIA`)
  and a graph item `literacy.provider.4` or `literacy.deployer.4`, dated
  2025-02-02, once per provider or deployer role, whatever the tier.
  Minimal-risk and prohibited reports, whose `obligations` and
  `obligation_graph` were empty on 0.2.2, now hold these entries; for a
  prohibited system the item is `review_required`. A profile whose only role
  is `gpai_provider` gets none.
- `--strict` now exits 1 for five kinds of profile that 0.2.2 reported as
  `determined` (exit 0). Each now has an open question, so the disposition is
  `requires_review`:
  - `generates_synthetic_content` or `generates_deepfakes` with neither
    `5.1.ba` nor `5.1.bb` declared and no element facts, as in
    `examples/deepfake_generator.json`. Element facts in `intimate_imagery`
    and `child_sexual_abuse_material` that settle both points close the
    question.
  - a provider with `generates_synthetic_content` and no
    `placing_on_market_date` (the Art. 111(4) question).
  - a general-purpose AI model with neither
    `gpai_model_placing_on_market_date` nor `placing_on_market_date`
    (Art. 111(3)). The bundled GPAI examples now give
    `gpai_model_placing_on_market_date`.
  - an Art. 6(1) product with neither `annex_i_legislation` nor
    `annex_i_section`, which 0.2.2 treated as Section A.
  - an Annex I, Section B product with an Art. 50 trigger.
- A declared `5.1.ba` or `5.1.bb` without `assessment_date` keeps the tier
  `prohibited` and now goes to review. With an `assessment_date` before
  2026-12-02 the point no longer sets the tier to `prohibited`: the finding is
  `PROHIBITED.5.1.ba.not_yet_applicable` or its `5.1.bb` counterpart, and the
  report goes to review.
- A consumer that matches the text of the Art. 5(1)(ba)/(bb) screen question
  (`LATER_SCREEN_QUESTION`) must match the new wording quoting Art. 5(1a) and
  (1b); when the question is asked is unchanged.
- For an Annex III point 2 to 8 provider the graph lists
  `high-risk.provider.43.2` (Art. 43(2) internal control) in place of
  `high-risk.provider.44`.
- An Annex I report has one or two more findings: `HIGHRISK.6.1c` on every
  Annex I route and `HIGHRISK.2.13` for Section A.
- New optional profile fields: `assessment_date`, `annex_i_legislation`,
  `intimate_imagery`, `child_sexual_abuse_material` and
  `used_for_financial_fraud_detection` (default false; true or null on a
  `III.5.b` profile raises a review question). No field or value was removed,
  so a profile valid on 0.2.2 stays valid. `annex_i_legislation` takes
  `I.A.2` to `I.A.12` and `I.B.13` to `I.B.21`; `I.A.1`, and an
  `annex_i_section` that contradicts the legislation, exit 2. 0.2.2 and its
  profile schema reject any profile that uses a new field. The new models are
  in `eu_ai_act_classifier.models`; the package root does not export them.
- Both schema files keep their names and `$id`s, which point at `main`, and
  `main` already serves the 0.3.0 versions. A kept copy of the 0.2.2 report
  schema rejects a report with a null `application_date`. Reports from 0.2.2
  validate against the 0.3.0 schema.
- The CLI prints an invalid profile as one `field: message` line per error
  after `error: invalid SystemProfile:`, without pydantic's report and its
  `errors.pydantic.dev` links. The exit code stays 2.
- The MCP tools type `profile` as `SystemProfile`: `list_tools` returns its
  schema, and a validation error names the model
  `classify_ai_systemArguments` and the field as `profile.<field>`. The
  `[mcp]` extra needs `mcp>=1.21.1`.
- `--update` without `--verify-sources` exits 2; 0.2.2 ignored it. From an
  installed package, `--verify-sources --update` exits 2 before any request.
  `python -m eu_ai_act_classifier.verify_sources` exits 1 when a URL fails;
  0.2.2 exited 0.
- Changed text and ids: the limited-risk label reads "transparency duties
  (Art. 50 AIA)"; `regulation` ends with ", as amended by Regulation (EU)
  2026/1744"; the `HIGHRISK.III.5.b` and `HIGHRISK.III.5.c` titles name
  natural persons; with `--advisory`, `guidance.transparency` is
  `guidance.transparency-guidelines`, and Art. 50(2) and (4) profiles also get
  `guidance.transparency-code-of-practice`; the source manifest replaces
  `transparency-guidance` with `art-50-code-of-practice` and
  `art-50-guidelines`.
- `deployer_public_authority` counts only for a profile with the `deployer`
  role, and `significant_change_after_application_date` only where
  Art. 111(2) uses it. Elsewhere the scope notes say the answer "is given, but
  it is not used". Tier, disposition and obligations stay the same.
- `eu-ai-act-local-api` names artifact files with the CLI's slug, for example
  `provider-a-cv-screening.annex-iv-checklist.md`.
- 0.3.0 needs `pydantic>=2.11`; 0.2.2 accepted `>=2.6`.

Changes since 0.2.2.

### Claim ledger checked again in the pinned texts

#### Changed

- The Art. 5(1)(ba) and (bb) screen question (`LATER_SCREEN_QUESTION`,
  #63) quotes Art. 5(1a) and Art. 5(1b) as the findings for those points
  do. It paraphrased Art. 5(1a)(a), leaving out "without requiring
  significant technical modification" and what the safeguards must do,
  and did not name Art. 5(1b). The question asked where only one point
  is unscreened (#66) quotes Art. 5(1a), and for point (ba) Art. 5(1b),
  too. `docs/methodology.md` states Art. 5(1a)(a)(ii) with all its
  elements, and point (7) of `docs/omnibus-coverage.md` names the element
  the question left out. The playground wheel is rebuilt.
- `docs/REGULATORY_CLAIM_LEDGER.md`: the rows whose access date was before
  11 November 2026 were checked again on 16 November 2026 in the Official
  Journal texts pinned in `sources/` and against the code. Each re-checked
  row names the snapshot files and the amending point, and its access date
  moves to 16 November 2026; the row on the GPAI provider guidelines page
  (a Commission page) and the row on fact-specific classification (no
  provision) keep theirs. The rows on Art. 2(2), the machinery move, the
  Art. 2(13) note and the partial encoding describe `annex_i_legislation`
  (#66). The VERIFIED row on the consolidated text no longer calls it the
  current one, since the pinned files cannot show a later consolidation.
  The corrigendum row quotes the English Art. 6(1b) from the pinned text;
  that no English correction exists rests on the HTTP 404 of 14 November
  2026.
  The Stand date moves to 16 November 2026.
- `docs/research/adaptation-plan.md` unparks H7: the Art. 5(1)(ba)/(bb),
  Art. 5(1a)/(1b) and Art. 4 items are built, and their wording was
  checked in the pinned texts.
- The entry for #63 below was missing and is added.

#### Added

- `tests/test_sources.py` checks the quotations in the provision column
  of every CORRECTED and PENDING ledger row that cites a snapshot, as it
  already checked every column of the VERIFIED rows. It also checks that
  `ART_5_1A`, `ART_5_1B` and the two point texts in `LATER_PROHIBITIONS`
  are the Official Journal's words, straight quotation marks aside.
- `tests/test_prohibited.py` checks that both screen questions quote the
  paragraphs.

#### Upgrade notes

- A consumer that matches the text of the screen question must match the
  new wording. When the question is asked is unchanged.

### Omnibus coverage map

#### Added

- `docs/omnibus-coverage.md` lists every amending point of Art. 1 of
  Regulation (EU) 2026/1744 (points (1) to (43)) and its Arts. 2 to 4 with
  the classifier's status for each (encoded, flagged for review, outside the
  classifier's scope, or not encoded) and where the code or the claim ledger
  handles it. Written on 31 October 2026 and checked again row by row
  against the Official Journal text pinned in `sources/` and against the
  code after #14, #59, #55 and #66. `tests/test_omnibus_coverage.py` checks
  that every point has one row, that every file, symbol and id the map's
  last column names exists and that every ledger row it names is in the
  claim ledger. The claim ledger's "in part" row points to the map.
- The corrigendum to Regulation (EU) 2026/1744 (CELEX 32026R1744R(01), OJ L
  2026/90810, 29.9.2026) was read on 14 November 2026. It exists in German
  only and changes one phrase of the German text of Art. 6(1b); the English
  text the classifier relies on is unaffected. A CORRECTED row in the claim
  ledger records it.

### Research notes brought up to date

#### Changed

- `docs/research/2026-10-competitive-landscape.md` marks the Art. 50(2)
  grace-period conflict as resolved (Art. 111(4) AIA: "by 2 December 2026";
  recital (38): a transitional period of four months), and
  `docs/research/adaptation-plan.md` records the same Art. 50(2) check
  and notes that the Art. 5(1)(ba)/(bb) screens are encoded since #30 and
  that #66 tests them element by element, each as a dated update line next
  to the original text.

### MCP tools: typed input schema and read-only annotations

#### Changed

- `classify_ai_system` and `classify_ai_system_text` type their `profile`
  parameter as the `SystemProfile` model instead of `dict`, so `list_tools`
  returns the profile's JSON Schema (field names, the `prohibited_practices`
  and `annex_iii_area` codes, date patterns) and the SDK validates the
  argument before the tool runs; an invalid profile is still a `ToolError`
  naming the field, now as `profile.<field>`. Both tools carry
  `readOnlyHint`/`idempotentHint` true and `destructiveHint`/`openWorldHint`
  false. Verified on the locked mcp (1.30.0) and on the 1.21.1 floor. The
  MCP guide notes that SDK v2 renamed `FastMCP` to `MCPServer` and that v1
  receives critical bug fixes and security patches only; the migration is the
  owner's call.

### Readable CLI validation errors

#### Fixed

- An invalid profile no longer prints pydantic's raw report with
  `errors.pydantic.dev` links. The CLI prints one line per error as
  `field: message`: an enum error lists the allowed values and the value
  given, an unknown field says so and points at `--schema profile`, and a
  date error shows the validator's own message. Exit code stays 2.
  `tests/test_cli.py` covers every error path and the `--strict` exit codes.

### Precision notes from Regulation (EU) 2026/1744

#### Changed

- `placing_on_market_date` and `putting_into_service_date` carry a
  description in the JSON Schema, the field guide and the guided intake: ISO
  dates, and for Art. 111(2) AIA the date the first unit of that type and
  model was placed on the Union market or put into service decides
  (recital 39 of Regulation (EU) 2026/1744).
- The Art. 73 obligation and graph item name both reporting routes: the
  market surveillance authorities of the Member States where the incident
  occurred (Art. 73(1)), or the AI Office where it is exclusively competent
  for the system under Art. 75(1) (Art. 75(1a), inserted by Art. 1,
  point (31)).
- The Art. 72 obligation and graph item say that the post-market monitoring
  plan is part of the Annex IV technical documentation and that the
  Commission's guidance and template are due by 2 September 2027
  (Art. 72(3) as replaced by Art. 1, point (30)).
- The playground footer links the consolidated text of 27 July 2026 instead
  of the 2024 text.
- The provisions above were checked on 14 November 2026 in the Official
  Journal texts pinned in `sources/` (VERIFIED rows of that date in the claim
  ledger).

### Art. 50 Commission documents read

#### Changed

- The two Art. 50 sources that #14 added from search results were read on
  the Commission's site: the pages on 12 and 14 November 2026, the documents
  on 14 November 2026. Both lose `[noch zu verifizieren]` and carry the
  retrieval date 2026-11-14 (`ART_50_SOURCES_RETRIEVED_ON`). The code is
  named as on the Commission's policy page, "Code of Practice on
  Transparency of AI-generated Content" (final text of 10 June 2026;
  Art. 50(2), (4) and (5)). The
  guidelines are the Communication C(2026) 7702 final of 5 November 2026,
  issued under Art. 96(1)(d), and the source links the Commission's library
  page that holds them. The code does not cite Art. 50(7); the guidelines
  refer to it, in points (146) and (147), as a code of practice assessed as
  adequate pursuant to Art. 50(7), and the source note says so. The advisory
  notes drop
  "reported as" and "Not primary-verified". The claim ledger has a CORRECTED
  row of 14 November 2026 with the documents' SHA-256 digests.
- The GPAI provider guidelines source points to the Commission's library page
  for the guidelines instead of an on-the-fly printable PDF link and carries
  the page's title; its retrieval date is unchanged, as the page's last update
  (20 April 2026) predates it.
- `--verify-sources --update` moves all three retrieval dates together, still
  only when every URL is verified.

### Art. 4 AI literacy duty

#### Added

- Every report whose scope is not outside the AI Act lists an Art. 4 AIA
  obligation and a graph item (`literacy.provider.4`, `literacy.deployer.4`,
  dated 2025-02-02) once per provider or deployer role the profile holds,
  whatever the tier: take measures to support the AI literacy of staff and
  other persons operating or using the system on the operator's behalf, in the
  words of Art. 4(1) as replaced by Art. 1, point (5) of Regulation (EU)
  2026/1744 (in force 27 July 2026). A minimal-risk run, such as
  `examples/spam_filter.json`, listed no obligation at all. Importers,
  distributors, authorised representatives and a general-purpose AI model
  provider as such get none. For a Section B product and for a legacy
  high-risk system the item is kept, flagged "Literal reading, confirm with
  counsel" and sent to review, as the Art. 50 items are. So it is for a system
  classified as prohibited: Art. 4 names no exception for it, and a
  prohibition can apply from a later date or be subject to an exception. The
  claim ledger has a VERIFIED row
  (Art. 4(1) and its date, checked on 14 November 2026 in the Official Journal
  texts pinned in `sources/`) and PENDING rows for the Section B reading and
  for a prohibited system.

#### Changed

- The limited-risk tier label reads "transparency duties (Art. 50 AIA)"
  instead of "transparency only", in the text report and the playground,
  since a limited-risk report also lists the Art. 4 duty.
- The system inventory's next action for a system whose only obligation is
  the Art. 4 duty reads "Record the determination, keep the Art. 4 AI
  literacy measures record and monitor source updates." No draft artifact
  covers Art. 4, so such a system is not sent to prepare draft artifacts.

### Pinned source texts

#### Added

- `sources/` holds byte-exact copies of Regulation (EU) 2026/1744, Regulation
  (EU) 2024/1689 (original and the consolidated version of 27 July 2026),
  Directive 2011/93/EU and Implementing Decision (EU) 2026/2274, with each
  file's request URL, retrieval date and SHA-256 in `sources/manifest.json`.
  `tests/test_sources.py` fails if a file no longer matches its digest. The
  classifier does not read these files.
- Each snapshot was compared with its EUR-Lex rendition on 10 November 2026.
  The renditions differ in presentation only (meta tags, scripts, link and
  image targets, a table class); the body text and the element structure are
  identical. The manifest records the EUR-Lex URL, the date, the digest of
  the EUR-Lex response and SHA-256 digests of the text and the structure,
  which the test recomputes offline. `scripts/compare_sources.py` repeats the
  comparison on request: it exits 1 when a text or structure differs and 2
  when a source could not be compared, for example when EUR-Lex answers with
  a bot challenge. The byte digests of the Publications Office responses have
  not been recomputed against a fresh download (see `sources/README.md`).

### Art. 5(1)(ba) and (bb) screen question for generators (#63)

#### Changed

- A profile that records synthetic content or deep fakes
  (`generates_synthetic_content` or `generates_deepfakes`) and declares
  neither `5.1.ba` nor `5.1.bb` raises an open question and goes to review
  instead of being determined; `--strict` exits 1. From 2 December 2026
  (Art. 113, third paragraph, point (a) AIA, as replaced by Art. 1, point
  (40)(a) of Regulation (EU) 2026/1744) Art. 5(1a)(a)(ii) can reach a
  general generator whose purpose is not generating such material, so the
  report asks rather than clears. The risk tier does not change.
- `examples/deepfake_generator.json` ends in `REQUIRES_REVIEW`
  (CASE_STUDY.md); `tests/test_prohibited.py` covers the question and its
  absence where a point is declared or nothing is generated.
- Since #66 the question also offers the element facts in
  `intimate_imagery` and `child_sexual_abuse_material`, is not asked of a
  system already classified as prohibited, and asks about one point where
  the profile screens only the other. Its wording is corrected in the
  entry on the claim ledger re-check above.

#### Upgrade notes

- A consumer that expected `deepfake_generator.json`, or any generator
  profile without the two codes, to be `DETERMINED` gets `REQUIRES_REVIEW`
  until the profile declares a point or records the element facts.

### Art. 5(1)(ba) and (bb) element by element, assessment date, Annex I acts

Ported from #34 onto the models on `main`; the cases in `tests/legal/fixtures/`
were written from the snapshots in `sources/` before the rules.

#### Added

- `intimate_imagery` and `child_sexual_abuse_material` take the element facts of
  Art. 5(1)(ba) and (bb) AIA (true, false or null each). The classifier applies
  Art. 5(1a)(a)(i) and (ii) to placing on the market and putting into service,
  Art. 5(1a)(b) to use and, for point (ba), Art. 5(1b), and reports a point as
  met, not met or UNKNOWN with the facts it turns on. A declared `5.1.ba` or
  `5.1.bb` still stands for the elements; a distributor-only profile stays
  UNKNOWN with review. The interim screen question of #63 stays for generators
  that give neither a code nor the facts.
- `assessment_date` decides whether a rule with a later date applies. Before
  2 December 2026 a met point (ba) or (bb) reads "prohibited from 2 December
  2026" and goes to review; with no date the prohibited tier is kept, with
  review. Each obligation-graph item carries `applies_on_assessment_date`.
- `annex_i_legislation` names the Annex I act (`I.B.21` is machinery under
  Regulation (EU) 2023/1230, Section B, point 21 since Regulation (EU)
  2026/1744) and decides the section. The guided intake asks it and the
  assessment date.
- The Art. 40 graph item names EN 18286:2026, published by Implementing
  Decision (EU) 2026/2274; for an Annex III, point 1 system the Art. 43 item
  states the Art. 43(1) choice between Annex VI and Annex VII. Both readings
  are labelled interpretations (S1, S2) and the items stay review_required.

#### Changed

- An obligation-graph item's `application_date` is null where it turns on an
  unknown placing date (Art. 111(3) and (4)); an open question asks for the
  date unless the assessment date falls on or after both possible dates. An
  assessment date before both still asks, because the day the duty starts
  turns on the missing date.
- An Art. 6(1) product with neither the Annex I act nor the section keeps the
  Section A duties and goes to review instead of being treated as Section A.
- Art. 50 for a Section B product raises an open question, as Art. 5 does.

#### Fixed (review of the port)

- A screened point (ba) or (bb) whose facts affirm the generation as a
  reasonably foreseeable and reproducible outcome or as the deployer's purpose
  but deny that the system generates the material was reported "not met",
  determined. A general generator whose reviewer answered `generates_material`
  false because generating such material is not its purpose passed the screen.
  Where that denial decides the result, the point is now UNKNOWN with an open
  question (Recital 12 of Regulation (EU) 2026/1744), and the field
  descriptions say that a foreseeable outcome or a deployer's purpose counts.
- `applies_on_assessment_date` was true for an unchanged legacy high-risk
  system's Chapter III and Art. 50 items once their date had passed, although
  the scope text and each item's note say that under Art. 111(2) the duties
  attach only after a significant change in design; it is now null there. For
  Chapter III, Section 5 and Chapter IX items it no longer takes the literal
  date's side between 2 August 2026 and the point (c) date.

### Audit fixes on commits merged after verification

#### Fixed

- Art. 6(1c) and Art. 2(13) AIA, which #30 added to the Art. 6(1) finding,
  were shown as verified although no primary source was recorded for them.
  They were read on 11 November 2026 in the Official Journal text of
  Regulation (EU) 2026/1744 (Art. 1, points (8) and (3)), in the snapshot
  pinned with its SHA-256 digest in #40, and the claim ledger now records
  that source. Each is now an `info` finding of its own, `HIGHRISK.6.1c` on
  every Annex I route and `HIGHRISK.2.13` for Section A, with
  `citation_verified` true. Their wording is unchanged; the `HIGHRISK.6.1`
  detail no longer states them, so an Annex I profile has one more finding
  (two for Section A).
- The Art. 111(1) carve-out for Annex X components and its two dates
  (placed on the market or put into service before 2 August 2027, brought
  into compliance by 31 December 2030) had no recorded source either. They
  were read on 11 November 2026 in the Official Journal text of Regulation
  (EU) 2024/1689; Regulation (EU) 2026/1744 amends Art. 111 only in
  paragraphs 2 and 4. The text and the dates are unchanged. Should one of
  the three citations be set back to `verified=False` in `citations.py`, the
  output flags it again: its finding's `citation_verified` turns false, and
  for Art. 111(1) the scope text, the Art. 111(2) graph notes and the
  timeline carry "[noch zu verifizieren]" and `unverified_citations` lists it
  where the scope text or a graph note states the carve-out.
  `tests/test_reread_pinpoints.py` checks this on a copy of the package with
  the three citations set to `verified=False`.
- The claim ledger has a VERIFIED row for each of the three, with the
  Official Journal text, the pinpoint, the access date (11 November 2026)
  and what was read. Each row points to the ledger's list "Sources read on
  11 November 2026", which gives each snapshot's file, request URL,
  retrieval date and SHA-256 digest. EUR-Lex itself could not be read
  from the session (2 and 11 November 2026), so the snapshot is the source;
  the "Stand" date stays 18 October 2026 with a dated note. Before that
  reading this branch showed all three as unverified (PENDING); that state
  was never released.
- Guided intake, playground field guide and the system-profile schema
  (`annex_i_section` and `AnnexISection` descriptions): the Annex I section
  text no longer states the contested literal reading of Art. 2(2) as
  settled. It says that the report keeps Art. 5, Art. 50 and any Annex III
  duties of a Section B product for review, as the PENDING ledger rows on
  Art. 2(2) record.
- The #31 entry below said "I don't know" pauses the run on all three new
  intake questions; the model-date question offers no "I don't know", and a
  blank model date means "not given".
- Guided intake: the number answer (training compute) takes the same inputs
  in the Python and the browser interpreter. Both accept ASCII digits only
  and trim only ASCII whitespace; before, Python also took Arabic-Indic or
  fullwidth digits, each side trimmed characters the other kept (a byte
  order mark in the browser, `\x1c` to `\x1f` and `\x85` in Python), and
  Python raised `ValueError` on `"\x1c5"` instead of reporting the answer as
  missing. The generated fixtures cover these inputs. An answer padded with
  a no-break space (`"\xa05"`), which both accepted before, is now invalid:
  the browser asks for a number again and the Python intake lists the
  question as missing. The question's hint and `docs/FEATURES.md` say so.
- Guided intake in the browser: the wizard passed a typed number through
  `String.prototype.trim()` before the interpreter saw it. An answer padded
  with a no-break space was therefore still accepted there, and one of
  whitespace only was read as blank, although the entry above and
  `docs/FEATURES.md` say that the browser asks for a number again. The
  wizard now hands the text over as typed, so the one grammar decides.
  `tests/playground/wizard.test.mjs` drives the wizard's number page.
- Guided intake: a long text that is not a number was refused in time that
  grew with the square of its length, in the browser's whitespace trim
  (added by the number-grammar entry, two above) and in the number pattern
  of both interpreters (already so on `main`). A share link can hold such a
  text: one of 200 characters kept the playground busy for about two
  seconds on opening, and the limit is 8,000 characters. The trim now scans
  from each end and the pattern reads a run of digits in one way only; it
  takes and refuses the same texts as before. Each interpreter has a test
  with a long text.
- Guided intake in Python: a number answer given as an integer beyond the
  float range (above about 1.8e308, which a JSON integer literal can be)
  raised `OverflowError`. It is now reported as missing, as in the browser,
  where `JSON.parse` reads the literal as Infinity.

#### Decisions

Taken in a Claude Code session on the owner's instruction of 10 November
2026 to answer the open decisions, and applied on 11 November 2026; the
owner has not reviewed the detail. The claim ledger records them too.

- Art. 6(1c), Art. 2(13) and Art. 111(1) are verified on the Official
  Journal snapshots pinned in #40, read on 11 November 2026.
- While Art. 111(1) is unverified, the binding timeline flags it in its note
  but does not add it to `unverified_citations`, which would send every
  report's source status to review. With the citation verified, neither
  applies.
- Number answers stay strict in both interpreters: digits 0 to 9, ASCII
  whitespace trimmed, anything else invalid.
- `HIGHRISK.6.1c` and `HIGHRISK.2.13` stay findings of their own.
- The ledger's "Stand" date stays 18 October 2026, with a dated note for
  the reading of 11 November 2026.

### Art. 49(3) public-authority status asked only of deployers (#54)

#### Changed

- The guided intake asks whether the deployer is, or acts on behalf of, a
  public authority (`deployer_public_authority`, Art. 49(3) AIA) only where
  the profile holds the deployer role on a high-risk route. The six bundled
  high-risk examples that name only a provider no longer open with the
  question unanswered. It still stops the run on "I don't know": for a
  deployer of an Annex III point 5(b) system with no public-authority use
  and no public law body, for one, a missing status reads like "no" and
  raises no review question, so `credit_scoring_deployer.json` still opens
  with it unanswered, and so does `life_insurer_pricing.json` (#14), a
  point 5(c) provider and deployer.
- The engine reads `deployer_public_authority` only for a profile that holds
  the deployer role. For any other profile, the Art. 111(2) caveat on
  systems intended to be used by public authorities turns on
  `public_authority_use` alone. Where a profile in scope gives a status that
  is not used (no deployer role, or a deployer with no high-risk route or
  with a prohibited practice screened), the scope check now says so:
  "deployer_public_authority is given, but it is not used".
- For a profile without the deployer role that gave `true` and does not
  assert public-authority use, the report no longer shows the text the
  status triggered, as for a profile that leaves it unset:
  - with a date before the Chapter III date, the caveat "A public-authority
    deployer is asserted: confirm whether the system is intended to be used
    by public authorities", with the conditional Art. 111(2)
    public-authority deadline that follows it, in the transitional status,
    the Art. 111(2) open question and the Art. 111(2) graph items, and,
    with an Art. 50 trigger, in the `TRANSPARENCY.50` finding and the
    Art. 50 item notes; the legacy notes on the other high-risk items lose
    their clause on that deadline ("as the public-authority deployer
    suggests");
  - with no date, the whole Art. 111(2) paragraph of the transitional
    status: the Chapter III date to compare with, the significant-change
    condition and the "Literal reading, confirm with counsel" flag, or, for
    an Annex I, Section B product without an Annex III area, the Section B
    Art. 111(2) statement.

  No profile's tier, disposition, obligations, finding rule ids or
  severities, graph item ids, dates or review statuses, or number of open
  questions changes (compared over 221,184 synthetic profiles).
- A high-risk profile without the deployer role that gives the status, as
  share links and drafts saved from the guided mode before this change do
  (the guided mode required an answer), now opens only in the JSON editor:
  the guided mode would drop the answer. There it classifies as described
  above.

### CI trust signals and dependency floors

#### Changed

- CI runs the Python suite on 3.13 and 3.14, gates statement coverage at 94 %
  (the integer part of the measured total; `pytest-cov` joins the `dev`
  extra), runs the suite at the lowest declared dependency versions
  (`uv run --isolated --resolution lowest-direct`) and installs the built
  wheel into a clean environment to run the CLI, expecting exit 1 for
  `examples/social_scoring.json --strict`. Each job has a timeout, checkouts
  do not persist credentials, and a new push cancels the superseded run of a
  pull request.
- The declared `pydantic` floor rises from `>=2.6` to `>=2.11`, the lowest
  version the lowest-direct job passes with on Python 3.13; the `mcp` extra
  floor (1.21.1) passes there too. The package classifiers add Python 3.14.

### Art. 111(2) change answer asked only where it is used (#43)

#### Changed

- The guided intake asks whether the system changed significantly
  (`significant_change_after_application_date`) only for a high-risk system,
  with no prohibited practice, placed on the market or put into service
  before its Chapter III date. There "I don't know" records `null`, which
  raises the Art. 111(2) open question, so the run goes to review instead of
  stopping. Profiles without such a date, the bundled examples among them, no
  longer open with the question unanswered.
- Where Art. 111(2) cannot use a given change answer (no date before the
  Chapter III date, no high-risk route, a Section B product without an
  Annex III area, or a prohibited practice), the scope check states that the
  answer is not used instead of echoing it. For a prohibited practice, the
  Art. 111(2) "not applied" sentence now appears only when a date or
  public-authority use is given.
- A profile that gives a change answer without such a date, as share links
  and drafts saved from the guided mode before this change do, now opens
  only in the JSON editor: the guided mode would drop the answer. It
  classifies the same there.

### Binding result apart from guidance notes in the playground (#38)

#### Changed

- The playground groups findings, open questions, obligations, the graph, the
  timeline, scope and sources under "Binding result". Commission guidance
  notes, when the toggle was on for the run, follow in a separate box headed
  "Nonbinding guidance notes" that says they change no tier, disposition or
  obligation.
- Links and primary actions use their own accent colour (`#5a3e85`); the
  limited-risk tier keeps `#2c4f7c`, and nonbinding source badges are grey.

### Share links in the playground (#39)

#### Added

- "Create share link" writes the profile, compressed with `deflate-raw` and
  base64url-encoded, into the address after `#p1.` (`#j1.` without
  compression). The fragment is not sent to a server. Opening a link
  validates the profile, opens it on the check-answers page and never
  classifies it on its own. Links above 8,000 characters are refused in favour
  of the JSON download, and a decoded profile above 1 MB is refused. A note
  next to the button says the link is not encrypted and that history sync
  and chat services keep it. In guided mode the link carries the answers
  once every question is answered.

### Source retrieval dates move only after every URL passes

#### Fixed

- `--verify-sources --update` set both source retrieval dates in
  `citations.py` to today even when source URLs failed, and those dates reach
  every report's source manifest. It now changes nothing unless every URL
  answers with a 2xx status; otherwise it names the failed URLs and exits 1.
  A 4xx or 5xx answer and a network error both count as failures.
- `--update` runs only in a source checkout: a `pyproject.toml` naming
  `eu-ai-act-classifier` next to `src/eu_ai_act_classifier/citations.py`.
  From an installed package it exits 2 before any request, where it used to
  rewrite the installed `citations.py` and write `dist/verified_sources.json`
  three directories above it.
- `--update` without `--verify-sources` is a usage error (exit 2); it was
  ignored.
- `python -m eu_ai_act_classifier.verify_sources` exits 1 when a URL fails and
  2 outside a source checkout; it always exited 0.

### Source URL check names itself

#### Changed

- `--verify-sources` and `python -m eu_ai_act_classifier.verify_sources` sent
  the User-Agent of desktop Chrome. They now send
  `eu-ai-act-classifier/<version> (+https://github.com/sebastianfoerste/eu-ai-act-classifier)`,
  with the version of the installed package.

### Source check reports bot challenges as unverified

#### Fixed

- `--verify-sources` counted every 2xx answer as a pass. EUR-Lex, which
  serves both binding sources, answers the check with 202 and an AWS WAF
  challenge page (`x-amzn-waf-action: challenge`), so both URLs passed
  although the document was never reached, and `--update` would have dated
  both binding sources from that page. A 202 answer, or a 2xx answer with AWS
  WAF's challenge header or script names, is now unverified: its line reads
  `[202 unverified]` with the reason, a closing line counts the outcomes (for
  example `7 verified, 2 unverified, 0 failed of 9 source URLs`), and a
  `warning:` line on stderr names the unverified URLs. Unverified URLs alone
  do not change the exit code: `--verify-sources` exits 0 unless a URL
  failed. `--update` moves no date unless every URL is verified, and exits 1
  otherwise. 4xx and 5xx answers and network errors still fail.

### Web cockpit dependencies pinned

#### Changed

- `web/package.json` names the versions `web/package-lock.json` already
  resolved (for example `next` 16.2.7 and `react` 19.2.7) instead of
  `"latest"`, so `npm install` outside the lockfile cannot pull a new major
  version. Dependabot proposes weekly npm updates for `web/`, minor and patch
  grouped.

### Web cockpit audit fixes within the pinned versions

#### Fixed

- `npm audit fix`, without `--force`, updated `web/package-lock.json` only,
  on top of the Dependabot updates to `next` 16.4.3 and `vitest` 5.0.5: as
  dependencies of other packages, `nanoid` 3.3.20, `source-map-js` 1.2.2 and
  `baseline-browser-mapping` 2.11.34. `npm audit` reports 3 vulnerabilities
  instead of 6. The `postcss` advisories remain: they need a `postcss`
  override above 8.5.22, and `next` and `vite` are listed only because they
  use that `postcss`.

### Web cockpit postcss override removed

#### Fixed

- `web/package.json` forced every `postcss` in the cockpit to 8.5.10 through
  `overrides`. The override dates from the first commit, when `next` 16.2.7
  pinned `postcss` 8.4.31. `next` 16.4.3 pins `postcss` 8.5.23 and `vite`
  8.3.5 asks for `^8.5.30`, so the override held both below their own
  versions and inside the three `postcss` advisories up to 8.5.22. Without
  it, `next` uses 8.5.23 and `vite` 8.5.32, and `npm audit` reports 0
  vulnerabilities instead of 3.

### Web cockpit stops tracking next-env.d.ts

#### Changed

- `web/next-env.d.ts` is no longer in Git, and `.gitignore` lists it. Next.js
  writes the file on `next dev`, `next build` and `next typegen`; `next build`
  with Next.js 16.4.3 added a line to the committed copy, so every build left
  the working tree changed. The Next.js TypeScript docs say to add the file to
  `.gitignore` and remove it from Git, and the `create-next-app` templates
  ignore it. `npm run build` writes it before its type check, and `npm test`
  does not need it.

### Web cockpit errors and artifact filenames

#### Fixed

- The cockpit's classify, artifacts, dossier and collaboration routes answered
  HTTP 400 for every failure of the Python bridge, including timeouts and
  crashes. They now answer 400 only when `local_api` rejects the input (exit 2
  with a JSON error line) and 500 otherwise; a stale write to the
  collaboration workspace still answers 409, and a request body that is not
  JSON still answers 400.
- The local API named artifact files after the raw system name, so a name such
  as "Provider A / CV screening" went into the download name unchanged. It
  now uses the slug the CLI's `--artifacts-dir` files use, for example
  `provider-a-cv-screening.fria.md`.

### MCP extra requires mcp 1.21.1

#### Fixed

- The `[mcp]` extra allowed `mcp>=1.2,<2`, but every `mcp` release from 1.2.0
  to 1.21.0 imports `eval_type_backport` from pydantic's internals, which
  pydantic 2.14 removed. With such an `mcp` and pydantic 2.14 or later,
  `mcp.server.fastmcp` does not import and the server exits with the install
  hint. The extra now requires `mcp>=1.21.1,<2`, and the hint names that
  range. `tests/test_mcp_server.py` passes with `mcp` 1.21.1 and with 1.30.0,
  the version `uv.lock` pins.
- `tests/test_docs.py` finds the server's tools by their `@server.tool(...)`
  decorator with or without arguments; it matched only `@server.tool()`. A new
  test checks that it finds the same tools as the server registers.

### eu-reg-mcp recommendation (#13)

#### Changed

- When `mcp.server.fastmcp` does not import, the MCP server's exit message
  still gives the pip, uvx and clone commands, and now ends by recommending
  eu-reg-mcp for Claude Code and Claude Desktop:
  `uvx --python 3.13 --from 'eu-reg-mcp[lint,classify]' eu-reg-mcp`.
- The README, `docs/surfaces.md` and `docs/mcp-configuration-guide.md`
  recommend eu-reg-mcp ahead of this package's own server. The guide and
  `docs/surfaces.md` also give the clone command
  `uv run --extra mcp eu-ai-act-classifier-mcp`.
- Every uvx command for eu-reg-mcp, and the exit message's uvx command for
  this package's server, passes `--python 3.13`, as the README and the
  guides already did for this package's server. eu-reg-mcp, the linter and
  this classifier require Python 3.13 or later; without the flag, uvx fails
  with `No solution found` when the default Python is older.

### Legal mapping corrections (#14)

These entries come from #14. After a first check in a GitHub mirror of
EUR-Lex, these provisions were checked on 11 November 2026 against the
Official Journal texts pinned in `sources/`, each in a VERIFIED row of the
claim ledger of that date: Art. 6(3), third subparagraph; Annex III, point
5(b) and (c); Art. 43(2) and Art. 43(3), last subparagraph; Art. 50(7); Art. 96(1)(d); and the titles
and dates in the regulation string. The check confirms wording and pinpoints.
The 2026-08-02 dating of the new Art. 43(2) item rests on the reading of
Art. 113 of 18 October 2026 (the CORRECTED and PENDING Section 5 rows). No
lawyer has adopted the conclusions, so confirm them with counsel before
reliance. The two Art. 50 Commission sources could not be opened then and
kept `[noch zu verifizieren]` until their documents were read on 14 November
2026 ("Art. 50 Commission documents read", above).

#### Added

- `used_for_financial_fraud_detection` (default `false`): point 5(b) excepts
  AI systems used for the purpose of detecting financial fraud. On a point
  5(b) profile, `true` or `null` adds an open question and the system stays
  high-risk, so the disposition is `REQUIRES_REVIEW` and `--strict` exits 1.
  The guided intake asks it only for a point 5(b) profile; "I don't know"
  records `null`.
- New example `examples/life_insurer_pricing.json` (Annex III point 5(c),
  provider and deployer, with profiling) and two worked examples in
  `docs/worked-examples/`, a bank's credit-scoring model and a life insurer's
  pricing model.

#### Changed

- Annex III labels as in Annex III: point 5(b) is "Creditworthiness
  evaluation and credit scoring of natural persons" and point 5(c) "Risk
  assessment and pricing for natural persons in life and health insurance".
  The 5(b) and 5(c) finding titles and the display labels from `labels.py`
  (#31) change with them.
- For Annex III points 2 to 8 the provider graph has
  `high-risk.provider.43.2` (Art. 43(2) AIA, internal control under Annex VI
  without a notified body, `review_required`) instead of
  `high-risk.provider.44` (Art. 44 certificate). Integrations that read
  `high-risk.provider.44` for these systems will no longer find it. Where the
  Chapter III duties apply, Annex III point 1, `III.unsure` and an Annex I
  product in Section A, or whose section is not given (also an Annex I
  safety component off the Art. 6(1) route, where the section is not asked),
  keep the Art. 44 item:
  the last subparagraph of Art. 43(3), as replaced by Regulation (EU)
  2026/1744, sends a system covered by Section A legislation that also falls
  under Annex III to that legislation's procedure. It names Section A only, so
  a Section B product on the Art. 6(1) route in points 2 to 8 gets the
  Art. 43(2) item. The new item is dated like the other Section 5 items: 2026-08-02 with
  "Literal reading, confirm with counsel".
- CI's coverage floor rises from 94 % to 95 % (`--cov-fail-under=95`), the
  integer part of the measured total of 95.02 %.
- The profiling rule is cited as "Art. 6(3), third subparagraph, AIA"
  instead of "Art. 6(3) subpara. 2 AIA".
- Art. 50 sources: the placeholder "Transparency guidance tracker" is
  replaced by the Code of Practice on marking and labelling of AI-generated
  content (Art. 50(7) AIA, `art-50-code-of-practice`) and the Commission
  guidelines on the Art. 50 transparency obligations (Art. 96(1)(d) AIA,
  `art-50-guidelines`). Their titles, dates and URLs came from search results
  only, so both carried `[noch zu verifizieren]` until the entry "Art. 50
  Commission documents read", above. With `--advisory`, every
  Art. 50 profile gets the note `guidance.transparency-guidelines` (was
  `guidance.transparency`), and profiles under Art. 50(2) or (4) also get
  `guidance.transparency-code-of-practice`.
- The regulation named in every report ends with "as amended by Regulation
  (EU) 2026/1744".

## 0.2.2 (2026-10-23)

#### Upgrade notes

Profiles and CI jobs that pass on 0.2.1 can fail on 0.2.2. Pinning
`eu-ai-act-classifier==0.2.1` keeps the 0.2.1 behaviour while you update them.

- Dates must be ISO dates (YYYY-MM-DD). A `placing_on_market_date` or
  `putting_into_service_date` such as "March 2026" is now rejected: the CLI
  exits 2, and `SystemProfile` and the MCP tools raise a pydantic
  `ValidationError`. 0.2.1 accepted any string.
- `--strict` now exits 1 for three kinds of profile that 0.2.1 reported as
  `DETERMINED` (exit 0). Each now has an open question, so the disposition is
  `REQUIRES_REVIEW`:
  - a high-risk system whose `placing_on_market_date` or
    `putting_into_service_date` is before its Chapter III date (2 December 2027
    with an Annex III area, 2 August 2028 for an Annex I product without one).
    Answering `significant_change_after_application_date` closes the question.
  - a deployer of an Annex III system other than point 2 that sets
    `public_authority_use` or `deployer_public_law_body: true`, or that deploys
    a point 5(a), 6, 7 or 8(a) system (Art. 49(3)). Setting the new
    `deployer_public_authority` field closes the question.
  - a general-purpose AI model dated only by `placing_on_market_date`. Giving
    the new `gpai_model_placing_on_market_date` closes the question.
- The high-risk graph items for Arts. 40 to 44, 47 and 48, Art. 49 where it
  applies, and Arts. 72 and 73 now carry `application_date` 2026-08-02 instead
  of 2027-12-02 (Annex III) or 2028-08-02 (Annex I), and all of them are
  `review_required`.
- Art. 49 registration, as an obligation and a graph item, is no longer listed
  for a system that is high-risk only as an Annex I product, or for an
  Annex III point 2 (critical infrastructure) system. 0.2.1 listed it for every
  high-risk provider.

Changes since 0.2.1. The release also carries #25 and #27 to #29, described
in their pull requests: the Annex III coverage matrix, JSON Schemas (printed by
`eu-ai-act-classify --schema profile` or `--schema report`; the classifier
ignores a `"$schema"` key in a profile), CI hardening and contributor files
(#25), a shorter README with the detail moved into `docs/` (#27), absolute
GitHub links in the README for PyPI (#28) and the playground screenshot (#29).

### Regulation (EU) 2026/1744 dating of the high-risk items (#26)

Checked on 18 October 2026 against Art. 113 and Art. 111 in the consolidated AI
Act of 27 July 2026 and Art. 1, points (39) and (40) of Regulation (EU)
2026/1744. Items whose dating is contested carry
"Literal reading, confirm with counsel".

#### Changed

- Corrected dating under Regulation (EU) 2026/1744. 0.2.1 gave every
  high-risk graph item the deferred date: 2 December 2027 for Annex III,
  2 August 2028 for Annex I. Art. 113, third paragraph, point (c), as replaced
  by Art. 1, point (40) of Regulation (EU) 2026/1744, defers only Chapter III,
  Sections 1, 2 and 3, which keep those dates. The Chapter III, Section 5
  items (Arts. 40 to 44, 47 and 48, and Art. 49 where it applies) and the
  Chapter IX items (Arts. 72 and 73) now carry 2 August 2026, the general date
  (Art. 113, second paragraph). Each is `review_required`, and its
  `application_date_note`, flagged "Literal reading, confirm with counsel",
  names the deferred date that applies if the duty is read as following the
  deferral.
- A system that is an Annex I product and also falls in an Annex III area is
  classified under Art. 6(2) and Annex III, so its Sections 1 to 3 items take
  2 December 2027 (point (c)(i)) instead of 2 August 2028.
- Art. 49(1) registration, as an obligation and a graph item, covers only
  Annex III systems other than point 2 (and where the Annex III point is not
  settled); 0.2.1 listed it for every high-risk provider. A point 2 system gets
  a `review_required` Art. 49(5) item (registration at national level)
  instead, and a provider of an Annex III system asserting an Art. 6(3)
  derogation condition without profiling gets a `review_required` Art. 49(2)
  item.
- The Art. 6(4) assessment work product (`art-6-4-assessment`) draws on the
  Art. 49(2) graph items instead of the Art. 49 item: under Art. 6(4), a
  provider relying on Art. 6(3) registers under Art. 49(2).
- The binding timeline is sorted by date and cites Art. 113 by paragraph and
  point ("Art. 113, third paragraph, point (a) AIA" instead of
  "Art. 113(a) AIA"). The 2 December 2027 and 2 August 2028 entries name
  Chapter III, Sections 1, 2 and 3 (except Art. 6(5)) instead of "the
  relevant" high-risk provisions, and the general-date entry names the
  contested Section 5 and Chapter IX reading. The binding sources record
  `retrieved_on` 2026-10-18 instead of 2026-08-26.
- The proof contract (`contracts/eu-ai-act-classifier.proof.v1.json`) records
  `sourceCurrencyDate` 2026-10-18 instead of 2026-08-26.

#### Added

- A binding timeline entry dated 2 December 2026 under Art. 113, third
  paragraph, point (a) AIA, as replaced by Art. 1, point (40) of Regulation
  (EU) 2026/1744: Art. 5(1), first subparagraph, points (ba) and (bb), and
  Art. 5(1a) and (1b) apply from that date, not from 2 February 2025. The
  2 February 2025 entry for Chapters I and II names the exception.
- Binding timeline entries for Arts. 102 to 110 (27 July 2026, point (d)),
  Art. 50(2) for generative systems placed on the market before 2 August 2026
  (2 December 2026, Art. 111(4)), general-purpose AI models placed on the
  market before 2 August 2025 (2 August 2027, Art. 111(3)) and Chapter III,
  Section 4, Chapter VII, Chapter XII (except Art. 101) and Art. 78
  (2 August 2025, point (b)).
- Art. 111(3) and (4) on the graph: the GPAI items take 2 August 2027 where
  the model was placed on the market before 2 August 2025 (#30 adds the
  model's own date, below), and the Art. 50(2) item takes 2 December 2026
  where `placing_on_market_date` precedes 2 August 2026, each with a note.
- `application_date_note` on obligation graph items, also in the report JSON
  Schema.
- The text report and the review dossier print an item's
  `application_date_note` on the line under the graph item, and the draft work
  products add it to the item's line, so text output and goldens made with
  0.2.1 differ.

#### Fixed

- `placing_on_market_date` and `putting_into_service_date` must be ISO dates
  (YYYY-MM-DD). 0.2.1 accepted any string, such as "March 2026", which the
  Art. 111 checks cannot compare with a cut-off date.
- The example inventory (`eu-ai-act-local-api inventory`) warns about an
  example profile that fails validation, such as one with a non-ISO date,
  naming the file and the invalid fields. 0.2.1 dropped such a profile
  silently.

### Digital Omnibus follow-ups to #26 (#30)

The entries below follow up the Regulation (EU) 2026/1744 dating work (#26),
checked against the consolidated AI Act of 27 July 2026 and Regulation (EU)
2026/1744. Items whose dating or scope is contested carry
"Literal reading, confirm with counsel".

#### Added

- Art. 111(2) AIA: a high-risk system whose `placing_on_market_date` or
  `putting_into_service_date` precedes its Chapter III date (2 December 2027
  for Annex III, 2 August 2028 for an Annex I product without an Annex III
  area) gets an Art. 111(2) graph item for
  each operator role, as Art. 111(2) applies to "operators". A role listed
  twice gives one item. Only the provider and deployer items carry the second
  sentence of Art. 111(2): with `public_authority_use` they take the necessary
  steps to comply by 2 August 2030 and, unless a significant change is
  asserted, are dated then; with `deployer_public_authority` alone they ask to
  confirm that use. 2 August 2030 is a new entry in the binding timeline.
- Art. 111(2) uses the Chapter III date twice: the system must be placed on
  the market or put into service before it, and a significant change in design
  counts "as from that date". Which date is meant is contested, so every legacy
  result and every Art. 111(2) check without a date, open question included,
  carries "Literal reading, confirm with counsel". An asserted significant
  change is not dated; the flag says that on the date used here it counts only
  if it was made on or after that date. The legacy note on an item dated
  2 August 2026 says that the duty does not bind the unchanged system from that
  date either.
- Art. 6(3) AIA: for an Annex I product (not Section B) also in an Annex III
  area with an asserted derogation, the Art. 111(2) check states that the
  Chapter III date is 2 August 2028 if the derogation is established. Where
  only that date would make the system a legacy system, the statement carries
  "Literal reading, confirm with counsel" (on the general date it is no legacy
  system on either route) and an open question asks to confirm the
  derogation.
- `annex_i_section` (`A` or `B`): a Section B product with no Annex III area
  stays high-risk under Art. 6(1) but gets the Art. 2(2) provisions (Art. 6(1),
  Art. 60a and Arts. 102 to 112) instead of the Chapter III duties, and its
  high-risk draft work products (Annex IV checklist, FRIA, post-market
  monitoring plan and serious-incident register) say that Art. 2(2) does not
  require them.
  Machinery (Regulation (EU) 2023/1230) is now a Section B product. A section
  given without the Art. 6(1) route is reported as unused.
- `AnnexISection` is exported from the package root.
- The local API `schema` payload (`eu-ai-act-local-api schema`) lists the
  Annex I sections as `annex_i_sections`.
- Art. 2(2) lists neither Art. 5 nor Art. 50, so for every Section B product,
  Annex III area or not, the report keeps both as the conservative reading,
  flagged "Literal reading, confirm with counsel": Art. 5 in the finding and an
  open question, Art. 50 in the `TRANSPARENCY.50` finding and on
  `review_required` graph items. A Section B product also in an Annex III area
  keeps the Annex III duties; the Art. 6(1) finding and the `review_required`
  Art. 2(2) item carry "Literal reading, confirm with counsel".
- Art. 49(3) AIA: registration of use by deployers that are, or act on behalf
  of, public authorities or Union institutions, bodies, offices or agencies,
  for Annex III systems other than point 2, as an obligation and a flagged
  graph item. The new `deployer_public_authority` field records the deployer's
  own status. Where it is unset, the item is inferred for review, with an open
  question, if `public_authority_use` is set or the Annex III point describes
  use by or on behalf of public authorities (points 5(a), 6 and 7). Point 8(a),
  whose alternative dispute resolution limb may be private, and a
  `deployer_public_law_body: true` answer raise the question only.
- Art. 49(5) AIA: a point 2 deployer that is a public authority
  (`deployer_public_authority`) or, with that status unset, of a system
  intended to be used by public authorities gets an item saying that point 2
  systems are registered at national level.
- Art. 26(8) AIA: where the Art. 49(3) item applies, the Art. 26 item adds that
  a public-authority deployer does not use an unregistered system and informs
  the provider or the distributor. It takes the Art. 26 date, as a Chapter III,
  Section 3 duty.
- `gpai_model_placing_on_market_date`: the model's own date for Art. 111(3).
  `placing_on_market_date` stays the AI system's date for Art. 111(2) and (4).
  A model date later than the system date raises an open question.
- Prohibited-practice codes `5.1.ba` and `5.1.bb` (Art. 5(1)(ba) and (bb)),
  with findings that quote the point and say the ban applies from
  2 December 2026, and the example `examples/intimate_imagery_generator.json`.
  The advisory note on the Commission prohibited-practices guidance works out
  from its retrieval date whether the guidance predates the new points.
- A test that keeps the adapter manifest's `sourceCurrencyDate` equal to the
  proof contract's.

#### Changed

- A high-risk profile whose `placing_on_market_date` or
  `putting_into_service_date` precedes its Chapter III date now reports
  disposition `REQUIRES_REVIEW`, so `--strict` exits 1. Where 0.2.1 reported
  `DETERMINED` and exited 0, CI runs that gate such profiles with `--strict`
  will start failing. Answering
  `significant_change_after_application_date` (true or false) removes the open
  question, so `--strict` passes again unless another question is open, but
  the flagged graph items stay `review_required`.
- Every high-risk graph item of such a legacy system carries an Art. 111(2)
  note (the duty attaches only once the design changes significantly, and for
  providers and deployers of a system intended to be used by public
  authorities by 2 August 2030 in any case), flagged
  "Literal reading, confirm with counsel" and set to `review_required`. An
  asserted significant change removes the note.
- Unless a significant change is asserted, the `TRANSPARENCY.50` finding and
  the Art. 50 graph items of such a legacy system are flagged
  "Literal reading, confirm with counsel": on its wording Art. 111(2) would
  apply Art. 50 only after a significant change, and the report keeps the
  Art. 50 dating as the conservative reading. The flagged items are
  `review_required` (`determined` in 0.2.1).
- The Art. 6(1) finding states Art. 6(1c) (a third-party conformity assessment
  required solely for risks other than health and safety does not meet
  Art. 6(1)(b)) and an Annex I section note: the Art. 2(13) delegated acts for
  Section A, or, with no section given, that the product is treated as
  Section A and what Art. 2(2) means for a Section B product.
- The Art. 49(1) and (2) registration items (#26, above) for Annex III
  points 6 and 7, and point 1 where used in law enforcement, migration, asylum
  or border control management, add the Art. 49(4) sentence: the registration
  in the secure non-public section includes only the Annex VIII and Annex IX
  information Art. 49(4) lists, and only the Commission and the Art. 74(8)
  authorities have access to it.
- A deployer of an Annex III point 5(a), 6, 7 or 8(a) system that leaves
  `deployer_public_authority` unset, and a deployer that answers
  `deployer_public_law_body: true` for an Annex III system other than point 2,
  now gets an Art. 49(3) open question (for points 5(a), 6 and 7 with the
  inferred item), so a profile that 0.2.1 reported as `DETERMINED` can become
  `REQUIRES_REVIEW` and fail `--strict`.
- A GPAI profile that gives only `placing_on_market_date` is still dated by it,
  as in #26, but its Chapter V items are now `review_required` and an open
  question asks for the model's own date, so the disposition becomes
  `REQUIRES_REVIEW` and `--strict` exits 1 where 0.2.1 reported `DETERMINED`
  and exited 0.
- The scope transitional status reports the Art. 111 checks the facts touch
  instead of generic wording: the placing-on-market and putting-into-service
  dates against the system's Chapter III date (Art. 111(2), naming the
  Art. 111(1) carve-out for Annex X components), the model date (Art. 111(3))
  and, for a system generating synthetic content, the placing-on-market date
  for Art. 50(2) (Art. 111(4)). A profile that gives only the model date gets
  the Art. 111(3) check.
- `docs/integrations/eu-ai-act-classifier.adapter.v1.json`: `sourceCurrencyDate`
  is 2026-10-18, as in the proof contract.
- `docs/demo.png` is rendered from real CLI output by the new
  `scripts/render_demo.py`; it used to be a copy of the cockpit screenshot.
  `docs/cockpit.png` is a full-page headless capture of the production build,
  with the scroll bars of the scrolling lists visible and reduced to 256
  colours. Both recipes are in `docs/TESTING.md`.

#### Fixed

- JSON Schema: date fields carry the pattern `^[0-9]{4}-[0-9]{2}-[0-9]{2}$`
  next to `format: date`, which many validators skip, so schema validation
  also rejects forms such as "March 2026". The new fields and
  `significant_change_after_application_date` have descriptions; the latter
  names both candidate Chapter III dates.

### Guided intake, label catalog and cockpit styling (#31)

#### Added

- Guided intake in the browser playground: one question per page, an "I don't know" answer that routes to review or pauses the run for counsel, and a check-answers page listing every defaulted value. Questions, order and skip conditions come from `src/eu_ai_act_classifier/intake.py`; the JSON editor remains as a second mode.
- The guided intake also asks the fields the entries above add: the Annex I section on the Art. 6(1) route, the general-purpose AI model's own date, and the deployer's public-authority status (Art. 49(3)) on a high-risk route. "I don't know" pauses the run on the Annex I section and the deployer's status; a blank model date means "not given" (dated by the system's date for review, or noting the Art. 111(3) transition).
- `labels.py`: one display-label catalog for the playground field guide and the cockpit, using the pinpoints and titles in `catalog.py`.
- Competitive research, a feature matrix, a design teardown and an adaptation plan in `docs/research/`, and architecture decision records in `docs/adr/`.

#### Changed

- The cockpit shows catalog labels (for example "Annex III(5)(b): Creditworthiness evaluation and credit scoring") instead of mechanically formatted values.
- The cockpit portfolio (`/workspace`) and self-assessment pages use plain CSS classes instead of Tailwind classes, which were not installed; self-assessment inputs have labels.

#### Unchanged

- Classification rules, citations, application dates, examples and goldens. No new legal claim was added: the article shown under each guided question is one the engine already cites, and `tests/test_intake.py` enforces that.

### Collaboration workspace digest (#33, #36)

#### Fixed

- The cockpit's collaboration workspace no longer reads as stale when the next action comes in a later second: the inventory digest leaves out the `generatedAt` stamps the inventory takes from the clock on every rebuild (#33). `tests/test_collaboration_workspace.py` checks that a saved workspace still loads against the same inventory rebuilt a second later (#33), and `tests/test_local_api.py` runs two collaboration actions through `local_api.main` across a clock tick (#36).
