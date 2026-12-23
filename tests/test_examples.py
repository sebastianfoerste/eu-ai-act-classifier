"""The eval set: every example file must classify as documented.

A rule change that moves any example is caught here. The expectations mirror
`examples/README.md`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from eu_ai_act_classifier import Disposition, RiskTier, SystemProfile, classify, render_report

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

EXPECTATIONS: dict[str, tuple[RiskTier, Disposition]] = {
    "social_scoring.json": (RiskTier.PROHIBITED, Disposition.DETERMINED),
    "emotion_hiring.json": (RiskTier.PROHIBITED, Disposition.DETERMINED),
    "intimate_imagery_generator.json": (RiskTier.PROHIBITED, Disposition.DETERMINED),
    "cv_screening.json": (RiskTier.HIGH, Disposition.DETERMINED),
    "credit_scoring.json": (RiskTier.HIGH, Disposition.DETERMINED),
    "proctoring_education.json": (RiskTier.HIGH, Disposition.DETERMINED),
    "credit_scoring_deployer.json": (RiskTier.HIGH, Disposition.DETERMINED),
    "life_insurer_pricing.json": (RiskTier.HIGH, Disposition.DETERMINED),
    "law_enforcement.json": (RiskTier.HIGH, Disposition.DETERMINED),
    "ambiguous_use_case.json": (RiskTier.HIGH, Disposition.REQUIRES_REVIEW),
    "employment_derogation.json": (RiskTier.HIGH, Disposition.REQUIRES_REVIEW),
    "support_chatbot.json": (RiskTier.LIMITED, Disposition.DETERMINED),
    "deepfake_generator.json": (RiskTier.LIMITED, Disposition.REQUIRES_REVIEW),
    "spam_filter.json": (RiskTier.MINIMAL, Disposition.DETERMINED),
    "foundation_model_systemic.json": (RiskTier.MINIMAL, Disposition.DETERMINED),
    "foundation_model_unknown_compute.json": (RiskTier.MINIMAL, Disposition.REQUIRES_REVIEW),
    "gpai_non_systemic.json": (RiskTier.MINIMAL, Disposition.DETERMINED),
    "gpai_systemic_by_flops.json": (RiskTier.MINIMAL, Disposition.DETERMINED),
    "gpai_systemic_designated.json": (RiskTier.MINIMAL, Disposition.DETERMINED),
}


def _load(filename: str) -> SystemProfile:
    return SystemProfile.model_validate_json((EXAMPLES / filename).read_text(encoding="utf-8"))


@pytest.mark.parametrize(("filename", "expected"), EXPECTATIONS.items())
def test_example_classification(filename: str, expected: tuple[RiskTier, Disposition]) -> None:
    report = classify(_load(filename))
    expected_tier, expected_disposition = expected
    assert report.risk_tier is expected_tier
    assert report.disposition is expected_disposition


def test_every_example_has_an_expectation() -> None:
    on_disk = {p.name for p in EXAMPLES.glob("*.json") if p.name != "classification-packet.json"}
    assert on_disk == set(EXPECTATIONS), "add new example files to EXPECTATIONS"


def test_intimate_imagery_example_uses_the_new_ban() -> None:
    report = classify(_load("intimate_imagery_generator.json"))

    assert [f.rule_id for f in report.findings if f.tier is RiskTier.PROHIBITED] == [
        "PROHIBITED.5.1.ba"
    ]


def test_classification_packet_is_the_current_credit_scoring_output() -> None:
    report = classify(_load("credit_scoring.json"))
    packet = EXAMPLES / "classification-packet"

    assert json.loads(packet.with_suffix(".json").read_text(encoding="utf-8")) == (
        report.model_dump(mode="json")
    ), "regenerate with the commands in docs/TESTING.md"
    assert packet.with_suffix(".md").read_text(encoding="utf-8") == render_report(report) + "\n"


def test_prohibited_lists_only_the_flagged_art_4_duty() -> None:
    # Art. 4 AIA names no exception for a prohibited practice; the duty is kept, flagged.
    report = classify(_load("social_scoring.json"))
    assert [ob.article for ob in report.obligations] == ["Art. 4 AIA"]
    assert "Literal reading, confirm with counsel" in report.obligations[0].requirement
    assert any(f.severity.value == "blocker" for f in report.findings)


def test_credit_deployer_requires_fria() -> None:
    report = classify(_load("credit_scoring_deployer.json"))
    articles = {ob.article for ob in report.obligations}
    assert "Art. 26 AIA" in articles
    assert "Art. 27 AIA" in articles
    assert "Art. 4 AIA" in articles
    # docs/worked-examples/bank-credit-scoring.md states the date of each graph item: the
    # Art. 4 item (Chapter I) first, then the Art. 26 and Art. 27 items (Section 3).
    assert [(item.article, item.application_date) for item in report.obligation_graph] == [
        ("Art. 4 AIA", "2025-02-02"),
        ("Art. 26 AIA", "2027-12-02"),
        ("Art. 27 AIA", "2027-12-02"),
    ]


def test_life_insurer_carries_provider_and_deployer_duties() -> None:
    report = classify(_load("life_insurer_pricing.json"))
    articles = {ob.article for ob in report.obligations}
    assert {"Art. 9 AIA", "Art. 43 AIA", "Art. 26 AIA", "Art. 27 AIA"} <= articles
    graph = {item.article for item in report.obligation_graph}
    assert "Art. 43(2) AIA" in graph
    assert "Art. 44 AIA" not in graph
    # Dates and counts stated in docs/worked-examples/life-insurer-pricing.md: the
    # Section 5 and Chapter IX items, the Art. 42(3) and Art. 43(2) items among them, carry
    # the literal Art. 113 date; the Section 2 and 3 items carry the point (c)(i) date; the
    # two Art. 4 items (provider and deployer) carry the Chapter I date.
    literal = {f"Art. {n} AIA" for n in (40, 41, 42, 43, 47, 48, 49, 72, 73)}
    literal |= {"Art. 42(3) AIA", "Art. 43(2) AIA"}
    for item in report.obligation_graph:
        if item.article == "Art. 4 AIA":
            expected = "2025-02-02"
        else:
            expected = "2026-08-02" if item.article in literal else "2027-12-02"
        assert item.application_date == expected, item.obligation_id
    assert len([ob for ob in report.obligations if ob.applies_to.value == "provider"]) == 22
    assert len([ob for ob in report.obligations if ob.applies_to.value == "deployer"]) == 3
    assert len(report.documentation_required) == 5
    assert len(report.obligation_graph) == 28
    assert (
        sum(item.review_status.value == "review_required" for item in report.obligation_graph) == 14
    )


def test_systemic_gpai_carries_article_55() -> None:
    report = classify(_load("foundation_model_systemic.json"))
    assert report.gpai_systemic is True
    assert any(ob.article.startswith("Art. 55") for ob in report.obligations)


def test_ambiguous_use_case_flags_unverified_citation() -> None:
    report = classify(_load("ambiguous_use_case.json"))
    assert any("Annex III" in c for c in report.unverified_citations)
