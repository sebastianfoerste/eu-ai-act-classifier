"""Draft readiness file of a high-risk system, exported from the classification report.

    eu-ai-act-classify profile.json --readiness-dir out

For one system the engine classifies as high-risk, the file bundles what the report
already carries and nothing else:

- the evidence tracker of the cockpit (:func:`.evidence_tracker.build_evidence_view`)
  with no saved record, so every obligation graph item is listed once, in its lane, with
  its evidence artifact and application date and the state ``not_started``;
- the obligation timeline (:mod:`.obligation_timeline`);
- the draft Annex IV technical documentation checklist (the ``annex-iv-checklist``
  artifact), where the obligation graph holds the provider's Art. 11 item.

Every date is the one the obligation graph gives the item; this module states none and
reads no clock. The file is a draft and review-gated: it opens with the draft notice of
the other work products and carries the dossier's review status. It records no decision
and no evidence.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from .artifacts import DRAFT_NOTICE, _review_status, _slug, render_artifact
from .dossier import REVIEW_STATUS, DossierArtifact
from .evidence_tracker import build_evidence_view
from .labels import EVIDENCE_LANE_LABELS
from .models import ClassificationReport, RegulatorySource, RiskTier
from .obligation_timeline import (
    ObligationTimelineGroup,
    assessment_date_label,
    group_label,
    item_label,
    obligation_timeline,
)
from .report_labels import report_text

READINESS_SCHEMA = "eu-ai-act-classifier.readiness-file.v1"
CHECKLIST_ARTIFACT = "annex-iv-checklist"
# The obligation graph item of the provider's technical documentation duty (Art. 11 AIA).
TECHNICAL_DOCUMENTATION_ITEM = "high-risk.provider.11"


class NotHighRiskError(ValueError):
    """The report's risk tier is not high-risk, so there is no readiness file to write."""


class ReadinessFile(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    schema_id: Literal["eu-ai-act-classifier.readiness-file.v1"] = Field(
        default=READINESS_SCHEMA, alias="schema"
    )
    draft_notice: str = DRAFT_NOTICE
    review_status: Literal["draft_only_human_review_required"] = REVIEW_STATUS
    # The review sentence the draft artifacts carry for this report.
    review_gate: str
    system: str
    classifier_version: str
    risk_tier: str
    disposition: str
    scope_status: str
    assessment_date: str | None
    # The cockpit's tracker view (cockpit.obligation-evidence.v1) with no saved record.
    evidence_tracker: dict[str, object]
    # Exported under a key that names what the groups are. No key of the file reads like a
    # timestamp: the export carries none, and tests/test_readiness.py checks every key.
    obligation_timeline: list[ObligationTimelineGroup] = Field(
        alias="obligations_by_application_date"
    )
    # Null where the obligation graph holds no Art. 11 item for the provider.
    technical_documentation_checklist: DossierArtifact | None
    open_questions: list[str] = Field(default_factory=list)
    source_manifest: list[RegulatorySource] = Field(default_factory=list)


def readiness_stem(report: ClassificationReport) -> str:
    """The file name stem of the system, the one the draft artifacts use."""

    return _slug(report.system)


def build_readiness_file(report: ClassificationReport) -> ReadinessFile:
    """The draft readiness file of a high-risk system.

    Raises :class:`NotHighRiskError` for any other risk tier: the file is for a system
    the engine classifies as high-risk and is never written for one it does not.
    """

    if report.risk_tier is not RiskTier.HIGH:
        raise NotHighRiskError(
            f"the risk tier is {report.risk_tier.value}, not {RiskTier.HIGH.value}"
        )
    stem = readiness_stem(report)
    checklist = None
    if any(item.obligation_id == TECHNICAL_DOCUMENTATION_ITEM for item in report.obligation_graph):
        checklist = DossierArtifact(
            name=CHECKLIST_ARTIFACT,
            filename=f"{stem}.{CHECKLIST_ARTIFACT}.md",
            content=render_artifact(CHECKLIST_ARTIFACT, report),
        )
    return ReadinessFile(
        review_gate=_review_status(report),
        system=report.system,
        classifier_version=report.classifier_version,
        risk_tier=report.risk_tier.value,
        disposition=report.disposition.value,
        scope_status=report.scope.status.value,
        assessment_date=report.scope.assessment_date,
        evidence_tracker=build_evidence_view(
            system_id=stem, report=report, records=[], draft_notice=DRAFT_NOTICE
        ),
        obligation_timeline=obligation_timeline(report),
        technical_documentation_checklist=checklist,
        open_questions=report.open_questions,
        source_manifest=report.source_manifest,
    )


def _cell(value: object) -> str:
    """``value`` as one Markdown table cell; an absent value is an empty cell."""

    text = "" if value is None else " ".join(str(value).split())
    return text.replace("|", "\\|")


def render_readiness_markdown(readiness: ReadinessFile) -> str:
    """The readiness file as Markdown: the tracker lanes as tables to fill in."""

    text = report_text()
    lanes = cast(list[dict[str, Any]], readiness.evidence_tracker["lanes"])
    lines = [
        f"# Readiness File: {readiness.system}",
        "",
        readiness.draft_notice,
        "",
        f"- Risk tier: {readiness.risk_tier}",
        f"- Disposition: {readiness.disposition}",
        f"- Scope status: {readiness.scope_status}",
        f"- Review status: {readiness.review_status}",
        f"- {assessment_date_label(readiness.assessment_date, text)}",
        f"- Classifier version: {readiness.classifier_version}",
        "",
        "## Review Status",
        "",
        readiness.review_gate,
        "",
        "## Evidence Tracker",
        "",
        "One row per obligation graph item, grouped by tracker lane. Evidence state, owner "
        "and reviewed-on date are for the reviewer to fill in; the export records none.",
    ]
    for lane in lanes:
        items = lane["items"]
        if not items:
            continue
        lines += [
            "",
            f"### {EVIDENCE_LANE_LABELS[lane['lane']]}",
            "",
            "| Obligation | Article | Actor | Evidence | Application date | Classifier review "
            "| Evidence state | Owner | Reviewed on |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for item in items:
            cells = [
                item["obligationId"],
                item["article"],
                item["actor"],
                item["evidenceArtifact"],
                item["applicationDate"],
                item["reviewStatus"],
                item["state"],
                item["owner"],
                item["reviewedOn"],
            ]
            lines.append("| " + " | ".join(_cell(cell) for cell in cells) + " |")

    noted = [item for lane in lanes for item in lane["items"] if item["applicationDateNote"]]
    if noted:
        lines += ["", "## Date Notes", ""]
        lines += [
            f"- {item['obligationId']} ({item['article']}, {item['actor']}): "
            f"{item['applicationDateNote']}"
            for item in noted
        ]

    lines += ["", "## Obligation Timeline", ""]
    for group in readiness.obligation_timeline:
        label = group_label(group, text)
        if group.application_date is None:
            label += f": {text['obligation_timeline.open_hint']}"
        lines.append(f"- {label}")
        lines += [f"  - {item_label(item, text)}" for item in group.items]

    lines += ["", "## Technical Documentation Checklist", ""]
    checklist = readiness.technical_documentation_checklist
    if checklist is None:
        lines.append(
            f"- The obligation graph holds no {TECHNICAL_DOCUMENTATION_ITEM} item, so no "
            "checklist is attached. Confirm relevance in review."
        )
    else:
        lines.append(f"- Draft checklist: [{checklist.filename}]({checklist.filename})")

    lines += ["", "## Open Questions", ""]
    if readiness.open_questions:
        lines += [f"- {question}" for question in readiness.open_questions]
    else:
        lines.append("- No open questions recorded by the classifier.")
    lines += ["", "## Source Manifest", ""]
    lines += [
        f"- {source.citation_label}: {source.legal_status.value}; "
        f"retrieved {source.retrieved_on}; {source.url}"
        for source in readiness.source_manifest
    ]
    return "\n".join(lines) + "\n"


def write_readiness_file(directory: Path, report: ClassificationReport) -> list[Path]:
    """Write ``<system>.readiness.md``, ``<system>.readiness.json`` and, where the file
    has one, the draft checklist into ``directory``. Raises :class:`NotHighRiskError`
    before anything is written for a system that is not high-risk."""

    readiness = build_readiness_file(report)
    directory.mkdir(parents=True, exist_ok=True)
    stem = readiness_stem(report)
    files = {
        f"{stem}.readiness.md": render_readiness_markdown(readiness),
        f"{stem}.readiness.json": readiness.model_dump_json(indent=2, by_alias=True) + "\n",
    }
    checklist = readiness.technical_documentation_checklist
    if checklist is not None:
        files[checklist.filename] = checklist.content
    paths = []
    for name, content in files.items():
        path = directory / name
        path.write_text(content, encoding="utf-8")
        paths.append(path)
    return paths
