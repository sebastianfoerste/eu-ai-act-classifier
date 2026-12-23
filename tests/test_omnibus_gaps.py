"""What the classifier states from Art. 1, points (4), (6), (9), (12), (13), (18) and (19)
of Regulation (EU) 2026/1744 (docs/omnibus-coverage.md).

Each text keeps the Official Journal's words where it quotes them: every fragment listed
here must occur both in the classifier's text and in the pinned Official Journal snapshot.
These statements change wording only, never a tier or a disposition (VERIFIED rows of
23 December 2026 in docs/REGULATORY_CLAIM_LEDGER.md).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from eu_ai_act_classifier import SystemProfile, classify
from eu_ai_act_classifier.artifacts import render_artifact
from eu_ai_act_classifier.catalog import (
    ART_10_REQUIREMENT,
    ART_27_DPIA_NOTE,
    ART_27_TEMPLATE_NOTE,
)
from eu_ai_act_classifier.intake import intake_definition
from eu_ai_act_classifier.models import (
    SAFETY_COMPONENT_DEFINITION,
    AnnexIII,
    Disposition,
    ReviewStatus,
    RiskTier,
    Role,
)
from eu_ai_act_classifier.obligation_graph import (
    _ART_25_REQUIREMENT,
    _ART_42_3_REQUIREMENT,
    _ART_43_3_OFF_ROUTE,
    _ART_43_3_READING,
    _ART_43_3_SECTION_A,
    GRAPH_ONLY_ITEMS,
)

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_compare = _load("compare_sources", ROOT / "scripts" / "compare_sources.py")
OJ = _compare.body_text((ROOT / "sources" / "oj" / "32026R1744.en.xhtml").read_bytes())

# Fragments each text quotes word for word from the amending regulation.
VERBATIM = {
    "Art. 3(14)": (
        SAFETY_COMPONENT_DEFINITION,
        [
            "a component of a product or of an AI system which fulfils a safety function for "
            "that product or AI system, or the failure or malfunctioning of which endangers the "
            "health and safety of persons or property",
            "a component fulfils a safety function where its intended purpose is to prevent or "
            "mitigate risks to health and safety of persons or property",
        ],
    ),
    "Art. 4a(1), Art. 10(1) and (6)": (
        ART_10_REQUIREMENT,
        [
            "techniques involving the training of AI models with data",
            "training, validation and testing data sets that meet the quality criteria",
            "whenever such data sets are used",
            "not using techniques involving the training of AI models",
            "apply only to the testing data sets",
            "points (f) and (g)",
            "may exceptionally process special categories of personal data, subject to "
            "appropriate safeguards",
        ],
    ),
    "Art. 25(2) and (4)": (
        _ART_25_REQUIREMENT,
        [
            "considered to be a provider of that specific AI system",
            "closely cooperate",
            "the reasonably expected technical access and other assistance",
            "technical documentation sufficient to assess compliance with the requirements "
            "laid down in",
            "known limitations and failure modes",
            "targeted technical access, including for testing and validation",
            "has clearly specified that its AI system is not to be changed into a high-risk AI "
            "system",
            "third party that supplies an AI system, AI model, tools, services, components",
            "by written agreement",
            "the necessary information, capabilities, technical access and other assistance "
            "based on the generally acknowledged state of the art",
            "other than general-purpose AI models",
            "under a free and open-source licence",
        ],
    ),
    "Art. 27(4)": (
        ART_27_DPIA_NOTE,
        [
            "35 of Regulation (EU) 2016/679",
            "27 of Directive (EU) 2016/680",
            "include cross-references to the relevant sections of that",
            "in the fundamental rights impact assessment",
        ],
    ),
    "Art. 27(5)": (
        ART_27_TEMPLATE_NOTE,
        ["questionnaire", "including through an automated tool", "in a simplified manner"],
    ),
    "Art. 42(3)": (
        _ART_42_3_REQUIREMENT,
        [
            "within the scope of Regulation (EU) 2024/2847",
            "12(1) of that Regulation",
            "deemed to comply with the cybersecurity requirements",
        ],
    ),
    "Art. 43(3)": (
        _ART_43_3_SECTION_A,
        [
            "conformity assessment procedure",
            "part of that assessment",
            "quality management system",
            "the fifth paragraph of point 4.6 and point 5",
            "an option to rely on a conformity assessment that does not involve a third",
            "may use that option only if it has also applied harmonised standards or, where "
            "applicable, common specifications referred to in",
            "covering all requirements",
            "does not affect the choice of",
            "involving third-party conformity assessment only because the product includes a "
            "high-risk AI system as a safety component",
        ],
    ),
    "Art. 43(3), off the Art. 6(1) route": (
        _ART_43_3_OFF_ROUTE,
        [
            "conformity assessment procedure",
            "part of that assessment",
            "the fifth paragraph of point 4.6 and point 5",
            "may use that option only if it has also applied harmonised standards or, where "
            "applicable, common specifications referred to in",
            "involving third-party conformity assessment only because the product includes a "
            "high-risk AI system as a safety component",
        ],
    ),
}


@pytest.mark.parametrize("provision", VERBATIM)
def test_each_text_quotes_the_official_journal_words(provision: str) -> None:
    text, fragments = VERBATIM[provision]
    for fragment in fragments:
        assert fragment in text, (provision, fragment)
        assert fragment in OJ, (provision, fragment)


def _report(**facts: object):
    return classify(SystemProfile(name="x", **facts))


def _item(report, obligation_id: str):
    items = [item for item in report.obligation_graph if item.obligation_id == obligation_id]
    assert len(items) <= 1
    return items[0] if items else None


ROUTE = {"annex_i_safety_component": True, "annex_i_third_party_assessment": True}


def test_safety_component_definition_is_stated_and_not_applied() -> None:
    field = SystemProfile.model_fields["annex_i_safety_component"]
    assert SAFETY_COMPONENT_DEFINITION in field.description
    assert field.default is False
    questions = intake_definition()["questions"]
    (question,) = [q for q in questions if q["id"] == "annex_i_safety_component"]
    assert question["hint"].startswith(SAFETY_COMPONENT_DEFINITION)
    guide = json.loads((ROOT / "docs" / "playground" / "fields.json").read_text("utf-8"))
    entries = [f for group in guide["groups"] for f in group["fields"]]
    (entry,) = [f for f in entries if f["name"] == "annex_i_safety_component"]
    assert SAFETY_COMPONENT_DEFINITION in entry["hint"]
    # On the route the Art. 6(1) finding states the definition; the tier is unchanged.
    report = _report(roles=[Role.PROVIDER], annex_i_section="A", **ROUTE)
    (finding,) = [f for f in report.findings if f.rule_id == "HIGHRISK.6.1"]
    assert SAFETY_COMPONENT_DEFINITION in finding.detail
    assert "does not apply the definition" in finding.detail
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.DETERMINED
    # Off the route no finding states it.
    off = _report(annex_i_safety_component=True)
    assert not any(SAFETY_COMPONENT_DEFINITION in f.detail for f in off.findings)


def test_art_10_item_names_art_4a_and_not_the_deleted_paragraph() -> None:
    report = _report(roles=[Role.PROVIDER], annex_iii_area=AnnexIII.CREDITWORTHINESS)
    item = _item(report, "high-risk.provider.10")
    assert item.requirement == ART_10_REQUIREMENT
    assert "Art. 4a(1) AIA" in item.requirement
    assert "Art. 10(6) AIA" in item.requirement
    assert "10(5)" not in item.requirement
    (listed,) = [ob for ob in report.obligations if ob.article == "Art. 10 AIA"]
    assert listed.requirement == ART_10_REQUIREMENT


def test_art_25_item_states_cooperation_and_written_agreement() -> None:
    report = _report(
        roles=[Role.PROVIDER],
        annex_iii_area=AnnexIII.CREDITWORTHINESS,
        substantially_modifies_system=True,
    )
    item = _item(report, "high-risk.value-chain.25")
    assert item.requirement == _ART_25_REQUIREMENT
    assert item.requirement.startswith("Assess whether a name or trademark")
    for pinpoint in ("(Art. 25(1))", "(Art. 25(2) AIA)", "(Art. 25(4), first subparagraph, AIA)"):
        assert pinpoint in item.requirement
    assert "99(4)" not in item.requirement
    plain = _report(roles=[Role.PROVIDER], annex_iii_area=AnnexIII.CREDITWORTHINESS)
    assert _item(plain, "high-risk.value-chain.25") is None


def test_art_27_item_and_fria_draft_state_the_dpia_cross_references() -> None:
    report = _report(
        roles=[Role.DEPLOYER],
        annex_iii_area=AnnexIII.CREDITWORTHINESS,
    )
    item = _item(report, "high-risk.deployer.27")
    assert item.requirement == (
        "Perform and maintain a fundamental rights impact assessment before first use. "
        f"{ART_27_DPIA_NOTE} {ART_27_TEMPLATE_NOTE}"
    )
    # The draft's checklist states both, apart from the item it quotes.
    fria = render_artifact("fria", report)
    assert f"- Record whether a DPIA covers any overlapping obligation. {ART_27_DPIA_NOTE}" in fria
    assert (
        "- Record whether the AI Office questionnaire template is available. "
        f"{ART_27_TEMPLATE_NOTE}"
    ) in fria


@pytest.mark.parametrize(
    "facts",
    [
        {"annex_iii_area": AnnexIII.CREDITWORTHINESS},
        {**ROUTE, "annex_i_section": "A"},
        {**ROUTE, "annex_i_section": "B", "annex_iii_area": AnnexIII.CREDITWORTHINESS},
    ],
    ids=["annex-iii", "section-a", "section-b-in-annex-iii"],
)
def test_art_42_3_is_a_review_task_in_every_high_risk_provider_graph(facts: dict) -> None:
    report = _report(roles=[Role.PROVIDER, Role.DEPLOYER], **facts)
    item = _item(report, "high-risk.provider.42.3")
    assert item.article == "Art. 42(3) AIA"
    assert item.actor is Role.PROVIDER
    assert item.requirement == _ART_42_3_REQUIREMENT
    assert item.review_status is ReviewStatus.REVIEW_REQUIRED
    assert item.application_date_note.startswith("Literal reading, confirm with counsel")
    assert "high-risk.provider.42.3" in GRAPH_ONLY_ITEMS
    assert "Art. 42(3) AIA" not in [ob.article for ob in report.obligations]
    # Directly after the Art. 42 item.
    ids = [i.obligation_id for i in report.obligation_graph]
    assert ids[ids.index("high-risk.provider.42") + 1] == "high-risk.provider.42.3"


@pytest.mark.parametrize(
    "facts",
    [
        {"roles": [Role.DEPLOYER], "annex_iii_area": AnnexIII.CREDITWORTHINESS},
        {"roles": [Role.PROVIDER], **ROUTE, "annex_i_section": "B"},
        {"roles": [Role.PROVIDER]},
    ],
    ids=["deployer-only", "section-b-only", "minimal"],
)
def test_no_art_42_3_item_without_a_chapter_iii_provider_graph(facts: dict) -> None:
    assert _item(_report(**facts), "high-risk.provider.42.3") is None


def _art_43(**facts: object) -> str:
    report = _report(roles=[Role.PROVIDER], **facts)
    return _item(report, "high-risk.provider.43").requirement


SECTION_A = f"For a product covered by Annex I, Section A legislation, {_ART_43_3_SECTION_A}"


def test_art_43_item_states_the_section_a_procedure_on_the_route() -> None:
    assert _art_43(annex_i_section="A", **ROUTE) == (
        f"Complete the applicable conformity assessment. {SECTION_A}"
    )
    # A Section A act decides the section like annex_i_section A.
    assert _art_43(annex_i_legislation="I.A.11", **ROUTE).endswith(SECTION_A)
    # Annex III, point 1 on a Section A product: the procedure, without the Art. 43(1) choice.
    point_1 = _art_43(annex_i_section="A", annex_iii_area=AnnexIII.BIOMETRICS_REMOTE_ID, **ROUTE)
    assert point_1.endswith(SECTION_A)
    assert "Art. 43(1)" not in point_1


def test_art_43_item_states_the_procedure_on_a_condition_where_the_section_is_open() -> None:
    unknown = _art_43(**ROUTE)
    assert unknown == (
        "Complete the applicable conformity assessment. If the product is covered by Annex I, "
        f"Section A legislation (the Annex I legislation is not named), {_ART_43_3_SECTION_A} "
        f"{_ART_43_3_READING}"
    )
    # Off the route the section is not used: for want of a third-party assessment, and
    # under Art. 6(1c), where the last-subparagraph logic of #102 stays as it was. The
    # engine has not classified the system under Art. 6(1), so the Art. 6(1)
    # classification sentence is left out.
    no_assessment = _art_43(
        annex_i_safety_component=True,
        annex_i_section="A",
        annex_iii_area=AnnexIII.CREDITWORTHINESS,
    )
    assert no_assessment == (
        "Complete the applicable conformity assessment. If the product is covered by Annex I, "
        "Section A legislation (off the Art. 6(1) route the section is not used), "
        f"{_ART_43_3_OFF_ROUTE} {_ART_43_3_READING}"
    )
    assert "under Art. 6(1)" not in no_assessment
    off_1c = _art_43(
        annex_i_assessment_solely_non_health_safety=True,
        annex_iii_area=AnnexIII.CREDITWORTHINESS,
        **ROUTE,
    )
    assert off_1c == no_assessment


@pytest.mark.parametrize(
    "facts",
    [
        {"annex_i_safety_component": True},
        {"annex_i_safety_component": True, "annex_i_legislation": "I.A.11"},
        {"annex_i_safety_component": True, "annex_i_legislation": "I.B.21"},
        {**ROUTE, "annex_i_assessment_solely_non_health_safety": True},
    ],
    ids=["no-assessment", "no-assessment-section-a-act", "no-assessment-section-b-act", "art-6-1c"],
)
def test_art_43_item_states_both_branches_for_point_1_off_the_route(facts: dict) -> None:
    # Off the Art. 6(1) route the section is not used, whatever the reason, so an Annex III,
    # point 1 system gets the Art. 43(1) choice on the condition that the product is not
    # under Section A legislation, and the Art. 43(3) procedure on the condition that it is.
    text = _art_43(annex_iii_area=AnnexIII.BIOMETRICS_REMOTE_ID, **facts)
    assert text.startswith(
        "Complete the applicable conformity assessment. If the product is not covered by "
        "Annex I, Section A legislation (Art. 43(3) AIA; off the Art. 6(1) route the section "
        "is not used), internal control (Annex VI)"
    )
    assert "(Art. 43(1) AIA)" in text
    assert (
        "If the product is covered by Annex I, Section A legislation (off the Art. 6(1) route "
        f"the section is not used), {_ART_43_3_OFF_ROUTE} {_ART_43_3_READING}"
    ) in text


@pytest.mark.parametrize(
    "facts",
    [
        {"annex_iii_area": AnnexIII.CREDITWORTHINESS},
        {**ROUTE, "annex_i_section": "B", "annex_iii_area": AnnexIII.CREDITWORTHINESS},
        {
            **ROUTE,
            "annex_i_component_non_safety_aspects_only": True,
            "annex_i_failure_endangers_health_safety": False,
            "annex_iii_area": AnnexIII.CREDITWORTHINESS,
        },
    ],
    ids=["annex-iii-only", "section-b", "art-6-1a"],
)
def test_art_43_item_has_no_section_a_procedure_where_section_a_is_ruled_out(
    facts: dict,
) -> None:
    assert _art_43(**facts) == "Complete the applicable conformity assessment."
