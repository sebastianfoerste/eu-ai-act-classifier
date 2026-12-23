from __future__ import annotations

import pytest

from eu_ai_act_classifier import (
    AnnexIII,
    Derogation,
    Disposition,
    RiskTier,
    Role,
    SystemProfile,
    classify,
)


def test_annex_iii_is_high_risk() -> None:
    profile = SystemProfile(name="x", annex_iii_area=AnnexIII.CREDITWORTHINESS)
    assert classify(profile).risk_tier is RiskTier.HIGH


def test_annex_i_product_safety_route() -> None:
    profile = SystemProfile(
        name="x", annex_i_safety_component=True, annex_i_third_party_assessment=True
    )
    assert classify(profile).risk_tier is RiskTier.HIGH


def test_profiling_forecloses_derogation() -> None:
    profile = SystemProfile(
        name="x",
        annex_iii_area=AnnexIII.EMPLOYMENT_SELECTION,
        derogation=Derogation(narrow_procedural_task=True, performs_profiling=True),
    )
    report = classify(profile)
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.DETERMINED
    # The profiling rule is the third subparagraph of Art. 6(3) (the first holds the
    # derogation, the second its conditions (a) to (d)).
    (finding,) = [f for f in report.findings if f.rule_id == "HIGHRISK.III.4.a"]
    assert "(Art. 6(3), third subparagraph, AIA)" in finding.detail
    assert "subpara. 2" not in finding.detail


def test_profiling_rule_cites_the_third_subparagraph_of_article_6_3() -> None:
    # Art. 6(3): first subparagraph is the derogation, second lists conditions (a) to (d),
    # third keeps a profiling Annex III system high-risk.
    profile = SystemProfile(
        name="x",
        annex_iii_area=AnnexIII.EMPLOYMENT_SELECTION,
        derogation=Derogation(performs_profiling=True),
    )
    details = [finding.detail for finding in classify(profile).findings]
    assert any("Art. 6(3), third subparagraph, AIA" in detail for detail in details)
    assert not any("subpara. 2" in detail for detail in details)


def test_derogation_triggers_review() -> None:
    profile = SystemProfile(
        name="x",
        annex_iii_area=AnnexIII.EMPLOYMENT_SELECTION,
        derogation=Derogation(narrow_procedural_task=True),
    )
    report = classify(profile)
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.REQUIRES_REVIEW


def test_provider_gets_full_obligation_set() -> None:
    profile = SystemProfile(
        name="x", roles=[Role.PROVIDER], annex_iii_area=AnnexIII.CREDITWORTHINESS
    )
    articles = {ob.article for ob in classify(profile).obligations}
    assert {"Art. 9 AIA", "Art. 11 AIA", "Art. 43 AIA", "Art. 72 AIA"} <= articles


def test_unsure_area_is_conservative_high_and_review() -> None:
    profile = SystemProfile(name="x", annex_iii_area=AnnexIII.UNSURE)
    report = classify(profile)
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.REQUIRES_REVIEW


def test_critical_infrastructure_deployer_has_no_fria_question() -> None:
    profile = SystemProfile(
        name="grid monitor",
        roles=[Role.DEPLOYER],
        annex_iii_area=AnnexIII.CRITICAL_INFRASTRUCTURE,
    )
    report = classify(profile)

    assert "Art. 27 AIA" not in {ob.article for ob in report.obligations}
    assert not any("Art. 27 AIA" in question for question in report.open_questions)


def test_life_health_insurance_deployer_requires_fria() -> None:
    profile = SystemProfile(
        name="insurance pricing",
        roles=[Role.DEPLOYER],
        annex_iii_area=AnnexIII.INSURANCE_LIFE_HEALTH,
    )
    report = classify(profile)

    assert "Art. 27 AIA" in {ob.article for ob in report.obligations}


def test_public_law_deployer_requires_fria() -> None:
    profile = SystemProfile(
        name="public service triage",
        roles=[Role.DEPLOYER],
        annex_iii_area=AnnexIII.ESSENTIAL_PUBLIC_BENEFITS,
        deployer_public_law_body=True,
    )
    report = classify(profile)

    assert "Art. 27 AIA" in {ob.article for ob in report.obligations}


def test_private_public_service_deployer_requires_fria() -> None:
    profile = SystemProfile(
        name="public transport triage",
        roles=[Role.DEPLOYER],
        annex_iii_area=AnnexIII.ESSENTIAL_PUBLIC_BENEFITS,
        deployer_private_public_service=True,
    )
    report = classify(profile)

    assert "Art. 27 AIA" in {ob.article for ob in report.obligations}


def test_credit_and_insurance_labels_are_limited_to_natural_persons() -> None:
    # Annex III(5)(b) and (c) AIA cover natural persons only.
    for area in (AnnexIII.CREDITWORTHINESS, AnnexIII.INSURANCE_LIFE_HEALTH):
        report = classify(SystemProfile(name="x", annex_iii_area=area))
        assert any("natural persons" in finding.title for finding in report.findings)


def test_credit_scoring_without_fraud_purpose_raises_no_fraud_question() -> None:
    report = classify(SystemProfile(name="x", annex_iii_area=AnnexIII.CREDITWORTHINESS))
    assert report.disposition is Disposition.DETERMINED
    assert not any("financial fraud" in question for question in report.open_questions)


def test_asserted_fraud_purpose_on_credit_scoring_stays_high_risk_and_asks() -> None:
    profile = SystemProfile(
        name="x",
        annex_iii_area=AnnexIII.CREDITWORTHINESS,
        used_for_financial_fraud_detection=True,
    )
    report = classify(profile)
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.REQUIRES_REVIEW
    assert any(
        "Annex III(5)(b) AIA excepts AI systems used for the purpose of detecting financial fraud"
        in question
        for question in report.open_questions
    )


def test_unknown_fraud_purpose_on_credit_scoring_asks_even_with_profiling() -> None:
    profile = SystemProfile(
        name="x",
        annex_iii_area=AnnexIII.CREDITWORTHINESS,
        used_for_financial_fraud_detection=None,
        derogation=Derogation(performs_profiling=True),
    )
    report = classify(profile)
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.REQUIRES_REVIEW
    assert any("financial fraud" in question for question in report.open_questions)


def test_fraud_question_is_limited_to_annex_iii_5_b() -> None:
    profile = SystemProfile(
        name="x",
        annex_iii_area=AnnexIII.INSURANCE_LIFE_HEALTH,
        used_for_financial_fraud_detection=True,
    )
    report = classify(profile)
    assert not any("financial fraud" in question for question in report.open_questions)


# Art. 27(1) AIA reaches only "a high-risk AI system referred to in Article 6(2)"
# (sources/oj/32024R1689.en.xhtml, not amended by Regulation (EU) 2026/1744), so a
# system that is high-risk only through Annex I carries no FRIA.
@pytest.mark.parametrize("section", [None, "A"])
@pytest.mark.parametrize(
    "deployer_status", ["deployer_public_law_body", "deployer_private_public_service"]
)
def test_annex_i_only_deployer_gets_no_fria(section: str | None, deployer_status: str) -> None:
    profile = SystemProfile(
        name="machine safety monitor",
        roles=[Role.DEPLOYER],
        annex_i_safety_component=True,
        annex_i_third_party_assessment=True,
        annex_i_section=section,
        **{deployer_status: True},
    )
    report = classify(profile)
    articles = {ob.article for ob in report.obligations}

    assert report.risk_tier is RiskTier.HIGH
    assert "Art. 26 AIA" in articles
    assert "Art. 27 AIA" not in articles
    assert "high-risk.deployer.27" not in {item.obligation_id for item in report.obligation_graph}
    assert not any("Art. 27 AIA" in question for question in report.open_questions)


def test_annex_i_product_in_an_annex_iii_area_keeps_the_fria() -> None:
    profile = SystemProfile(
        name="public benefits triage device",
        roles=[Role.DEPLOYER],
        annex_i_safety_component=True,
        annex_i_third_party_assessment=True,
        annex_iii_area=AnnexIII.ESSENTIAL_PUBLIC_BENEFITS,
        deployer_public_law_body=True,
    )
    report = classify(profile)

    assert "Art. 27 AIA" in {ob.article for ob in report.obligations}
    assert "high-risk.deployer.27" in {item.obligation_id for item in report.obligation_graph}


def test_unsettled_annex_iii_point_flags_the_automatic_fria_of_points_5b_and_5c() -> None:
    # Art. 27(1) AIA: points 5(b) and 5(c) need a FRIA whatever the deployer's status.
    report = classify(
        SystemProfile(
            name="x",
            roles=[Role.DEPLOYER],
            annex_iii_area=AnnexIII.UNSURE,
            deployer_public_law_body=False,
            deployer_private_public_service=False,
        )
    )
    assert "Art. 27 AIA" not in {ob.article for ob in report.obligations}
    (question,) = [q for q in report.open_questions if q.startswith("Art. 27 AIA: the Annex III")]
    assert "5(b) or 5(c)" in question


@pytest.mark.parametrize(
    ("section", "asked"), [("A", True), (None, True), ("B", False)], ids=["A", "unset", "B"]
)
def test_asserted_derogation_on_the_annex_i_route_flags_the_fria(
    section: str | None, asked: bool
) -> None:
    profile = SystemProfile(
        name="x",
        roles=[Role.DEPLOYER],
        annex_i_safety_component=True,
        annex_i_third_party_assessment=True,
        annex_i_section=section,
        annex_iii_area=AnnexIII.CREDITWORTHINESS,
        derogation={"narrow_procedural_task": True},
    )
    report = classify(profile)
    flagged = [q for q in report.open_questions if "Art. 6(2) route" in q]
    assert bool(flagged) is asked
    if asked:
        assert "Art. 27 AIA" in {ob.article for ob in report.obligations}
        assert report.disposition.value == "requires_review"


def test_no_fria_route_question_without_a_derogation_or_an_annex_i_route() -> None:
    for facts in (
        {"annex_iii_area": AnnexIII.CREDITWORTHINESS},
        {
            "annex_iii_area": AnnexIII.CREDITWORTHINESS,
            "derogation": {"narrow_procedural_task": True},
        },
    ):
        report = classify(SystemProfile(name="x", roles=[Role.DEPLOYER], **facts))
        assert not [q for q in report.open_questions if "Art. 6(2) route" in q], facts


def test_unsettled_point_with_a_fria_already_required_raises_no_point_question() -> None:
    # A public-law deployer already needs the FRIA on any Art. 6(2) point but point 2, so
    # the 5(b)/(c) question would add nothing.
    report = classify(
        SystemProfile(
            name="x",
            roles=[Role.DEPLOYER],
            annex_iii_area=AnnexIII.UNSURE,
            deployer_public_law_body=True,
        )
    )
    assert "Art. 27 AIA" in {ob.article for ob in report.obligations}
    assert not [q for q in report.open_questions if q.startswith("Art. 27 AIA: the Annex III")]


def test_unsettled_point_with_a_derogation_on_the_annex_i_route_keeps_the_route_question() -> None:
    report = classify(
        SystemProfile(
            name="x",
            roles=[Role.DEPLOYER],
            annex_i_safety_component=True,
            annex_i_third_party_assessment=True,
            annex_i_section="A",
            annex_iii_area=AnnexIII.UNSURE,
            deployer_public_law_body=True,
            derogation={"narrow_procedural_task": True},
        )
    )
    assert [q for q in report.open_questions if "Art. 6(2) route" in q]


def test_no_route_question_where_no_fria_is_listed() -> None:
    # Annex III point 4(a) with a private deployer needs no FRIA, so there is nothing for
    # an established derogation to remove.
    report = classify(
        SystemProfile(
            name="x",
            roles=[Role.DEPLOYER],
            annex_i_safety_component=True,
            annex_i_third_party_assessment=True,
            annex_i_section="A",
            annex_iii_area=AnnexIII.EMPLOYMENT_SELECTION,
            deployer_public_law_body=False,
            deployer_private_public_service=False,
            derogation={"narrow_procedural_task": True},
        )
    )
    assert "Art. 27 AIA" not in {ob.article for ob in report.obligations}
    assert not [q for q in report.open_questions if "Art. 6(2) route" in q]


# --- Art. 6(1a) to (1c) AIA as facts ------------------------------------------

_READING = "Literal reading of Art. 6(1a)-(1c) AIA; confirm with counsel."
_ART_6_1C_NOTE = (
    "A third-party conformity assessment required solely for risks other than risks to "
    "health and safety, such as radio spectrum or electromagnetic interference, does not "
    "meet Art. 6(1)(b) (Art. 6(1c) AIA)."
)
_ROUTE = {
    "roles": [Role.PROVIDER],
    "annex_i_safety_component": True,
    "annex_i_third_party_assessment": True,
    # A named act, so the section question does not send the report to review.
    "annex_i_legislation": "I.A.11",
}
_OFF_1A = {
    "annex_i_component_non_safety_aspects_only": True,
    "annex_i_failure_endangers_health_safety": False,
}
_OFF_1C = {"annex_i_assessment_solely_non_health_safety": True}


def _facts_report(**facts: object):
    return classify(SystemProfile(name="x", **{**_ROUTE, **facts}))


def _by_rule(report) -> dict:
    findings = {}
    for finding in report.findings:
        assert finding.rule_id not in findings, finding.rule_id
        findings[finding.rule_id] = finding
    return findings


def test_the_route_without_the_new_facts_is_unchanged() -> None:
    report = _facts_report()
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.DETERMINED
    assert list(_by_rule(report)) == ["HIGHRISK.6.1", "HIGHRISK.6.1c", "HIGHRISK.2.13"]
    assert _by_rule(report)["HIGHRISK.6.1c"].detail == _ART_6_1C_NOTE
    assert report.open_questions == []


def test_a_non_safety_component_whose_failure_endangers_nothing_leaves_the_route() -> None:
    report = _facts_report(**_OFF_1A)
    findings = _by_rule(report)
    assert report.risk_tier is RiskTier.MINIMAL
    assert report.disposition is Disposition.DETERMINED
    assert "HIGHRISK.6.1" not in findings
    assert "HIGHRISK.6.1c" not in findings
    assert "HIGHRISK.2.13" not in findings
    finding = findings["HIGHRISK.6.1a"]
    assert finding.citation == "Art. 6(1a) AIA"
    assert finding.citation_verified is True
    assert finding.severity.value == "info"
    assert finding.tier is None
    assert "does not qualify as a safety component" in finding.detail
    assert "the Art. 6(1) route does not apply" in finding.detail
    assert finding.detail.endswith(_READING)
    # The act is reported as not used, with the paragraph that leaves the route.
    assert findings["HIGHRISK.6.1.section_unused"].detail == (
        "annex_i_legislation is I.A.11, but Art. 6(1a) AIA (HIGHRISK.6.1a) takes the system "
        "off the Art. 6(1) route on the facts the profile states, so the Art. 6(1) route and "
        f"the section are not used. {_READING}"
    )
    assert "Art. 6(1a) AIA" not in report.unverified_citations


def test_a_failure_that_endangers_health_and_safety_keeps_the_route() -> None:
    report = _facts_report(
        annex_i_component_non_safety_aspects_only=True,
        annex_i_failure_endangers_health_safety=True,
    )
    findings = _by_rule(report)
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.DETERMINED
    assert list(findings) == ["HIGHRISK.6.1", "HIGHRISK.6.1b", "HIGHRISK.6.1c", "HIGHRISK.2.13"]
    finding = findings["HIGHRISK.6.1b"]
    assert finding.citation == "Art. 6(1b) AIA"
    assert finding.citation_verified is True
    assert "qualifies as a safety component notwithstanding Art. 6(1a)" in finding.detail
    assert finding.detail.endswith(_READING)
    assert findings["HIGHRISK.6.1c"].detail == _ART_6_1C_NOTE


def test_an_unknown_art_6_1b_answer_keeps_the_route_and_goes_to_review() -> None:
    # The default of annex_i_failure_endangers_health_safety is null on purpose: a profile
    # that asserts Art. 6(1a) and leaves Art. 6(1b) unanswered never leaves silently.
    for facts in (
        {"annex_i_component_non_safety_aspects_only": True},
        {
            "annex_i_component_non_safety_aspects_only": True,
            "annex_i_failure_endangers_health_safety": None,
        },
    ):
        report = _facts_report(**facts)
        assert report.risk_tier is RiskTier.HIGH
        assert report.disposition is Disposition.REQUIRES_REVIEW
        assert "HIGHRISK.6.1a" not in _by_rule(report)
        assert "HIGHRISK.6.1b" not in _by_rule(report)
        (question,) = report.open_questions
        assert question.startswith(
            "Art. 6(1b) AIA: annex_i_failure_endangers_health_safety is not answered"
        )
        assert question.endswith(
            "Until it is answered, the report does not apply Art. 6(1a) and keeps the "
            f"Art. 6(1) route (fail closed). {_READING}"
        )


def test_an_unknown_art_6_1a_answer_keeps_the_route_and_goes_to_review() -> None:
    for endangers in (None, True, False):
        report = _facts_report(
            annex_i_component_non_safety_aspects_only=None,
            annex_i_failure_endangers_health_safety=endangers,
        )
        assert report.risk_tier is RiskTier.HIGH
        assert report.disposition is Disposition.REQUIRES_REVIEW
        assert "HIGHRISK.6.1" in _by_rule(report)
        (question,) = report.open_questions
        assert question.startswith(
            "Art. 6(1a) AIA: annex_i_component_non_safety_aspects_only is not answered"
        )
        assert "not as the Annex I product itself" in question
        assert question.endswith(
            "Until it is answered, the report does not apply Art. 6(1a) and keeps the "
            f"Art. 6(1) route (fail closed). {_READING}"
        )
        # Art. 6(1b) is read only where Art. 6(1a) is answered yes.
        unused = _by_rule(report).get("HIGHRISK.6.1.facts_unused")
        assert (unused is not None) is (endangers is not None)


def test_art_6_1b_is_not_read_without_art_6_1a() -> None:
    for endangers in (True, False):
        report = _facts_report(annex_i_failure_endangers_health_safety=endangers)
        findings = _by_rule(report)
        assert report.risk_tier is RiskTier.HIGH
        assert report.disposition is Disposition.DETERMINED
        assert "HIGHRISK.6.1a" not in findings
        assert "HIGHRISK.6.1b" not in findings
        assert findings["HIGHRISK.6.1.facts_unused"].detail == (
            "annex_i_failure_endangers_health_safety is given, but "
            "annex_i_component_non_safety_aspects_only is not true, so Art. 6(1b) AIA is not "
            f"applied. {_READING}"
        )


def test_an_assessment_for_other_risks_only_leaves_the_route() -> None:
    report = _facts_report(**_OFF_1C)
    findings = _by_rule(report)
    assert report.risk_tier is RiskTier.MINIMAL
    assert report.disposition is Disposition.DETERMINED
    assert "HIGHRISK.6.1" not in findings
    assert "HIGHRISK.2.13" not in findings
    finding = findings["HIGHRISK.6.1c"]
    assert finding.citation == "Art. 6(1c) AIA"
    assert finding.citation_verified is True
    assert finding.detail != _ART_6_1C_NOTE
    assert finding.detail == (
        "The profile states that the third-party conformity assessment is required solely "
        "due to risks other than risks to health and safety "
        "(annex_i_assessment_solely_non_health_safety). Under Art. 6(1c) AIA such a product "
        "is not considered as fulfilling the condition in Art. 6(1)(b), so the Art. 6(1) "
        f"route does not apply. {_READING}"
    )
    assert "Art. 6(1c) AIA (HIGHRISK.6.1c) takes the system" in (
        findings["HIGHRISK.6.1.section_unused"].detail
    )
    assert findings["HIGHRISK.6.1.section_unused"].detail.endswith(_READING)


def test_an_unknown_art_6_1c_answer_keeps_the_route_and_goes_to_review() -> None:
    report = _facts_report(annex_i_assessment_solely_non_health_safety=None)
    findings = _by_rule(report)
    assert report.risk_tier is RiskTier.HIGH
    assert report.disposition is Disposition.REQUIRES_REVIEW
    assert findings["HIGHRISK.6.1c"].detail == _ART_6_1C_NOTE
    (question,) = report.open_questions
    assert question.startswith(
        "Art. 6(1c) AIA: annex_i_assessment_solely_non_health_safety is not answered"
    )
    assert question.endswith(
        "Until it is answered, the report does not apply Art. 6(1c) and keeps the Art. 6(1) "
        f"route (fail closed). {_READING}"
    )


def test_both_paragraphs_can_leave_the_route_together() -> None:
    report = _facts_report(**_OFF_1A, **_OFF_1C)
    findings = _by_rule(report)
    assert report.risk_tier is RiskTier.MINIMAL
    assert list(findings) == ["HIGHRISK.6.1a", "HIGHRISK.6.1c", "HIGHRISK.6.1.section_unused"]
    assert "Art. 6(1a) AIA (HIGHRISK.6.1a) and Art. 6(1c) AIA (HIGHRISK.6.1c) take the" in (
        findings["HIGHRISK.6.1.section_unused"].detail
    )
    # Art. 6(1a) takes the system out of the Annex I legislation, so the section is unused.
    assert "the Art. 6(1) route and the section are not used" in (
        findings["HIGHRISK.6.1.section_unused"].detail
    )


def test_an_unknown_fact_off_the_route_names_the_other_ground() -> None:
    # Off the route on one paragraph, an unknown answer to another still goes to review,
    # as the intake asks every one of them where both Art. 6(1) facts are true.
    left = "it leaves the Art. 6(1) route on the other ground its findings state. " + _READING
    report = _facts_report(annex_i_component_non_safety_aspects_only=None, **_OFF_1C)
    assert report.risk_tier is RiskTier.MINIMAL
    assert report.disposition is Disposition.REQUIRES_REVIEW
    (question,) = report.open_questions
    assert question.endswith(f"does not apply Art. 6(1a); {left}")
    report = _facts_report(annex_i_assessment_solely_non_health_safety=None, **_OFF_1A)
    assert report.disposition is Disposition.REQUIRES_REVIEW
    (question,) = report.open_questions
    assert question.endswith(f"does not apply Art. 6(1c); {left}")
    report = _facts_report(annex_i_component_non_safety_aspects_only=True, **_OFF_1C)
    (question,) = report.open_questions
    assert question.startswith("Art. 6(1b) AIA") and question.endswith(left)
    # Art. 6(1b) answered yes off the route on Art. 6(1c): both findings stand.
    report = _facts_report(
        annex_i_component_non_safety_aspects_only=True,
        annex_i_failure_endangers_health_safety=True,
        **_OFF_1C,
    )
    assert list(_by_rule(report))[:2] == ["HIGHRISK.6.1b", "HIGHRISK.6.1c"]
    assert report.risk_tier is RiskTier.MINIMAL


@pytest.mark.parametrize("off", [_OFF_1A, _OFF_1C], ids=["6(1a)", "6(1c)"])
@pytest.mark.parametrize("area", [AnnexIII.EMPLOYMENT_SELECTION, AnnexIII.CREDITWORTHINESS])
def test_off_the_annex_i_route_the_annex_iii_route_applies_as_usual(
    off: dict, area: AnnexIII
) -> None:
    roles = [Role.PROVIDER, Role.DEPLOYER]
    plain = classify(SystemProfile(name="x", roles=roles, annex_iii_area=area))
    report = _facts_report(roles=roles, annex_iii_area=area, **off)
    assert report.risk_tier is plain.risk_tier is RiskTier.HIGH
    assert report.disposition is plain.disposition
    assert report.open_questions == plain.open_questions
    annex_iii = [f for f in report.findings if f.rule_id.startswith("HIGHRISK.III")]
    assert annex_iii == [f for f in plain.findings if f.rule_id.startswith("HIGHRISK.III")]
    assert "HIGHRISK.6.1" not in _by_rule(report)
    # Point 4(a) and 5(b) take the Art. 43(2) internal control route. Art. 6(1a) takes the
    # system out of the Annex I legislation for Art. 43(3) too, so the graph is the plain
    # Annex III graph; Art. 6(1c) leaves the product covered by that legislation.
    if off is _OFF_1A:
        assert report.obligation_graph == plain.obligation_graph
    else:
        # As for an Annex I product off the route for want of a third-party assessment:
        # the Art. 44 item stays for review instead of the Art. 43(2) route.
        product = classify(
            SystemProfile(name="x", roles=roles, annex_iii_area=area, annex_i_safety_component=True)
        )
        assert report.obligation_graph == product.obligation_graph
        assert "high-risk.provider.43.2" in [i.obligation_id for i in plain.obligation_graph]
        assert "high-risk.provider.43.2" not in [i.obligation_id for i in report.obligation_graph]


def test_art_6_1a_takes_the_system_out_of_the_art_43_3_coverage() -> None:
    # An Annex III, point 1 system on an Annex I, Section A product follows that act's
    # procedure (Art. 43(3)); one that Art. 6(1a) takes out gets the Art. 43(1) choice.
    # Off the route under Art. 6(1c) the section is not used, so the choice stays on the
    # condition that the product is not under Section A legislation (fail closed).
    def art_43(report) -> str:
        (item,) = [i for i in report.obligation_graph if i.article == "Art. 43 AIA"]
        return item.requirement

    area = AnnexIII.BIOMETRICS_REMOTE_ID
    plain = classify(SystemProfile(name="x", roles=[Role.PROVIDER], annex_iii_area=area))
    covered = _facts_report(annex_iii_area=area)
    assert "(Art. 43(1) AIA)" in art_43(plain)
    assert "(Art. 43(1) AIA)" not in art_43(covered)
    assert art_43(_facts_report(annex_iii_area=area, **_OFF_1A)) == art_43(plain)
    off_1c = art_43(_facts_report(annex_iii_area=area, **_OFF_1C))
    assert off_1c.startswith("Complete the applicable conformity assessment. If the product")
    assert "If the product is not covered by Annex I, Section A legislation" in off_1c
    assert "(Art. 43(1) AIA)" in off_1c
    # The Art. 43(3) procedure: stated for the Section A product, on a condition off the
    # route under Art. 6(1c), not at all once Art. 6(1a) takes the system out.
    section_a = "For a product covered by Annex I, Section A legislation, the provider follows"
    assert section_a in art_43(covered)
    off_route = "If the product is covered by Annex I, Section A legislation (off the Art. 6(1)"
    assert off_route in off_1c
    assert off_1c.endswith(
        f"(Art. 43(3) AIA). Literal reading of Art. 43(3) AIA; confirm with counsel. {_READING}"
    )
    assert "Art. 43(3)" not in art_43(plain)


def test_off_the_route_no_section_b_question_and_no_fria_route_question() -> None:
    # section_b_product and the Art. 27 route question follow annex_i_route.
    base = {
        "roles": [Role.PROVIDER, Role.DEPLOYER],
        "annex_iii_area": AnnexIII.CREDITWORTHINESS,
        "derogation": Derogation(narrow_procedural_task=True),
    }
    on_b = _facts_report(**base, annex_i_legislation="I.B.21")
    assert any("Art. 2(2)" in q for q in on_b.open_questions)
    off_b = _facts_report(**base, annex_i_legislation="I.B.21", **_OFF_1A)
    assert not any("Art. 2(2)" in q for q in off_b.open_questions)
    on_a = _facts_report(**base)
    assert any(q.startswith("Art. 27 AIA: the fundamental rights") for q in on_a.open_questions)
    for off in (_OFF_1A, _OFF_1C):
        report = _facts_report(**base, **off)
        assert not any(q.startswith("Art. 27 AIA: the fundamental") for q in report.open_questions)


def test_the_new_facts_are_not_read_without_both_art_6_1_facts() -> None:
    facts = {
        "annex_i_component_non_safety_aspects_only": None,
        "annex_i_failure_endangers_health_safety": False,
        "annex_i_assessment_solely_non_health_safety": None,
    }
    for safety, third_party in ((True, False), (False, True), (False, False)):
        report = classify(
            SystemProfile(
                name="x",
                annex_i_safety_component=safety,
                annex_i_third_party_assessment=third_party,
                annex_iii_area=AnnexIII.EMPLOYMENT_SELECTION,
                **facts,
            )
        )
        assert report.risk_tier is RiskTier.HIGH
        assert report.disposition is Disposition.DETERMINED
        assert report.open_questions == []
        (unused,) = [f for f in report.findings if f.rule_id == "HIGHRISK.6.1.facts_unused"]
        assert unused.detail == (
            "annex_i_assessment_solely_non_health_safety and "
            "annex_i_component_non_safety_aspects_only and "
            "annex_i_failure_endangers_health_safety are given, but the profile does not "
            "assert both an Annex I product or safety component and a third-party conformity "
            f"assessment, so Art. 6(1a) to (1c) AIA are not applied. {_READING}"
        )
    # One value alone, and the defaults report nothing.
    report = classify(SystemProfile(name="x", annex_i_assessment_solely_non_health_safety=True))
    (unused,) = [f for f in report.findings if f.rule_id == "HIGHRISK.6.1.facts_unused"]
    assert unused.detail.startswith("annex_i_assessment_solely_non_health_safety is given")
    plain = classify(SystemProfile(name="x"))
    assert not any(f.rule_id == "HIGHRISK.6.1.facts_unused" for f in plain.findings)
