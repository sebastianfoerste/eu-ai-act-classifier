"""The SME and SMC simplifications of Regulation (EU) 2026/1744, Art. 1, points (4)(b),
(10), (11) and (26) (docs/omnibus-coverage.md).

``enterprise_size`` is a fact the profile states. With "sme" or "smc" the Art. 11 item,
the Annex IV checklist and the Art. 17 item name the simplification; with "sme" the
Art. 17 item also states the Art. 63(1) simplification as a condition. With "other" or no
size the wording is unchanged, and no value ever changes a tier or a disposition
(VERIFIED rows of 23 December 2026 in docs/REGULATORY_CLAIM_LEDGER.md).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from eu_ai_act_classifier import SystemProfile, classify
from eu_ai_act_classifier.artifacts import render_artifact
from eu_ai_act_classifier.catalog import (
    ART_11_SIMPLIFIED_NOTE,
    ART_17_PROPORTIONATE_NOTE,
    ART_63_1_CONDITION,
    ENTERPRISE_SIZE_STATED,
    enterprise_size_requirement,
)
from eu_ai_act_classifier.intake import QUESTIONS, holds
from eu_ai_act_classifier.models import AnnexIII, EnterpriseSize, Role

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_compare = _load("compare_sources", ROOT / "scripts" / "compare_sources.py")
OJ = _compare.body_text((ROOT / "sources" / "oj" / "32026R1744.en.xhtml").read_bytes())

ART_11_BASE = "Draw up technical documentation (Annex IV) before placing on the market."
ART_17_BASE = "Put in place a quality management system."
SIZES = [None, "other", "sme", "smc"]

# Fragments each text quotes word for word from the amending regulation.
VERBATIM = {
    "Art. 3(14a)": (
        ENTERPRISE_SIZE_STATED[EnterpriseSize.SME],
        [
            "a micro, small or medium-sized enterprise as defined in Article 2 of the Annex to "
            "Recommendation 2003/361/EC",
        ],
    ),
    "Art. 3(14b)": (
        ENTERPRISE_SIZE_STATED[EnterpriseSize.SMC],
        [
            "a small mid-cap enterprise as defined in point (2) of the Annex to "
            "Recommendation (EU) 2025/1099"
        ],
    ),
    "Art. 11(1), second subparagraph": (
        ART_11_SIMPLIFIED_NOTE,
        [
            "SMEs, including start-ups, and SMCs, may provide the elements of the technical "
            "documentation specified in Annex IV in a simplified manner",
            "simplified technical documentation form",
            "accept the form for the purposes of the conformity assessment",
        ],
    ),
    "Art. 17(2)": (
        ART_17_PROPORTIONATE_NOTE,
        [
            "shall be proportionate to the size of the provider\u2019s organisation, in "
            "particular, if the provider is an SME, including a start-up, or an SMC",
            "respect the degree of rigour and the level of protection required to ensure the "
            "compliance of",
        ],
    ),
    "Art. 63(1)": (
        ART_63_1_CONDITION,
        [
            "partner enterprises or linked enterprises within the meaning of Recommendation "
            "2003/361/EC",
            "may comply with certain elements of the quality management system required by",
            "in a simplified manner",
            "guidelines on the elements of the quality management system which may be "
            "complied with in a simplified manner considering the needs of SMEs",
            "without affecting the level of protection or the need for compliance with the "
            "requirements in respect of high-risk AI systems",
        ],
    ),
}


@pytest.mark.parametrize("provision", VERBATIM)
def test_each_text_quotes_the_official_journal_words(provision: str) -> None:
    text, fragments = VERBATIM[provision]
    for fragment in fragments:
        assert fragment in text, (provision, fragment)
        assert fragment in OJ, (provision, fragment)


def test_art_63_1_names_smes_without_partner_or_linked_enterprises_as_a_condition() -> None:
    # Point (26) replaced "Microenterprises" with "SMEs, including start-ups"; the profile
    # cannot establish the partner or linked enterprises, so the text is conditional.
    assert "SMEs, including start-ups, may comply with certain elements" in OJ
    assert ART_63_1_CONDITION.startswith("If the enterprise does not have partner enterprises")
    assert "Microenterprise" not in ART_63_1_CONDITION
    assert ART_63_1_CONDITION.endswith("Literal reading of Art. 63(1) AIA; confirm with counsel.")


def _report(**facts: object):
    return classify(SystemProfile(name="x", **facts))


def _requirement(report, obligation_id: str) -> str | None:
    items = [i for i in report.obligation_graph if i.obligation_id == obligation_id]
    return items[0].requirement if items else None


EXPECTED_11 = {
    None: ART_11_BASE,
    "other": ART_11_BASE,
    "sme": f"{ART_11_BASE} {ENTERPRISE_SIZE_STATED[EnterpriseSize.SME]} {ART_11_SIMPLIFIED_NOTE}",
    "smc": f"{ART_11_BASE} {ENTERPRISE_SIZE_STATED[EnterpriseSize.SMC]} {ART_11_SIMPLIFIED_NOTE}",
}
EXPECTED_17 = {
    None: ART_17_BASE,
    "other": ART_17_BASE,
    "sme": (
        f"{ART_17_BASE} {ENTERPRISE_SIZE_STATED[EnterpriseSize.SME]} "
        f"{ART_17_PROPORTIONATE_NOTE} {ART_63_1_CONDITION}"
    ),
    "smc": (
        f"{ART_17_BASE} {ENTERPRISE_SIZE_STATED[EnterpriseSize.SMC]} {ART_17_PROPORTIONATE_NOTE}"
    ),
}
ROUTE = {"annex_i_safety_component": True, "annex_i_third_party_assessment": True}
PROVIDER_ROUTES = {
    "annex-iii": {"annex_iii_area": AnnexIII.CREDITWORTHINESS},
    "section-a": {**ROUTE, "annex_i_section": "A"},
    "section-b-in-annex-iii": {
        **ROUTE,
        "annex_i_section": "B",
        "annex_iii_area": AnnexIII.EMPLOYMENT_SELECTION,
    },
}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("route", PROVIDER_ROUTES)
def test_art_11_and_art_17_items_state_the_simplification_for_each_size(
    route: str, size: str | None
) -> None:
    report = _report(roles=[Role.PROVIDER], enterprise_size=size, **PROVIDER_ROUTES[route])
    assert _requirement(report, "high-risk.provider.11") == EXPECTED_11[size]
    assert _requirement(report, "high-risk.provider.17") == EXPECTED_17[size]
    # report.obligations lists the same text.
    listed = {ob.article: ob.requirement for ob in report.obligations}
    assert listed["Art. 11 AIA"] == EXPECTED_11[size]
    assert listed["Art. 17 AIA"] == EXPECTED_17[size]
    # No other item changes.
    plain = _report(roles=[Role.PROVIDER], **PROVIDER_ROUTES[route])
    others = [
        (a.obligation_id, a.requirement, b.requirement)
        for a, b in zip(report.obligation_graph, plain.obligation_graph, strict=True)
        if a.obligation_id not in ("high-risk.provider.11", "high-risk.provider.17")
    ]
    assert all(mine == theirs for _, mine, theirs in others)


@pytest.mark.parametrize("size", SIZES)
def test_annex_iv_checklist_names_the_simplified_form_only_for_an_sme_or_smc(
    size: str | None,
) -> None:
    report = _report(
        roles=[Role.PROVIDER], enterprise_size=size, annex_iii_area=AnnexIII.CREDITWORTHINESS
    )
    checklist = render_artifact("annex-iv-checklist", report)
    line = (
        "- Record whether the provider opts to provide the Annex IV elements in a simplified "
        f"manner. {ART_11_SIMPLIFIED_NOTE}"
    )
    assert (line in checklist) is (size in ("sme", "smc"))
    assert ART_11_SIMPLIFIED_NOTE not in checklist.replace(line, "")


@pytest.mark.parametrize(
    "facts",
    [
        {"roles": [Role.DEPLOYER], "annex_iii_area": AnnexIII.CREDITWORTHINESS},
        {"roles": [Role.PROVIDER], **ROUTE, "annex_i_section": "B"},
        {"roles": [Role.PROVIDER]},
        {"roles": [Role.PROVIDER], "prohibited_practices": ["5.1.c"]},
    ],
    ids=["deployer-only", "section-b-only", "minimal", "prohibited"],
)
def test_without_the_provider_items_the_size_changes_nothing(facts: dict) -> None:
    baseline = _report(**facts).model_dump(mode="json")
    for size in ("sme", "smc", "other"):
        assert _report(enterprise_size=size, **facts).model_dump(mode="json") == baseline
        artifact = render_artifact("annex-iv-checklist", _report(enterprise_size=size, **facts))
        assert ART_11_SIMPLIFIED_NOTE not in artifact


def _profiles() -> list[dict]:
    profiles = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((ROOT / "examples").glob("*.json"))
        if path.stem != "classification-packet"
    ]
    profiles += [
        {"name": "x", "roles": ["provider"], **facts} for facts in PROVIDER_ROUTES.values()
    ]
    return profiles


@pytest.mark.parametrize("size", ["sme", "smc", "other"])
def test_no_size_changes_a_tier_a_disposition_or_an_open_question(size: str) -> None:
    for profile in _profiles():
        base = classify(SystemProfile.model_validate(profile))
        sized = classify(SystemProfile.model_validate({**profile, "enterprise_size": size}))
        assert sized.risk_tier is base.risk_tier, profile["name"]
        assert sized.disposition is base.disposition, profile["name"]
        assert sized.open_questions == base.open_questions, profile["name"]
        assert sized.findings == base.findings, profile["name"]
        assert [i.obligation_id for i in sized.obligation_graph] == [
            i.obligation_id for i in base.obligation_graph
        ]
        assert [i.review_status for i in sized.obligation_graph] == [
            i.review_status for i in base.obligation_graph
        ]


def test_the_requirement_helper_leaves_other_articles_alone() -> None:
    for article in (9, 10, 12, 13, 14, 15):
        assert enterprise_size_requirement(article, "x", EnterpriseSize.SME) == "x"
    assert enterprise_size_requirement(11, "x", EnterpriseSize.OTHER) == "x"
    assert enterprise_size_requirement(17, "x", None) == "x"


def test_the_field_states_both_definitions_and_defaults_to_null() -> None:
    field = SystemProfile.model_fields["enterprise_size"]
    assert field.default is None
    for fragment in (
        "a micro, small or medium-sized enterprise as defined in Article 2 of the Annex to "
        "Recommendation 2003/361/EC (Art. 3(14a) AIA)",
        "a small mid-cap enterprise as defined in point (2) of the Annex to Recommendation (EU) "
        "2025/1099 (Art. 3(14b) AIA)",
        "never a tier or a disposition",
    ):
        assert fragment in field.description
    assert {m.value for m in EnterpriseSize} == {"sme", "smc", "other"}


def test_the_intake_asks_a_provider_with_chapter_iii_items_only() -> None:
    (question,) = [q for q in QUESTIONS if q["id"] == "enterprise_size"]
    assert question["wording_only"] is True
    assert question["unknown"] == {"value": None}
    show = question["show_if"]
    base = SystemProfile(name="x").model_dump(mode="json")

    def asked(**facts: object) -> bool:
        return holds(show, {**base, **facts})

    assert asked(annex_iii_area="III.5.b")
    assert asked(annex_i_safety_component=True, annex_i_third_party_assessment=True)
    assert asked(
        annex_i_safety_component=True,
        annex_i_third_party_assessment=True,
        annex_i_legislation="I.B.21",
        annex_iii_area="III.4.a",
    )
    assert not asked(roles=["deployer"], annex_iii_area="III.5.b")
    assert not asked(
        annex_i_safety_component=True,
        annex_i_third_party_assessment=True,
        annex_i_legislation="I.B.21",
    )
    assert not asked()
    assert not asked(annex_iii_area="III.5.b", prohibited_practices=["5.1.c"])
