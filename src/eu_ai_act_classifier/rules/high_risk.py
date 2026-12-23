"""Gate 2: high-risk classification (Art. 6 + Annex III AIA).

Two routes to high-risk: the Annex I product-safety route (Art. 6(1)) and the
Annex III use-case route (Art. 6(2)). The Annex III route is subject to the
Art. 6(3) derogation, but profiling of natural persons forecloses the
derogation entirely (Art. 6(3), third subparagraph). An asserted-but-unconfirmed
derogation is not silently applied: the system stays high-risk and the call is
handed to review, because Art. 6(3)/(4) require a documented assessment before
a system leaves the high-risk tier.

An Annex I, Section B product that also falls in an Annex III area keeps the Annex III
duties on the conservative reading of Art. 2(2) AIA, and an open question carries the
counsel flag, so the result goes to review.
"""

from __future__ import annotations

from ..catalog import (
    ANNEX_III,
    SECTION_B_ANNEX_III_QUESTION,
    SECTION_B_PROVISIONS,
    section_b_annex_iii_flag,
)
from ..citations import ART_2_13, ART_6_1A, ART_6_1B, ART_6_1C, Citation
from ..models import (
    SAFETY_COMPONENT_DEFINITION,
    AnnexIII,
    AnnexILegislation,
    AnnexISection,
    Finding,
    RiskTier,
    Severity,
)
from ..transitions import (
    ART_6_1A_1C_READING,
    annex_i_asserted,
    annex_i_assessment_other_risks_only,
    annex_i_facts_unused,
    annex_i_not_safety_component,
    annex_i_open_facts,
    annex_i_route,
    annex_i_safety_component_kept,
    annex_i_section_unknown,
    derogation_asserted,
    section_b_product,
)
from .base import GateOutput

# Art. 6(1c) AIA, inserted by Regulation (EU) 2026/1744, Art. 1, point (8). Its own finding,
# whose citation_verified follows ART_6_1C (VERIFIED ledger row, read 11 November 2026).
_ART_6_1C = (
    "A third-party conformity assessment required solely for risks other than risks to "
    "health and safety, such as radio spectrum or electromagnetic interference, does not "
    "meet Art. 6(1)(b) (Art. 6(1c) AIA)."
)
# The same paragraph where the profile states the fact (annex_i_assessment_solely_non_health_
# safety true): the route is left, so the finding says why instead of the general note.
_ART_6_1C_MET = (
    "The profile states that the third-party conformity assessment is required solely due "
    "to risks other than risks to health and safety (annex_i_assessment_solely_non_health_"
    "safety). Under Art. 6(1c) AIA such a product is not considered as fulfilling the "
    "condition in Art. 6(1)(b), so the Art. 6(1) route does not apply. "
    f"{ART_6_1A_1C_READING}"
)
# Art. 6(1a) and (1b) AIA, inserted by the same Art. 1, point (8) (VERIFIED ledger rows).
_ART_6_1A = (
    "The profile states that the system counts under Art. 6(1)(a) only as a safety "
    "component, is solely used for non-safety related aspects of user assistance, "
    "performance optimisation, service efficiency, automation or convenience or quality "
    "control, and that its failure or malfunctioning would not endanger health and safety. "
    "Under Art. 6(1a) AIA it does not qualify as a safety component, so Art. 6(1)(a) is not "
    f"met and the Art. 6(1) route does not apply. {ART_6_1A_1C_READING}"
)
_ART_6_1B = (
    "The profile states that the system is solely used for non-safety related aspects "
    "(Art. 6(1a) AIA), but that its failure or malfunctioning would endanger health and "
    "safety. Under Art. 6(1b) AIA it qualifies as a safety component notwithstanding "
    f"Art. 6(1a), so Art. 6(1a) does not take it off the Art. 6(1) route. {ART_6_1A_1C_READING}"
)
# An unknown fact goes to review and keeps the route (fail closed) unless another stated fact
# takes the system off it. Each question names the
# paragraph the report does not apply until it is answered.
_FACT_PARAGRAPH = {
    "annex_i_assessment_solely_non_health_safety": "Art. 6(1c)",
    "annex_i_component_non_safety_aspects_only": "Art. 6(1a)",
    "annex_i_failure_endangers_health_safety": "Art. 6(1a)",
}
ANNEX_I_FACT_QUESTIONS = {
    "annex_i_assessment_solely_non_health_safety": (
        "Art. 6(1c) AIA: annex_i_assessment_solely_non_health_safety is not answered. State "
        "whether the third-party conformity assessment is required solely due to risks other "
        "than risks to health and safety, such as risks relating to the distribution of "
        "radio spectrum or electromagnetic interference that do not affect health and "
        "safety; if it is, the condition in Art. 6(1)(b) AIA is not met."
    ),
    "annex_i_component_non_safety_aspects_only": (
        "Art. 6(1a) AIA: annex_i_component_non_safety_aspects_only is not answered. State "
        "whether the system counts under Art. 6(1)(a) only as a safety component, not as the "
        "Annex I product itself, and is solely used for non-safety related aspects of user "
        "assistance, performance optimisation, service efficiency, automation or convenience "
        "or quality control; such a system does not qualify as a safety component unless its "
        "failure or malfunctioning would endanger health and safety (Art. 6(1b) AIA)."
    ),
    "annex_i_failure_endangers_health_safety": (
        "Art. 6(1b) AIA: annex_i_failure_endangers_health_safety is not answered, and the "
        "profile states that the system is solely used for non-safety related aspects "
        "(Art. 6(1a) AIA). State whether its failure or malfunctioning would endanger health "
        "and safety; if it would, it qualifies as a safety component notwithstanding "
        "Art. 6(1a)."
    ),
}
_ROUTE_KEPT = "and keeps the Art. 6(1) route (fail closed)."
_ROUTE_LEFT = "; it leaves the Art. 6(1) route on the other ground its findings state."
# Art. 2(13), added by Regulation (EU) 2026/1744, Art. 1, point (3), lets delegated acts
# limit some duties for Section A. Its own finding too (VERIFIED ledger row).
_ART_2_13 = (
    "Delegated acts under Art. 2(13) AIA, due by 2 August 2027, may limit Arts. 9 to 15 and "
    "17 to 25 where the Section A legislation gives an equivalent or higher level of "
    "protection and the limitation does not reduce the overall level of protection provided "
    "for by the AI Act."
)
# Art. 2(2) AIA limits a Section B product; Regulation (EU) 2026/1744, Art. 1, point (41)
# moved machinery there (Section A, point 1 deleted; Section B, point 21 added).
_ANNEX_I_SECTION_NOTE: dict[AnnexISection | None, str] = {
    AnnexISection.SECTION_A: "Annex I, Section A: the Chapter III duties apply.",
    AnnexISection.SECTION_B: (
        f"Annex I, Section B: {SECTION_B_PROVISIONS} (Art. 2(2) AIA), so no Chapter III "
        "duty attaches through this route."
    ),
    None: (
        "Neither the Annex I legislation nor the section is given, so the report keeps the "
        "Section A duties for review. For a Section B product, including machinery under "
        "Regulation (EU) 2023/1230 since Regulation (EU) 2026/1744, "
        f"{SECTION_B_PROVISIONS} (Art. 2(2) AIA)."
    ),
}
# Art. 3(14) AIA as replaced by Regulation (EU) 2026/1744, Art. 1, point (4)(a): stated on
# the route, not applied. annex_i_safety_component stays a characterised fact.
_SAFETY_COMPONENT_NOTE = (
    f"{SAFETY_COMPONENT_DEFINITION} The profile states annex_i_safety_component as a fact; "
    "the classifier does not apply the definition."
)
# C8: Regulation (EU) 2026/1744 sets no later date for Art. 1, point (41), so the move applies
# from its entry into force (Art. 4: the third day following publication on 24 July 2026).
_MACHINERY_NOTE = (
    "Machinery under Regulation (EU) 2023/1230 is Annex I, Section B, point 21 since "
    "27 July 2026 (Regulation (EU) 2026/1744, Art. 1, point (41), and Art. 4); Section A, "
    "point 1 (Directive 2006/42/EC) is deleted."
)
# C7: a product whose Annex I legislation is not given is not silently Section A.
ANNEX_I_SECTION_QUESTION = (
    "Art. 6(1) and Art. 2(2) AIA: name the Annex I legislation that covers the product "
    "(annex_i_legislation). For a Section B product, including machinery under Regulation "
    "(EU) 2023/1230 (Annex I, Section B, point 21, added by Regulation (EU) 2026/1744, "
    f"Art. 1, point (41)), {SECTION_B_PROVISIONS}; the report keeps the Section A duties "
    "until the legislation is named."
)


def _pinpoint_note(rule_id: str, citation: Citation, title: str, detail: str) -> Finding:
    """A statement on the Annex I route with a pinpoint of its own: its own finding, so the
    citation's verification status shows in every output."""

    return Finding(
        rule_id=rule_id,
        citation=citation.ref,
        citation_verified=citation.verified,
        title=title,
        detail=detail,
        severity=Severity.INFO,
    )


def _annex_i_fact_questions(profile) -> list[str]:
    route = f" {_ROUTE_KEPT}" if annex_i_route(profile) else _ROUTE_LEFT
    return [
        f"{ANNEX_I_FACT_QUESTIONS[field]} Until it is answered, the report does not apply "
        f"{_FACT_PARAGRAPH[field]}{route} {ART_6_1A_1C_READING}"
        for field in annex_i_open_facts(profile)
    ]


def _off_route_grounds(profile) -> list[str]:
    """The paragraphs that take an asserted Art. 6(1) system off the route."""

    grounds = []
    if annex_i_not_safety_component(profile):
        grounds.append("Art. 6(1a) AIA (HIGHRISK.6.1a)")
    if annex_i_assessment_other_risks_only(profile):
        grounds.append("Art. 6(1c) AIA (HIGHRISK.6.1c)")
    return grounds


def _facts_unused(profile) -> Finding | None:
    unused = annex_i_facts_unused(profile)
    if not unused:
        return None
    if annex_i_asserted(profile):
        reason = (
            "annex_i_component_non_safety_aspects_only is not true, so Art. 6(1b) AIA is not "
            "applied"
        )
    else:
        reason = (
            "the profile does not assert both an Annex I product or safety component and a "
            "third-party conformity assessment, so Art. 6(1a) to (1c) AIA are not applied"
        )
    verb = "is" if len(unused) == 1 else "are"
    return Finding(
        rule_id="HIGHRISK.6.1.facts_unused",
        citation="Art. 6(1) AIA",
        title="Art. 6(1a) to (1c) facts given where they are not read",
        detail=f"{' and '.join(unused)} {verb} given, but {reason}. {ART_6_1A_1C_READING}",
        severity=Severity.INFO,
    )


def evaluate(profile) -> GateOutput:
    out = GateOutput()
    safety_component_kept = (
        _pinpoint_note(
            "HIGHRISK.6.1b", ART_6_1B, "Annex I route: safety component under Art. 6(1b)", _ART_6_1B
        )
        if annex_i_safety_component_kept(profile)
        else None
    )

    # Route 1: Annex I product-safety (Art. 6(1))
    if annex_i_route(profile):
        out.tier_vote = RiskTier.HIGH
        detail = (
            "Safety component of, or itself, a product covered by Annex I harmonisation "
            f"legislation requiring third-party conformity assessment. {_SAFETY_COMPONENT_NOTE} "
            f"{_ANNEX_I_SECTION_NOTE[profile.effective_annex_i_section]}"
        )
        if profile.annex_i_legislation is AnnexILegislation.MACHINERY:
            detail += f" {_MACHINERY_NOTE}"
        if section_b_product(profile) and profile.annex_iii_area is not None:
            flag = section_b_annex_iii_flag(derogation_asserted(profile))
            detail += f" {flag}"
            # The dossier and the cockpit list open questions, not finding details.
            out.open_questions.append(f"{SECTION_B_ANNEX_III_QUESTION} {flag}")
        out.findings.append(
            Finding(
                rule_id="HIGHRISK.6.1",
                citation="Art. 6(1) AIA",
                title="High-risk via the Annex I product-safety route",
                detail=detail,
                severity=Severity.HIGH,
                tier=RiskTier.HIGH,
            )
        )
        if safety_component_kept:
            out.findings.append(safety_component_kept)
        out.findings.append(
            _pinpoint_note(
                "HIGHRISK.6.1c", ART_6_1C, "Annex I route: assessment for other risks", _ART_6_1C
            )
        )
        out.open_questions += _annex_i_fact_questions(profile)
        if annex_i_section_unknown(profile):
            out.open_questions.append(ANNEX_I_SECTION_QUESTION)
        if profile.effective_annex_i_section is AnnexISection.SECTION_A:
            out.findings.append(
                _pinpoint_note(
                    "HIGHRISK.2.13", ART_2_13, "Annex I, Section A: delegated acts", _ART_2_13
                )
            )

    else:
        grounds = _off_route_grounds(profile)
        if annex_i_not_safety_component(profile):
            out.findings.append(
                _pinpoint_note(
                    "HIGHRISK.6.1a", ART_6_1A, "Annex I route: not a safety component", _ART_6_1A
                )
            )
        if safety_component_kept:
            out.findings.append(safety_component_kept)
        if annex_i_assessment_other_risks_only(profile):
            out.findings.append(
                _pinpoint_note(
                    "HIGHRISK.6.1c",
                    ART_6_1C,
                    "Annex I route: assessment for other risks",
                    _ART_6_1C_MET,
                )
            )
        out.open_questions += _annex_i_fact_questions(profile)
        if profile.effective_annex_i_section is not None:
            # The section only sorts an Art. 6(1) product; say so rather than drop it silently.
            given = (
                f"annex_i_legislation is {profile.annex_i_legislation.value}"
                if profile.annex_i_legislation is not None
                else f"annex_i_section is {profile.effective_annex_i_section.value}"
            )
            why = (
                f"{' and '.join(grounds)} {'takes' if len(grounds) == 1 else 'take'} the "
                "system off the Art. 6(1) route on the facts the profile states"
                if grounds
                else "the profile does not assert both an Annex I product or safety component "
                "and a third-party conformity assessment"
            )
            reading = f" {ART_6_1A_1C_READING}" if grounds else ""
            out.findings.append(
                Finding(
                    rule_id="HIGHRISK.6.1.section_unused",
                    citation="Art. 6(1) AIA",
                    title="Annex I section given without the Art. 6(1) route",
                    detail=(
                        f"{given}, but {why}, so the Art. 6(1) route and the section are not "
                        f"used.{reading}"
                    ),
                    severity=Severity.INFO,
                )
            )
    if unused := _facts_unused(profile):
        out.findings.append(unused)

    # Route 2: Annex III use cases (Art. 6(2))
    area = profile.annex_iii_area
    if area is None:
        return out

    citation, label = ANNEX_III[area]

    if area is AnnexIII.UNSURE:
        out.tier_vote = RiskTier.HIGH  # conservative default while the point is pinned
        out.findings.append(
            Finding(
                rule_id="HIGHRISK.III.unsure",
                citation=citation.ref,
                citation_verified=citation.verified,
                title="Potentially high-risk: Annex III area implicated",
                detail="An Annex III use case appears implicated but the point is unsettled.",
                severity=Severity.HIGH,
                tier=RiskTier.HIGH,
            )
        )
        out.open_questions.append(
            "Confirm which Annex III point applies (Art. 6(2) AIA); the system is treated "
            "as high-risk until the point is settled."
        )
        return out

    if area is AnnexIII.CREDITWORTHINESS:
        question = _fraud_exception_question(profile.used_for_financial_fraud_detection)
        if question:
            out.open_questions.append(question)

    derog = profile.derogation
    if derog.performs_profiling:
        out.tier_vote = RiskTier.HIGH
        out.findings.append(
            Finding(
                rule_id=f"HIGHRISK.{area.value}",
                citation=citation.ref,
                citation_verified=citation.verified,
                title=f"High-risk: {label}",
                detail=(
                    "Annex III high-risk area. Profiling of natural persons keeps the system "
                    "high-risk despite any derogation (Art. 6(3), third subparagraph, AIA)."
                ),
                severity=Severity.HIGH,
                tier=RiskTier.HIGH,
            )
        )
        return out

    if derog.any_condition:
        out.tier_vote = RiskTier.HIGH  # stays high-risk until the derogation is established
        if section_b_product(profile):
            effect = (
                "which may take the system out of the Annex III route. It stays high-risk "
                "under Art. 6(1), and if the derogation is established only the Art. 2(2) "
                "AIA provisions apply to it."
            )
        elif annex_i_route(profile):
            effect = (
                "which may take the system out of the Annex III route. It stays high-risk "
                "under Art. 6(1)."
            )
        else:
            effect = "which may downgrade the system to minimal risk."
        out.findings.append(
            Finding(
                rule_id=f"HIGHRISK.{area.value}.derogation",
                citation="Art. 6(3) AIA",
                title=f"High-risk pending Art. 6(3) derogation: {label}",
                detail=(
                    f"{label} ({citation.ref}). A derogation condition is asserted and no "
                    f"profiling is performed, {effect}"
                ),
                severity=Severity.MEDIUM,
                tier=RiskTier.HIGH,
            )
        )
        out.open_questions.append(
            f"Art. 6(3) derogation asserted for {citation.ref}: confirm the system does not "
            "pose a significant risk of harm and does not materially influence the outcome "
            "of decision-making. The assessment must be documented (Art. 6(4) AIA). If it "
            "does, the system remains high-risk."
        )
        return out

    out.tier_vote = RiskTier.HIGH
    out.findings.append(
        Finding(
            rule_id=f"HIGHRISK.{area.value}",
            citation=citation.ref,
            citation_verified=citation.verified,
            title=f"High-risk: {label}",
            detail="Annex III high-risk area (Art. 6(2) AIA); no derogation asserted.",
            severity=Severity.HIGH,
            tier=RiskTier.HIGH,
        )
    )
    return out


def _fraud_exception_question(used_for_fraud_detection: bool | None) -> str | None:
    """Review question for the financial-fraud exception in Annex III(5)(b) AIA.

    The exception is not applied silently: an asserted or unknown fraud-detection
    purpose keeps the system high-risk and hands the characterisation to review.
    """
    if used_for_fraud_detection is False:
        return None
    if used_for_fraud_detection is None:
        return (
            "Annex III(5)(b) AIA excepts AI systems used for the purpose of detecting "
            "financial fraud. Confirm whether that exception applies to this system; it is "
            "treated as high-risk until that is settled."
        )
    return (
        "Annex III(5)(b) AIA excepts AI systems used for the purpose of detecting financial "
        "fraud, and the profile states that this system is used for that purpose. Confirm "
        "whether it also evaluates the creditworthiness of natural persons or establishes "
        "their credit score; it is treated as high-risk until that is settled."
    )
