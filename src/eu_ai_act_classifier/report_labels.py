"""The plain-text report's own wording, by locale (locale scaffolding).

``render_report`` takes every heading, line label and fixed sentence of its own from the
table of the requested locale. English is the default and the only table. A report in
German needs translations of the legal terminology that a qualified reviewer has checked;
none is committed here and nothing is machine-translated. A locale without a table raises
:class:`UnsupportedLocaleError`: there is no silent fallback to English.

The table holds the report's own wording only. The findings, obligations, date notes,
open questions, the regulation line and the disclaimer come from the rule catalog and the
engine. A second locale needs reviewed translations of those as well before a report in
it is complete; until then they would stay in English.

The values are ``str.format`` templates. Only the table text is a template: what the
report carries (a system name, a requirement) goes in as an argument and is never read as
one.
"""

from __future__ import annotations

from collections.abc import Mapping
from string import Formatter
from types import MappingProxyType

DEFAULT_LOCALE = "en"

_EN: dict[str, str] = {
    "title": "EU AI Act classification: {system}",
    "risk_tier": "Risk tier: {tier}",
    # Keyed by the RiskTier value.
    "tier.outside_scope": "OUTSIDE AI ACT SCOPE",
    "tier.prohibited": "PROHIBITED (Art. 5 AIA)",
    "tier.high_risk": "HIGH-RISK (Art. 6 AIA)",
    "tier.limited_risk": "LIMITED RISK, transparency duties (Art. 50 AIA)",
    "tier.minimal_risk": "MINIMAL RISK",
    "disposition": "Disposition: {disposition}",
    "scope_status": "Scope status: {status}",
    "roles": "Roles: {roles}",
    "gpai": "GPAI: {description}",
    "gpai.model": "general-purpose AI model",
    "gpai.systemic": " with systemic risk (Art. 51 AIA)",
    "requires_review": "This classification requires lawyer review before it is relied upon.",
    "scope.heading": "Scope and intake:",
    "scope.ai_system": "AI system: {value}",
    "scope.eu_nexus": "EU nexus: {value}",
    "scope.purpose_source": "Intended-purpose source: {value}",
    "scope.excluded_use": "Excluded-use flags: {flags}",
    "scope.transitional": "Transitional status: {value}",
    "findings.heading": "Findings:",
    "obligations.heading": "Obligations:",
    "documentation.heading": "Documentation to maintain:",
    "transparency.heading": "Transparency obligations:",
    "graph.heading": "Obligation graph:",
    "graph.item": "{obligation_id}: {article} ({actor}), evidence: {evidence}, review: {review}",
    "open_questions.heading": "Open questions for review:",
    # The obligation timeline (``--timeline``). The wording of the open group, the date
    # note and the two assessment-date answers is the playground timeline's
    # (docs/playground/timeline.mjs), so both surfaces say the same thing.
    "obligation_timeline.heading": (
        "Obligation timeline (obligation graph items by application date):"
    ),
    "obligation_timeline.assessment_date": "Assessment date: {date}",
    "obligation_timeline.no_assessment_date": "Assessment date: not given",
    "obligation_timeline.empty": "No obligation graph items generated for the submitted facts.",
    "obligation_timeline.open": "Date open",
    "obligation_timeline.open_hint": (
        "Turns on a fact the profile does not give; see each item's note in the obligation graph."
    ),
    "obligation_timeline.item": "{obligation_id}: {article} ({actor})",
    "obligation_timeline.date_note": "see the date note",
    "obligation_timeline.applies": "applies on the assessment date",
    "obligation_timeline.not_yet": "not yet applicable on the assessment date",
    "timeline.binding": "Binding application timeline:",
    "timeline.provisional": "Provisional political-agreement timeline:",
    "advisory.heading": "Advisory overlay:",
    "advisory.source": "Source: {url}",
    "unverified.heading": "Citations pending verification (noch zu verifizieren):",
    "sources.heading": "Source manifest:",
    "sources.item": "{label}: {status}, retrieved {retrieved_on}",
}

# One table per locale that has reviewed wording. Add a locale only with a table a
# qualified reviewer has checked, and with every key of the English table.
REPORT_TEXT: Mapping[str, Mapping[str, str]] = MappingProxyType(
    {DEFAULT_LOCALE: MappingProxyType(_EN)}
)
SUPPORTED_LOCALES: tuple[str, ...] = tuple(REPORT_TEXT)


class UnsupportedLocaleError(ValueError):
    """The requested locale has no reviewed report text."""


def _placeholders(template: str) -> set[str]:
    return {name for _, name, _, _ in Formatter().parse(template) if name}


def validate_report_text(tables: Mapping[str, Mapping[str, str]]) -> None:
    """Every table has the keys of the English one and, per key, its placeholders.

    A table that misses a key or renames a placeholder would fail in the middle of a
    report, on the first profile that reaches the line; this fails at import instead.
    """

    english = tables[DEFAULT_LOCALE]
    for locale, table in tables.items():
        if set(table) != set(english):
            differing = sorted(set(table) ^ set(english))
            raise ValueError(f"report text for {locale!r} differs in keys: {differing}")
        for key, template in table.items():
            if _placeholders(template) != _placeholders(english[key]):
                raise ValueError(f"report text for {locale!r}: placeholders of {key!r} differ")


validate_report_text(REPORT_TEXT)


def report_text(locale: str = DEFAULT_LOCALE) -> Mapping[str, str]:
    """The report wording for ``locale``; raises for a locale without a reviewed table."""

    try:
        return REPORT_TEXT[locale]
    except KeyError:
        available = ", ".join(SUPPORTED_LOCALES)
        raise UnsupportedLocaleError(
            f"no reviewed report text for locale {locale!r}; available: {available}. "
            "A new locale needs reviewed translations of the legal terminology first."
        ) from None
