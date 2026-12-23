"""Draft legal work products generated from a classification report."""

from __future__ import annotations

import re
from pathlib import Path

from .catalog import (
    ART_2_2,
    ART_11_SIMPLIFIED_NOTE,
    ART_27_DPIA_NOTE,
    ART_27_TEMPLATE_NOTE,
    ART_49_2,
)
from .models import ClassificationReport, Disposition, ObligationGraphItem

ARTIFACT_NAMES = {
    "art-6-4-assessment",
    "fria",
    "annex-iv-checklist",
    "post-market-monitoring-plan",
    "serious-incident-register",
    "gpai-model-documentation",
    "training-content-summary",
}

DRAFT_NOTICE = (
    "Draft only. This work product is not legal advice, not a conformity assessment "
    "and not a final regulatory filing. It requires human legal review before use."
)


def selected_artifacts(selection: str) -> list[str]:
    if selection == "all":
        return sorted(ARTIFACT_NAMES)
    if selection not in ARTIFACT_NAMES:
        allowed = ", ".join(sorted(ARTIFACT_NAMES | {"all"}))
        raise ValueError(f"unknown artifact '{selection}'. Allowed values: {allowed}")
    return [selection]


def render_artifact(name: str, report: ClassificationReport) -> str:
    if name == "art-6-4-assessment":
        return _render_artifact(
            "Article 6(4) Non-High-Risk Assessment",
            report,
            [
                "Document the asserted Art. 6(3) condition.",
                "Confirm that the system does not pose a significant risk of harm.",
                "Confirm that the system does not materially influence decision-making outcomes.",
                "Record whether profiling of natural persons is performed.",
                "Record EU database registration steps where the provider relies on Art. 6(3).",
            ],
        )
    if name == "fria":
        return _render_artifact(
            "Article 27 Fundamental Rights Impact Assessment",
            report,
            [
                "Describe deployer processes and intended purpose.",
                "Describe period and frequency of use.",
                "Identify affected natural persons and groups.",
                "Identify specific fundamental-rights risks.",
                "Describe human oversight measures.",
                "Describe governance, mitigation and complaint mechanisms.",
                f"Record whether a DPIA covers any overlapping obligation. {ART_27_DPIA_NOTE}",
                f"Record whether the AI Office questionnaire template is available. "
                f"{ART_27_TEMPLATE_NOTE}",
            ],
        )
    if name == "annex-iv-checklist":
        return _render_artifact(
            "Annex IV Technical Documentation Checklist",
            report,
            [
                "System description and intended purpose.",
                "Provider details, versioning and lifecycle information.",
                "Data, training, validation and testing documentation.",
                "Risk management file and residual risk decisions.",
                "Human oversight, accuracy, robustness and cybersecurity controls.",
                "Conformity assessment and EU declaration records.",
                *_simplified_documentation(report),
            ],
        )
    if name == "post-market-monitoring-plan":
        return _render_artifact(
            "Post-Market Monitoring Plan",
            report,
            [
                "Define monitoring indicators and trigger thresholds.",
                "Assign owners for monitoring, escalation and corrective action.",
                "Track complaints, incidents, drift, misuse and performance changes.",
                "Define review cadence and evidence retention.",
            ],
        )
    if name == "serious-incident-register":
        return _render_artifact(
            "Serious Incident Register",
            report,
            [
                "Incident date and detection date.",
                "System version and deployment context.",
                "Affected persons, harm category and severity.",
                "Immediate mitigation and corrective action.",
                "Authority notification status and deadline.",
            ],
        )
    if name == "gpai-model-documentation":
        return _render_artifact(
            "GPAI Model Documentation Checklist",
            report,
            [
                "Model architecture, parameters and modalities.",
                "Training and testing process.",
                "Evaluation results and limitations.",
                "Information for downstream providers.",
                "Systemic-risk evaluation where applicable.",
            ],
        )
    if name == "training-content-summary":
        return _render_artifact(
            "Training-Content Summary Checklist",
            report,
            [
                "Training data categories and high-level proportions.",
                "Major data sources and collection methods.",
                "Public summary suitable for rightsholder review.",
                "Copyright policy linkage and update cadence.",
            ],
        )
    raise ValueError(f"unknown artifact '{name}'")


def _simplified_documentation(report: ClassificationReport) -> list[str]:
    """The Annex IV checklist line for the simplified form (Art. 11(1), second
    subparagraph, AIA), where the Art. 11 item states it for an SME or SMC provider."""

    if not any(
        item.obligation_id == "high-risk.provider.11" and ART_11_SIMPLIFIED_NOTE in item.requirement
        for item in report.obligation_graph
    ):
        return []
    return [
        "Record whether the provider opts to provide the Annex IV elements in a simplified "
        f"manner. {ART_11_SIMPLIFIED_NOTE}"
    ]


def write_artifacts(selection: str, directory: Path, report: ClassificationReport) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for artifact_name in selected_artifacts(selection):
        path = directory / f"{_slug(report.system)}.{artifact_name}.md"
        path.write_text(render_artifact(artifact_name, report), encoding="utf-8")
        written.append(path)
    return written


def _render_artifact(title: str, report: ClassificationReport, checklist: list[str]) -> str:
    lines = [
        f"# {title}",
        "",
        DRAFT_NOTICE,
        "",
        f"System: {report.system}",
        f"Risk tier: {report.risk_tier.value}",
        f"Disposition: {report.disposition.value}",
        f"Scope status: {report.scope.status.value}",
        "",
        "## Review Status",
        "",
        _review_status(report) + _section_b_status(report, title),
        "",
        "## Checklist",
        "",
    ]
    lines.extend(f"- {item}" for item in checklist)
    lines.extend(
        [
            "",
            "## Relevant Obligation Graph Items",
            "",
        ]
    )
    graph = _relevant_graph(report, title)
    if graph:
        lines.extend(_format_graph_item(item) for item in graph)
    else:
        lines.append("- No directly matching graph item. Confirm relevance in review.")
    lines.extend(["", "## Open Questions", ""])
    if report.open_questions:
        lines.extend(f"- {question}" for question in report.open_questions)
    else:
        lines.append("- No open questions recorded by the classifier.")
    lines.extend(["", "## Source Manifest", ""])
    lines.extend(
        (
            f"- {source.citation_label}: {source.legal_status.value}; "
            f"retrieved {source.retrieved_on}; {source.url}"
        )
        for source in report.source_manifest
    )
    return "\n".join(lines) + "\n"


def _review_status(report: ClassificationReport) -> str:
    if report.disposition is Disposition.REQUIRES_REVIEW or report.open_questions:
        return "Review required before this draft is relied upon."
    return "Classifier status is determined, but human legal review is still required."


def _section_b_status(report: ClassificationReport, title: str) -> str:
    """A Chapter III work product for an Annex I, Section B product with no Annex III
    area: Art. 2(2) AIA does not require it. With an Annex III area the report keeps the
    Annex III duties (a flagged reading), so the sentence would overstate it."""

    if not any(word in title.lower() for word in _HIGH_RISK_ARTIFACTS):
        return ""
    if _matching_graph(report, title) or not _section_b_only(report):
        return ""
    return (
        " Annex I, Section B product: Art. 2(2) AIA does not require this work product under "
        "the AI Act. Use it only as far as the sectoral legislation integrates the high-risk "
        "requirements."
    )


def _section_b_only(report: ClassificationReport) -> bool:
    """Art. 2(2) items and no Chapter III item: a Section B product with no Annex III area.
    With an Annex III area the deployer, importer and other Chapter III items stay."""

    high_risk = [
        item for item in report.obligation_graph if item.obligation_id.startswith("high-risk.")
    ]
    return bool(high_risk) and all(item.article == ART_2_2 for item in high_risk)


def _relevant_graph(report: ClassificationReport, title: str) -> list[ObligationGraphItem]:
    items = _matching_graph(report, title)
    title_lower = title.lower()
    if any(word in title_lower for word in _HIGH_RISK_ARTIFACTS):
        # Art. 2(2) AIA decides whether these Chapter III work products are owed at all
        # for an Annex I, Section B product.
        items += [item for item in report.obligation_graph if item.article == ART_2_2]
    return items


_HIGH_RISK_ARTIFACTS = ("fria", "fundamental rights", "annex iv", "post-market", "serious incident")


def _matching_graph(report: ClassificationReport, title: str) -> list[ObligationGraphItem]:
    title_lower = title.lower()
    if "fria" in title_lower or "fundamental rights" in title_lower:
        return [item for item in report.obligation_graph if item.article.startswith("Art. 27")]
    if "annex iv" in title_lower or "technical documentation" in title_lower:
        return [
            item
            for item in report.obligation_graph
            if item.article in {"Art. 18 AIA", "Art. 53(1)(a) AIA"}
        ]
    if "post-market" in title_lower:
        return [item for item in report.obligation_graph if item.article.startswith("Art. 72")]
    if "serious incident" in title_lower:
        return [
            item
            for item in report.obligation_graph
            if item.article.startswith("Art. 73") or item.article.startswith("Art. 55(1)(c)")
        ]
    if "gpai" in title_lower:
        return [
            item
            for item in report.obligation_graph
            if item.article.startswith("Art. 53") or item.article.startswith("Art. 55")
        ]
    if "training-content" in title_lower:
        return [item for item in report.obligation_graph if item.article == "Art. 53(1)(d) AIA"]
    if "6(4)" in title_lower:
        # Art. 6(4), second sentence: a provider relying on Art. 6(3) registers under
        # Art. 49(2), not under the Art. 49(1) high-risk registration.
        return [item for item in report.obligation_graph if item.article == ART_49_2]
    return []


def _format_graph_item(item: ObligationGraphItem) -> str:
    line = (
        f"- {item.article} ({item.actor.value}): {item.requirement} "
        f"Evidence: {item.evidence_artifact}. Review: {item.review_status.value}."
    )
    if item.application_date_note:
        line += f" {item.application_date_note}"
    return line


# File names stay well under the usual 255-byte limit, whatever the system name.
_SLUG_LIMIT = 80


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug[:_SLUG_LIMIT].strip("-") or "ai-system"
