# Sample Output

This page shows the shape of the output on `main`, run from a clone. The exact
obligation list may grow as the source registry and obligation graph are extended.

Each output block below is real output of the command or example file named before
it, run on this repo. "..." marks lines or text left out. `tests/test_sample_output.py`
checks each output block against the CLI.

## Example Output

Real output of `uv run eu-ai-act-classify examples/social_scoring.json` (excerpt, run on this repo):

```text
EU AI Act classification: CitizenScore
Risk tier: PROHIBITED (Art. 5 AIA)
Disposition: DETERMINED
Scope status: in_scope
Roles: provider

...

Findings:
  [blocker] Art. 5(1)(c) AIA: Social scoring leading to detrimental or unfavourable treatment
      Prohibited practice under Art. 5 AIA. The system may not be placed on the market, put into service, or used.

Obligations:
  - Art. 4 AIA: AI literacy. Take measures to support the development of AI literacy of staff ... Literal reading, confirm with counsel: Art. 4 AIA names no exception for a system this report classifies as prohibited under Art. 5 AIA, so the report keeps the Art. 4 duty. ...
...
Binding application timeline:
  2025-02-02: Chapters I-II, incl. Art. 5 (prohibited practices)
  ...
  2026-08-02: General application for provisions without a later specific date
  ...
  2027-12-02: Regulation (EU) 2026/1744: Chapter III Sections 1-3, Annex III high-risk systems
  2028-08-02: Regulation (EU) 2026/1744: Chapter III Sections 1-3, product-embedded high-risk systems
  2030-08-02: Regulation (EU) 2026/1744: Art. 111(2) AIA, high-risk systems for public authorities

Source manifest:
  - Regulation (EU) 2024/1689: binding_level_1, retrieved 2026-10-18
  ...
```

A high-risk case (`examples/credit_scoring.json`) returns `Risk tier: HIGH-RISK (Art. 6 AIA)`, the finding `Annex III(5)(b) AIA: High-risk: Creditworthiness evaluation and credit scoring of natural persons`, and 22 cited obligations, for example:

```text
...
  - Art. 9 AIA: Risk management system. Establish, document and maintain a continuous risk management system.
  - Art. 10 AIA: Data and data governance. Apply data governance to training, validation and testing data sets. A system that uses techniques involving the training of AI models with data is developed on training, validation and testing data sets that meet the quality criteria in Art. 10(2) to (4) and in Art. 4a(1) AIA whenever such data sets are used (Art. 10(1) AIA); for a system not using techniques involving the training of AI models, those provisions apply only to the testing data sets (Art. 10(6) AIA). To the extent strictly necessary for bias detection and correction under Art. 10(2), points (f) and (g), the provider may exceptionally process special categories of personal data, subject to appropriate safeguards and to all the conditions in Art. 4a(1), points (a) to (f) (Art. 4a(1) AIA).
  - Art. 11 AIA: Technical documentation. Draw up technical documentation (Annex IV) before placing on the market.
  ...
```

When a point is unsettled the disposition becomes `REQUIRES_REVIEW` (see `examples/ambiguous_use_case.json`) and the report says it needs lawyer review before reliance. The full committed sample is in [`examples/classification-packet.md`](../examples/classification-packet.md) and [`examples/classification-packet.json`](../examples/classification-packet.json).

![Actual CLI output of eu-ai-act-classify examples/credit_scoring.json, rendered as an image: CreditSightScore classified HIGH-RISK, disposition DETERMINED, with its 22 obligations, the obligation graph, the binding application timeline and the source manifest](demo.png)

*All 111 lines of `eu-ai-act-classify examples/credit_scoring.json`, hard-wrapped at 120 columns as a terminal of that width shows them, rendered as an image from the real output by [`scripts/render_demo.py`](../scripts/render_demo.py). The same output is committed as text in [`examples/classification-packet.md`](../examples/classification-packet.md).*

This output, the worked examples and the playground reflect `main`, whose changes since the latest release are listed under Unreleased in [`CHANGELOG.md`](../CHANGELOG.md).

## CLI Report

Command:

```bash
eu-ai-act-classify examples/credit_scoring.json --advisory
```

Selected output. The Chapter III, Section 5 and Chapter IX items carry the counsel flag on their 2026-08-02 date, and `--advisory` adds the nonbinding Commission guidance notes under `Advisory overlay`:

```text
EU AI Act classification: CreditSightScore
Risk tier: HIGH-RISK (Art. 6 AIA)
Disposition: DETERMINED
Scope status: in_scope
Roles: provider

Scope and intake:
  AI system: True
  EU nexus: True
  Transitional status: No transitional limitation identified from the submitted facts.

Findings:
  [high] Annex III(5)(b) AIA: High-risk: Creditworthiness evaluation and credit scoring of natural persons
      Annex III high-risk area (Art. 6(2) AIA); no derogation asserted.

...

Documentation to maintain:
  - Art. 11 AIA + Annex IV: Technical documentation. Annex IV technical documentation, kept current.
  - Art. 9 AIA: Risk management file. Documented risk management system and its results.
  - Art. 13 AIA: Instructions for use. Instructions enabling deployer compliance.
  - Art. 17 AIA: QMS documentation. Written quality management system policies and procedures.
  - Art. 47 AIA: EU declaration of conformity. Signed EU declaration of conformity.

Obligation graph:
  - literacy.provider.4: Art. 4 AIA (provider), evidence: AI literacy measures record: training plan, materials and participation by role., review: determined
  - high-risk.provider.9: Art. 9 AIA (provider), evidence: Risk management file., review: determined
  - high-risk.provider.10: Art. 10 AIA (provider), evidence: Data governance record., review: determined
  - high-risk.provider.11: Art. 11 AIA (provider), evidence: Annex IV technical documentation., review: determined
  - high-risk.provider.12: Art. 12 AIA (provider), evidence: Event logging design record., review: determined
  - high-risk.provider.13: Art. 13 AIA (provider), evidence: Instructions for use., review: determined
  - high-risk.provider.14: Art. 14 AIA (provider), evidence: Human oversight design record., review: determined
  - high-risk.provider.15: Art. 15 AIA (provider), evidence: Accuracy, robustness and cybersecurity test record., review: determined
  - high-risk.provider.16: Art. 16 AIA (provider), evidence: Provider compliance responsibility matrix., review: determined
...
  - high-risk.provider.43: Art. 43 AIA (provider), evidence: Conformity assessment file., review: review_required
      Literal reading, confirm with counsel: Art. 113, third paragraph, point (c) AIA defers only Chapter III, Sections 1, 2 and 3, so this Chapter III, Section 5 duty applies from 2026-08-02 (Art. ...
  - high-risk.provider.43.2: Art. 43(2) AIA (provider), evidence: Annex VI internal-control assessment record., review: review_required
      Literal reading, confirm with counsel: Art. 113, third paragraph, point (c) AIA defers only Chapter III, Sections 1, 2 and 3, so this Chapter III, Section 5 duty applies from 2026-08-02 (Art. ...
...
  - high-risk.provider.72: Art. 72 AIA (provider), evidence: Post-market monitoring plan., review: review_required
      Literal reading, confirm with counsel: Art. 113, third paragraph, point (c) AIA defers only Chapter III, Sections 1, 2 and 3, so this Chapter IX duty applies from 2026-08-02 (Art. 113, second paragraph). If it is read as following that deferral, 2027-12-02 applies.
...

Binding application timeline:
  2025-02-02: Chapters I-II, incl. Art. 5 (prohibited practices)
...

Advisory overlay:
  - AI-system-definition guidance: Use the Commission AI-system-definition guidelines to support the scope analysis. This advisory note does not determine legal scope.
    Source: https://digital-strategy.ec.europa.eu/en/library/commission-publishes-guidelines-ai-system-definition-facilitate-first-ai-acts-rules-application
  - Draft high-risk classification guidance: Draft high-risk classification guidance can support the intended-purpose, Annex I, Annex III and Art. 6(3) review.
    Source: https://digital-strategy.ec.europa.eu/en/library/draft-commission-guidelines-classification-high-risk-ai-systems

Source manifest:
  - Regulation (EU) 2024/1689: binding_level_1, retrieved 2026-10-18
  - Regulation (EU) 2026/1744: binding_level_1, retrieved 2026-10-18
  - AI Act Service Desk: nonbinding_guidance, retrieved 2026-06-18
  ...
```

## Systems Already On The Market And Public-Authority Deployers

Command (a synthetic profile on stdin):

```bash
echo '{"name":"Benefits triage","roles":["deployer"],"annex_iii_area":"III.5.a","public_authority_use":true,"putting_into_service_date":"2026-09-01"}' | eu-ai-act-classify -
```

Selected output. The system was put into service between 2 August 2026 and its Chapter III date, so whether Art. 111(2) covers it turns on which date "the date of application of Chapter III" means. The counsel flag says so in the transitional status, on each obligation graph item and in the Art. 111(2) open question, and all three items go to review. The deployer's own status (`deployer_public_authority`) is not given, so the Art. 49(3) item is conditional and an open question asks for it. The Art. 26 item carries the Art. 26(8) check for a deployer that is itself a public authority. With the open questions the disposition is `REQUIRES_REVIEW`:

```text
...
Disposition: REQUIRES_REVIEW
...
  Transitional status: Article 111(2) check: the system was put into service on 2026-09-01, before 2027-12-02, when Chapter III, Sections 1 to 3 apply to this system (Art. 113, third paragraph, point (c)(i) AIA): apart from Art. 5 the Regulation applies to it only if its design changes significantly as from that date; confirm whether it has. As the system is intended to be used by public authorities, its providers and deployers in any case take the necessary steps to comply with the requirements and obligations laid down in this Regulation by 2 August 2030. ... Literal reading, confirm with counsel: ...

...

Obligations:
  - Art. 4 AIA: AI literacy. Take measures to support the development of AI literacy of staff and other persons dealing with the operation and use of the system on the operator's behalf, ... Wording: Art. 4(1) AIA as replaced by Art. 1, point (5) of Regulation (EU) 2026/1744, in force 27 July 2026.
  - Art. 26 AIA: Deployer obligations. Use the system per instructions, assign human oversight to natural persons, monitor operation and keep logs. Where the deployer is itself a public authority or Union institution, body, ...
  - Art. 49(3) AIA: Registration of use by a public-authority deployer. Where the deployer is, or acts on behalf of, a public authority or Union institution, body, office or agency: register as deployer, select the system and register its use in the EU database before putting it into service or using it. Selecting the system presupposes that it is registered there, so do not use a system that is not.
  - Art. 111(2) AIA: System already placed on the market or put into service. Apart from Art. 5, the Regulation applies only if the design changes significantly as from 2027-12-02. Confirm whether it ...

Obligation graph:
  - literacy.deployer.4: Art. 4 AIA (deployer), evidence: AI literacy measures record: training plan, materials and participation by role., review: review_required
      Literal reading, confirm with counsel: Art. 111(2) AIA applies this Regulation to a high-risk system put into service on 2026-09-01, before 2027-12-02, only if its design changes significantly ...
  - high-risk.deployer.26: Art. 26 AIA (deployer), evidence: Deployer operating procedure and monitoring log., review: review_required
      Art. 111(2) AIA: the system was put into service on 2026-09-01, before 2027-12-02. Whatever date this item gives, the duty attaches only once the system's design changes significantly as from 2027-12-02, and by 2 August 2030 in any case, as the system is intended to be used by public authorities. Literal reading, confirm with counsel: this uses 2027-12-02 as the Art. 111(2) AIA cut-off. ...
  - high-risk.deployer.49.3: Art. 49(3) AIA (deployer), evidence: EU database registration-of-use record., review: review_required
      Literal reading, confirm with counsel: Art. 113, third paragraph, point (c) AIA defers only Chapter III, Sections 1, 2 and 3, so this Chapter III, Section 5 duty applies from 2026-08-02 (Art. ...
  - high-risk.deployer.111.2: Art. 111(2) AIA (deployer), evidence: First placing-on-market or putting-into-service record and design-change log., review: review_required
      Literal reading, confirm with counsel: Art. 111(2) AIA refers to "the date of application of Chapter III referred to in Article 113", and Art. 113 gives Chapter III no single date ... As the system is intended to be used by public authorities, its providers and deployers in any case take the necessary steps to comply with the requirements and obligations laid down in this Regulation by 2 August 2030.

Open questions for review:
  ? Art. 49(3) AIA: the system is intended to be used by public authorities, but the deployer's status is not given. ...
...
  ? Art. 111(2) AIA: the system was put into service on 2026-09-01, before 2027-12-02. Confirm whether its design changes significantly as from that date, and the date of any such change (significant_change_after_application_date); ... Literal reading, confirm with counsel: this uses 2027-12-02 as the Art. 111(2) AIA cut-off. ...
...
```

In the JSON report the Art. 111(2) item has `"application_date": "2030-08-02"`, the Art. 26 item `"2027-12-02"` and the Art. 49(3) item `"2026-08-02"`.

## Annex I, Section B Products

Command:

```bash
echo '{"name":"Robot arm controller","annex_i_safety_component":true,"annex_i_third_party_assessment":true,"annex_i_section":"B"}' | eu-ai-act-classify -
```

The system stays high-risk under Art. 6(1), but the Chapter III set is replaced by the Art. 2(2) provisions. The finding says that no Chapter III duty attaches through this route, and the Art. 2(2) item, dated 2028-08-02 by Art. 6(1), goes to review. The Chapter I duty in Art. 4 AIA, which Art. 2(2) does not list either, is kept and flagged like Art. 5 and Art. 50:

```text
...
Risk tier: HIGH-RISK (Art. 6 AIA)
...
Obligations:
  - Art. 4 AIA: AI literacy. Take measures to support the development of AI literacy of staff ... Literal reading, confirm with counsel: for an Annex I, Section B product Art. 2(2) AIA lists only Art. 6(1), Art. 60a and Arts. 102 to 112 (and Arts. 57 to 59 in so far as the sectoral legislation integrates the high-risk requirements), so on its wording Art. 4 does not apply. This report keeps the Art. 4 duty as the conservative reading.
  - Art. 2(2) AIA: Annex I, Section B product: limited application. Only Art. 6(1), Art. 60a and Arts. 102 to 112 AIA apply; Arts. 57, 58 and 59 apply only in so far as the high-risk requirements have been integrated in the sectoral Union harmonisation legislation. The high-risk requirements reach the product only through the sectoral legislation, as far as its delegated or implementing acts integrate them.

Obligation graph:
  - literacy.provider.4: Art. 4 AIA (provider), evidence: AI literacy measures record: training plan, materials and participation by role., review: review_required
      Literal reading, confirm with counsel: for an Annex I, Section B product Art. 2(2) AIA lists only ... so on its wording Art. 4 does not apply. This report keeps the Art. 4 duty as the conservative reading.
  - high-risk.section-b.2.2: Art. 2(2) AIA (provider), evidence: Sectoral legislation mapping for the Annex I, Section B product., review: review_required
      Dated by Art. 6(1), which classifies Annex I products as high-risk from 2028-08-02 (Art. 113, third paragraph, point (c)(ii) AIA). The other listed provisions apply earlier: ...
...
```

## Prohibited Practices From 2 December 2026

`examples/intimate_imagery_generator.json` uses the code `5.1.ba`. The finding gives the date, says there is no transition for systems already on the market and quotes Art. 5(1)(ba) and the operative text of Art. 5(1a) and (1b):

```text
...
Risk tier: PROHIBITED (Art. 5 AIA)
...
Findings:
  [blocker] Art. 5(1)(ba) AIA: Generating or manipulating realistic intimate material of an identifiable person without consent (prohibited from 2 December 2026)
      Prohibited practice under Art. 5 AIA from 2 December 2026 (2026-12-02; Art. 113, third paragraph, point (a) AIA, as replaced by Regulation (EU) 2026/1744), with no transition for systems already on the market: Art. 111(2) is without prejudice to Art. 5. Art. 5(1)(ba) AIA: "the placing on the market, ...". Art. 5(1a): ... Art. 5(1b): ...
...
```

## Artifact Draft

Command:

```bash
eu-ai-act-classify examples/credit_scoring.json --artifact fria --artifacts-dir ./draft-artifacts
```

The generated Markdown draft includes:

1. Draft-only notice.
2. System, risk tier, disposition and scope status.
3. Review status.
4. Checklist.
5. Relevant obligation graph items.
6. Open questions.
7. Source manifest.

## GPAI JSON

Command:

```bash
eu-ai-act-classify examples/foundation_model_systemic.json --json
```

Excerpt:

```json
{
  ...
  "risk_tier": "minimal_risk",
  ...
  "is_gpai": true,
  "gpai_systemic": true,
  ...
  "obligation_graph": [
    {
      "obligation_id": "literacy.provider.4",
      "article": "Art. 4 AIA",
      "actor": "provider",
      ...
      "application_date": "2025-02-02",
      ...
    },
    {
      "obligation_id": "gpai.provider.53.a",
      "article": "Art. 53(1)(a) AIA",
      "actor": "gpai_provider",
      ...
      "evidence_artifact": "GPAI model documentation checklist.",
      ...
      "application_date": "2025-08-02",
      ...
    },
    ...
  ],
  ...
}
```
