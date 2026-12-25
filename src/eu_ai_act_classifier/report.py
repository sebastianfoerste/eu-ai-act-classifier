"""Human-readable rendering of a :class:`ClassificationReport`."""

from __future__ import annotations

from collections.abc import Mapping

from .models import ClassificationReport, Disposition, Obligation, SourceStatus
from .obligation_timeline import (
    assessment_date_label,
    group_label,
    item_label,
    obligation_timeline,
)
from .report_labels import DEFAULT_LOCALE, report_text


def _obligations_block(heading: str, obligations: list[Obligation]) -> list[str]:
    if not obligations:
        return []
    lines = [heading]
    for ob in obligations:
        flag = "" if ob.citation_verified else " [noch zu verifizieren]"
        lines.append(f"  - {ob.article}{flag}: {ob.title}. {ob.requirement}")
    lines.append("")
    return lines


def render_report(
    report: ClassificationReport, *, locale: str = DEFAULT_LOCALE, timeline: bool = False
) -> str:
    """The report as plain text.

    ``locale`` selects the table of the report's own wording (:mod:`.report_labels`);
    English is the default and the only one, and another value raises
    ``UnsupportedLocaleError``. ``timeline`` adds the obligation timeline: the obligation
    graph items grouped by the application date the report carries for each.
    """

    text = report_text(locale)
    lines: list[str] = []
    lines.append(text["title"].format(system=report.system))
    lines.append(text["risk_tier"].format(tier=text[f"tier.{report.risk_tier.value}"]))
    lines.append(text["disposition"].format(disposition=report.disposition.value.upper()))
    lines.append(text["scope_status"].format(status=report.scope.status.value))
    lines.append(text["roles"].format(roles=", ".join(r.value for r in report.roles)))
    if report.is_gpai:
        gpai = text["gpai.model"]
        if report.gpai_systemic:
            gpai += text["gpai.systemic"]
        lines.append(text["gpai"].format(description=gpai))
    lines.append("")

    if report.disposition is Disposition.REQUIRES_REVIEW:
        lines.append(text["requires_review"])
        lines.append("")

    lines.append(text["scope.heading"])
    lines.append("  " + text["scope.ai_system"].format(value=report.scope.is_ai_system))
    lines.append("  " + text["scope.eu_nexus"].format(value=report.scope.eu_nexus))
    if report.scope.intended_purpose_source:
        lines.append(
            "  " + text["scope.purpose_source"].format(value=report.scope.intended_purpose_source)
        )
    if report.scope.excluded_use_flags:
        flags = ", ".join(flag.value for flag in report.scope.excluded_use_flags)
        lines.append("  " + text["scope.excluded_use"].format(flags=flags))
    lines.append("  " + text["scope.transitional"].format(value=report.scope.transitional_status))
    lines.append("")

    if report.findings:
        lines.append(text["findings.heading"])
        for f in report.findings:
            flag = "" if f.citation_verified else " [noch zu verifizieren]"
            lines.append(f"  [{f.severity.value}] {f.citation}{flag}: {f.title}")
            if f.detail:
                lines.append(f"      {f.detail}")
        lines.append("")

    lines += _obligations_block(text["obligations.heading"], report.obligations)
    lines += _obligations_block(text["documentation.heading"], report.documentation_required)
    lines += _obligations_block(text["transparency.heading"], report.transparency_obligations)

    if report.obligation_graph:
        lines.append(text["graph.heading"])
        for item in report.obligation_graph:
            lines.append(
                "  - "
                + text["graph.item"].format(
                    obligation_id=item.obligation_id,
                    article=item.article,
                    actor=item.actor.value,
                    evidence=item.evidence_artifact,
                    review=item.review_status.value,
                )
            )
            if item.application_date_note:
                lines.append(f"      {item.application_date_note}")
        lines.append("")

    if report.open_questions:
        lines.append(text["open_questions.heading"])
        for q in report.open_questions:
            lines.append(f"  ? {q}")
        lines.append("")

    if timeline:
        _append_obligation_timeline(lines, report, text)

    _append_timeline(lines, report, text)

    if report.advisory_notes:
        lines.append(text["advisory.heading"])
        for note in report.advisory_notes:
            lines.append(f"  - {note.title}: {note.detail}")
            lines.append("    " + text["advisory.source"].format(url=note.source_url))
        lines.append("")

    if report.unverified_citations:
        lines.append(text["unverified.heading"])
        for c in report.unverified_citations:
            lines.append(f"  - {c}")
        lines.append("")

    if report.source_manifest:
        lines.append(text["sources.heading"])
        for source in report.source_manifest:
            lines.append(
                "  - "
                + text["sources.item"].format(
                    label=source.citation_label,
                    status=source.legal_status.value,
                    retrieved_on=source.retrieved_on,
                )
            )
        lines.append("")

    lines.append(report.regulation)
    lines.append(report.disclaimer)
    return "\n".join(lines)


def _append_obligation_timeline(
    lines: list[str], report: ClassificationReport, text: Mapping[str, str]
) -> None:
    """The obligation graph items under the application date the report carries for each.

    Whether an item already applies is said only where the profile gives an assessment
    date, in the engine's own answer; the clock is never read."""

    lines.append(text["obligation_timeline.heading"])
    lines.append("  " + assessment_date_label(report.scope.assessment_date, text))
    groups = obligation_timeline(report)
    if not groups:
        lines.append("  " + text["obligation_timeline.empty"])
    for group in groups:
        lines.append(f"  {group_label(group, text)}:")
        if group.application_date is None:
            lines.append("      " + text["obligation_timeline.open_hint"])
        for item in group.items:
            lines.append(f"    - {item_label(item, text)}")
    lines.append("")


def _append_timeline(
    lines: list[str], report: ClassificationReport, text: Mapping[str, str]
) -> None:
    binding = [t for t in report.timeline if t.source_status is SourceStatus.BINDING_LEVEL_1]
    provisional = [
        t
        for t in report.timeline
        if t.source_status is SourceStatus.PROVISIONAL_POLITICAL_AGREEMENT
    ]
    if binding:
        lines.append(text["timeline.binding"])
        for t in binding:
            lines.append(f"  {t.applies_from}: {t.provision}")
        lines.append("")
    if provisional:
        lines.append(text["timeline.provisional"])
        for t in provisional:
            lines.append(f"  {t.applies_from}: {t.provision}")
            lines.append(f"      {t.note}")
        lines.append("")
