"""Batch mode: an inventory CSV in, a portfolio report out.

    eu-ai-act-classify --inventory systems.csv
    eu-ai-act-classify --inventory systems.csv --json
    eu-ai-act-classify --inventory systems.csv --portfolio-dir out --strict

The CSV lists one AI system per row. A row names a ``SystemProfile`` JSON file in its
``profile`` column or gives the profile in columns named after the profile fields. Every
row is classified by the engine and projected by :func:`.inventory.inventory_row`, the
row the cockpit inventory shows; the portfolio adds the obligation timeline of each
system. Nothing here decides a tier, a role or a date: a row that cannot be classified is
reported as not classified and marked for review, never guessed.

The output is deterministic. It carries no timestamp, keeps the CSV's row order and names
files as the CSV names them, so the same inventory always gives the same report.
"""

from __future__ import annotations

import csv
import io
import json
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import NoneType, UnionType
from typing import Annotated, Any, Literal, Union, get_args, get_origin

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import __version__
from .artifacts import DRAFT_NOTICE
from .citations import REGULATION
from .dossier import REVIEW_STATUS
from .engine import classify
from .inventory import inventory_row
from .models import ClassificationReport, Obligation, ReviewStatus, SystemProfile
from .obligation_timeline import (
    ObligationTimelineGroup,
    assessment_date_label,
    group_label,
    item_label,
    obligation_timeline,
)
from .report_labels import report_text

PORTFOLIO_SCHEMA = "eu-ai-act-classifier.portfolio-report.v1"
# The inventory's own label for the row, and the path of a SystemProfile JSON file.
SYSTEM_ID_COLUMN = "system_id"
PROFILE_COLUMN = "profile"
# Values of a list field in one cell: "provider;deployer".
LIST_SEPARATOR = ";"
# A cell that states "not established" for a field that accepts null.
NULL_CELL = "null"
PORTFOLIO_FILES = ("portfolio.md", "portfolio.json", "portfolio.csv")

REASON_PROHIBITED = "prohibited"
REASON_REQUIRES_REVIEW = "requires_review"
REASON_NOT_CLASSIFIED = "not_classified"
REASON_DUPLICATE_ID = "duplicate_system_id"


class InventoryCsvError(ValueError):
    """The inventory CSV as a whole cannot be used: unreadable, no header, an unknown
    column or no system row. One row that cannot be classified is not this error; it is
    reported in the portfolio and marked for review."""


class PortfolioSystem(BaseModel):
    """One inventory row: what the classifier decided, or why it could not."""

    csv_line: int
    system_id: str
    status: Literal["classified", "not_classified"]
    needs_review: bool
    # REASON_* values, in a fixed order.
    review_reasons: list[str]
    # Why a row was not classified; null for a classified row.
    error: str | None = None
    # The inventory row of a classified system (inventory.inventory_row).
    name: str | None = None
    role: str | None = None
    risk_tier: str | None = None
    disposition: str | None = None
    review_status: Literal["determined", "review_required", "blocked"] | None = None
    source_manifest_status: Literal["complete", "review_required", "missing"] | None = None
    next_action: str | None = None
    open_facts: list[str] = Field(default_factory=list)
    assessment_date: str | None = None
    # The report's three obligation lists, each in full, as ``article: title (role)``
    # (the cockpit row keeps the first 12 of all three together, without the role).
    obligations: list[str] = Field(default_factory=list)
    documentation_required: list[str] = Field(default_factory=list)
    transparency_obligations: list[str] = Field(default_factory=list)
    # Obligation graph items the engine marks review_required. They do not set
    # needs_review, as they do not fail --strict for a single profile.
    obligation_items_review_required: int = 0
    # The distinct application dates of the obligation graph items, in date order.
    application_dates: list[str] = Field(default_factory=list)
    obligation_timeline: list[ObligationTimelineGroup] = Field(default_factory=list)


class PortfolioSummary(BaseModel):
    systems: int
    classified: int
    not_classified: int
    needs_review: int
    # Classified systems per RiskTier value, in the order the tiers first appear.
    by_risk_tier: dict[str, int]


class PortfolioReport(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    schema_id: Literal["eu-ai-act-classifier.portfolio-report.v1"] = Field(
        default=PORTFOLIO_SCHEMA, alias="schema"
    )
    draft_notice: str = DRAFT_NOTICE
    review_status: Literal["draft_only_human_review_required"] = REVIEW_STATUS
    # The CSV's file name, without its directory.
    inventory: str
    classifier_version: str
    regulation: str
    summary: PortfolioSummary
    systems: list[PortfolioSystem]
    disclaimer: str


@dataclass(frozen=True, slots=True)
class InventoryCsvRow:
    """One data row: its line in the file and its non-empty cells."""

    line: int
    system_id: str | None
    profile_path: str | None
    cells: dict[str, str] = field(default_factory=dict)
    # A row the reader could not map onto the header (more cells than columns).
    problem: str | None = None


def profile_columns() -> list[str]:
    """The column names that give a profile field, in the model's order."""

    return list(SystemProfile.model_fields)


def _cell_kind(name: str) -> Literal["text", "list", "object", "scalar"]:
    """How a cell of the column is read, from the field's type.

    ``text``: the cell is the value (names, free text, ISO dates). ``list``: values
    separated by ``;`` or a JSON array. ``object``: a JSON object (the derogation and
    the Art. 5 screens). ``scalar``: a boolean, a number or an enum value, which the
    profile model reads from the cell text, or ``null``.
    """

    annotation: Any = SystemProfile.model_fields[name].annotation
    if get_origin(annotation) in (Union, UnionType):
        # ``X | None``: the kind of X.
        annotation = next(arg for arg in get_args(annotation) if arg is not NoneType)
    if get_origin(annotation) is Annotated:
        annotation = get_args(annotation)[0]
    if annotation is str:
        return "text"
    if get_origin(annotation) is list:
        return "list"
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return "object"
    return "scalar"


def _cell_value(name: str, cell: str) -> object:
    """The profile value a non-empty cell states. The profile model validates it."""

    kind = _cell_kind(name)
    if kind == "text":
        return cell
    if kind == "object" or (kind == "list" and cell.startswith("[")):
        return json.loads(cell)
    if kind == "list":
        return [part.strip() for part in cell.split(LIST_SEPARATOR) if part.strip()]
    return None if cell == NULL_CELL else cell


def read_inventory_csv(path: Path) -> list[InventoryCsvRow]:
    """The data rows of the inventory CSV at ``path``.

    The file is comma-separated UTF-8 with a header row. Columns are ``system_id``,
    ``profile`` and the ``SystemProfile`` field names; any other column is refused, so a
    misspelt field name cannot drop out of a classification unnoticed.
    """

    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise InventoryCsvError(f"cannot read inventory: {exc.strerror}") from None
    except UnicodeDecodeError:
        raise InventoryCsvError("cannot read inventory: the file is not UTF-8 text") from None
    try:
        return _parse_inventory(text)
    except csv.Error as exc:
        raise InventoryCsvError(f"inventory is not valid CSV: {exc}") from None


def _parse_inventory(text: str) -> list[InventoryCsvRow]:
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    header = next(reader, None)
    if header is None or not any(cell.strip() for cell in header):
        raise InventoryCsvError("inventory has no header row")
    columns = [cell.strip() for cell in header]
    if len(columns) == 1 and LIST_SEPARATOR in columns[0]:
        raise InventoryCsvError(
            "inventory header has one column that contains ';'. The inventory is "
            "comma-separated; ';' separates the values of a list inside one cell"
        )
    allowed = {SYSTEM_ID_COLUMN, PROFILE_COLUMN, *profile_columns()}
    unknown = [column for column in columns if column not in allowed]
    if unknown:
        raise InventoryCsvError(
            f"unknown inventory column(s): {', '.join(repr(column) for column in unknown)}. "
            f"Allowed: {SYSTEM_ID_COLUMN}, {PROFILE_COLUMN} and the SystemProfile field names "
            "(`eu-ai-act-classify --schema profile` lists them)"
        )
    repeated = [column for column, count in Counter(columns).items() if count > 1]
    if repeated:
        raise InventoryCsvError(f"repeated inventory column(s): {', '.join(repeated)}")

    rows: list[InventoryCsvRow] = []
    for record in reader:
        cells = [cell.strip() for cell in record]
        if not any(cells):
            continue
        line = reader.line_num
        if len(cells) > len(columns):
            rows.append(
                InventoryCsvRow(
                    line=line,
                    system_id=None,
                    profile_path=None,
                    problem=f"the row has {len(cells)} cells, the header {len(columns)} columns",
                )
            )
            continue
        filled = {column: cell for column, cell in zip(columns, cells, strict=False) if cell}
        rows.append(
            InventoryCsvRow(
                line=line,
                system_id=filled.pop(SYSTEM_ID_COLUMN, None),
                profile_path=filled.pop(PROFILE_COLUMN, None),
                cells=filled,
            )
        )
    if not rows:
        raise InventoryCsvError("inventory has no system rows")
    return rows


def _validation_summary(exc: ValidationError) -> str:
    """``field: message`` for every error, without the submitted values."""

    parts = []
    for error in exc.errors(include_url=False, include_input=False, include_context=False):
        location = ".".join(str(part) for part in error["loc"]) or "profile"
        parts.append(f"{location}: {error['msg'].removeprefix('Value error, ')}")
    return "; ".join(parts)


def load_row_profile(row: InventoryCsvRow, base_dir: Path) -> SystemProfile:
    """The row's profile; raises ``ValueError`` with the reason where it has none.

    A relative ``profile`` path resolves against the CSV's directory. The message names
    the path as the CSV gives it, never its absolute form, because the report is exported.
    """

    if row.problem:
        raise ValueError(row.problem)
    if row.profile_path and row.cells:
        raise ValueError(
            "the row gives a profile path and profile columns "
            f"({', '.join(row.cells)}); give one or the other"
        )
    if row.profile_path:
        try:
            raw = (base_dir / row.profile_path).read_text(encoding="utf-8")
        except OSError as exc:
            raise ValueError(f"cannot read profile '{row.profile_path}': {exc.strerror}") from None
        except UnicodeDecodeError:
            raise ValueError(f"profile '{row.profile_path}' is not UTF-8 text") from None
        try:
            return SystemProfile.model_validate_json(raw)
        except ValidationError as exc:
            raise ValueError(
                f"invalid system profile '{row.profile_path}' ({_validation_summary(exc)})"
            ) from None
    if not row.cells:
        raise ValueError("the row gives no profile path and no profile columns")
    data: dict[str, object] = {}
    for name, cell in row.cells.items():
        try:
            data[name] = _cell_value(name, cell)
        except json.JSONDecodeError:
            raise ValueError(f"{name}: the cell is not valid JSON") from None
    try:
        return SystemProfile.model_validate(data)
    except ValidationError as exc:
        raise ValueError(f"invalid system profile ({_validation_summary(exc)})") from None


def _obligation_labels(obligations: list[Obligation]) -> list[str]:
    """``Art. 9 AIA: Risk management system (provider)`` for each entry. The role tells
    apart a duty that the report lists once per role the profile holds."""

    return [f"{item.article}: {item.title} ({item.applies_to.value})" for item in obligations]


def _classified_system(
    row: InventoryCsvRow, profile: SystemProfile, report: ClassificationReport
) -> PortfolioSystem:
    projected = inventory_row(profile, report)
    reasons = []
    if projected.review_status == "blocked":
        reasons.append(REASON_PROHIBITED)
    elif projected.review_status == "review_required":
        reasons.append(REASON_REQUIRES_REVIEW)
    timeline = obligation_timeline(report)
    return PortfolioSystem(
        csv_line=row.line,
        system_id=row.system_id or projected.system_id,
        status="classified",
        needs_review=bool(reasons),
        review_reasons=reasons,
        name=projected.name,
        role=projected.role,
        risk_tier=projected.risk_tier,
        disposition=projected.disposition,
        review_status=projected.review_status,
        source_manifest_status=projected.source_manifest_status,
        next_action=projected.next_action,
        open_facts=projected.open_facts,
        assessment_date=report.scope.assessment_date,
        obligations=_obligation_labels(report.obligations),
        documentation_required=_obligation_labels(report.documentation_required),
        transparency_obligations=_obligation_labels(report.transparency_obligations),
        obligation_items_review_required=sum(
            item.review_status is ReviewStatus.REVIEW_REQUIRED for item in report.obligation_graph
        ),
        application_dates=[
            group.application_date for group in timeline if group.application_date is not None
        ],
        obligation_timeline=timeline,
    )


def build_portfolio_report(path: Path) -> PortfolioReport:
    """Classify every row of the inventory CSV at ``path`` and report the portfolio.

    Raises :class:`InventoryCsvError` where the CSV as a whole cannot be used. A row that
    cannot be classified stays in the report, as ``not_classified`` with the reason.
    """

    rows = read_inventory_csv(path)
    systems: list[PortfolioSystem] = []
    for row in rows:
        try:
            profile = load_row_profile(row, path.parent)
        except ValueError as exc:
            systems.append(
                PortfolioSystem(
                    csv_line=row.line,
                    system_id=row.system_id or f"line-{row.line}",
                    status="not_classified",
                    needs_review=True,
                    review_reasons=[REASON_NOT_CLASSIFIED],
                    error=str(exc),
                )
            )
            continue
        systems.append(_classified_system(row, profile, classify(profile)))

    seen = Counter(system.system_id for system in systems)
    for system in systems:
        if seen[system.system_id] > 1:
            system.review_reasons.append(REASON_DUPLICATE_ID)
            system.needs_review = True

    classified = [system for system in systems if system.status == "classified"]
    by_tier: dict[str, int] = {}
    for system in classified:
        by_tier[str(system.risk_tier)] = by_tier.get(str(system.risk_tier), 0) + 1
    return PortfolioReport(
        inventory=path.name,
        classifier_version=__version__,
        regulation=REGULATION,
        summary=PortfolioSummary(
            systems=len(systems),
            classified=len(classified),
            not_classified=len(systems) - len(classified),
            needs_review=sum(system.needs_review for system in systems),
            by_risk_tier=by_tier,
        ),
        systems=systems,
        disclaimer=ClassificationReport.model_fields["disclaimer"].default,
    )


def _line(value: object) -> str:
    """Free text from the inventory on one line, whatever line breaks it carries."""

    return " ".join(str(value).split())


def _md(value: object) -> str:
    """``value`` as one Markdown table cell."""

    return _line(value).replace("|", "\\|")


def _review_cell(system: PortfolioSystem) -> str:
    return f"yes: {', '.join(system.review_reasons)}" if system.needs_review else "no"


def _dates_cell(system: PortfolioSystem, text: Mapping[str, str]) -> str:
    return ", ".join(group_label(group, text) for group in system.obligation_timeline)


def _items_cell(system: PortfolioSystem) -> str:
    count = sum(len(group.items) for group in system.obligation_timeline)
    marked = system.obligation_items_review_required
    return f"{count} ({marked} {ReviewStatus.REVIEW_REQUIRED.value})" if marked else str(count)


def render_portfolio_markdown(portfolio: PortfolioReport) -> str:
    """The portfolio as Markdown: a table of the systems, then one section per system."""

    text = report_text()
    summary = portfolio.summary
    tiers = ", ".join(f"{tier} {count}" for tier, count in summary.by_risk_tier.items())
    lines = [
        "# EU AI Act Portfolio Report",
        "",
        portfolio.draft_notice,
        "",
        f"- Inventory: {portfolio.inventory}",
        f"- Classifier version: {portfolio.classifier_version}",
        f"- Review status: {portfolio.review_status}",
        f"- Systems: {summary.systems} (classified: {summary.classified}, "
        f"not classified: {summary.not_classified})",
        f"- Rows that need review: {summary.needs_review}",
        f"- Risk tiers: {tiers or 'none'}",
        "",
        "## Systems",
        "",
        "| CSV line | System | Role | Risk tier | Disposition | Needs review "
        "| Obligation graph items | Application dates |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for system in portfolio.systems:
        cells: list[object] = [system.csv_line, system.system_id]
        if system.status == "classified":
            cells += [
                system.role,
                system.risk_tier,
                system.disposition,
                _review_cell(system),
                _items_cell(system),
                _dates_cell(system, text),
            ]
        else:
            cells += ["", "", "", _review_cell(system), "", ""]
        lines.append("| " + " | ".join(_md(cell) for cell in cells) + " |")

    for system in portfolio.systems:
        lines += ["", f"## {_line(system.system_id)}", "", f"- CSV line: {system.csv_line}"]
        if system.status != "classified":
            lines += [
                "- Status: not classified",
                f"- Needs review: {_review_cell(system)}",
                f"- Reason: {_line(system.error)}",
            ]
            continue
        lines += [
            f"- Name: {_line(system.name)}",
            f"- Role: {system.role}",
            f"- Risk tier: {system.risk_tier}",
            f"- Disposition: {system.disposition}",
            f"- Review status: {system.review_status}",
            f"- Needs review: {_review_cell(system)}",
            f"- Source manifest: {system.source_manifest_status}",
            f"- {assessment_date_label(system.assessment_date, text)}",
            f"- Obligation graph items: {_items_cell(system)}",
            f"- Next action: {system.next_action}",
        ]
        for heading, labels in (
            ("Open Facts", system.open_facts),
            ("Obligations", system.obligations),
            ("Documentation To Maintain", system.documentation_required),
            ("Transparency Obligations", system.transparency_obligations),
        ):
            if labels:
                lines += ["", f"### {heading}", ""]
                lines += [f"- {label}" for label in labels]
        lines += ["", "### Obligation Timeline", ""]
        if not system.obligation_timeline:
            lines.append(f"- {text['obligation_timeline.empty']}")
        for group in system.obligation_timeline:
            label = group_label(group, text)
            if group.application_date is None:
                label += f": {text['obligation_timeline.open_hint']}"
            lines.append(f"- {label}")
            lines += [f"  - {item_label(item, text)}" for item in group.items]
    lines += ["", portfolio.regulation, "", portfolio.disclaimer]
    return "\n".join(lines) + "\n"


PORTFOLIO_CSV_COLUMNS = (
    "csv_line",
    "system_id",
    "status",
    "name",
    "role",
    "risk_tier",
    "disposition",
    "review_status",
    "needs_review",
    "review_reasons",
    "assessment_date",
    "obligation_id",
    "article",
    "actor",
    "application_date",
    "date_note",
    "applies_on_assessment_date",
    "obligation_review_status",
)
# A spreadsheet reads a cell that starts with one of these as a formula.
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _plain(value: str | None) -> str:
    """Free text from the inventory as a CSV cell a spreadsheet will not run."""

    cell = value or ""
    return f"'{cell}" if cell.startswith(_FORMULA_START) else cell


def _flag(value: bool | None) -> str:
    return "" if value is None else str(value).lower()


def render_portfolio_csv(portfolio: PortfolioReport) -> str:
    """One line per obligation graph item, with its system's columns repeated; one line
    for a system without items. For a spreadsheet: filter by system or by date."""

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(PORTFOLIO_CSV_COLUMNS)
    for system in portfolio.systems:
        head = [
            system.csv_line,
            _plain(system.system_id),
            system.status,
            _plain(system.name),
            system.role or "",
            system.risk_tier or "",
            system.disposition or "",
            system.review_status or "",
            _flag(system.needs_review),
            LIST_SEPARATOR.join(system.review_reasons),
            system.assessment_date or "",
        ]
        items = [
            (group.application_date, item)
            for group in system.obligation_timeline
            for item in group.items
        ]
        if not items:
            writer.writerow([*head, "", "", "", "", "", "", ""])
        for application_date, item in items:
            writer.writerow(
                [
                    *head,
                    item.obligation_id,
                    item.article,
                    item.actor.value,
                    application_date or "",
                    _flag(item.has_date_note),
                    _flag(item.applies_on_assessment_date),
                    item.review_status.value,
                ]
            )
    return out.getvalue()


def write_portfolio(directory: Path, portfolio: PortfolioReport) -> list[Path]:
    """Write ``portfolio.md``, ``portfolio.json`` and ``portfolio.csv`` into ``directory``."""

    directory.mkdir(parents=True, exist_ok=True)
    contents = (
        render_portfolio_markdown(portfolio),
        portfolio.model_dump_json(indent=2, by_alias=True) + "\n",
        render_portfolio_csv(portfolio),
    )
    paths = [directory / name for name in PORTFOLIO_FILES]
    for path, content in zip(paths, contents, strict=True):
        path.write_text(content, encoding="utf-8", newline="")
    return paths


__all__ = [
    "PORTFOLIO_SCHEMA",
    "InventoryCsvError",
    "InventoryCsvRow",
    "PortfolioReport",
    "PortfolioSummary",
    "PortfolioSystem",
    "build_portfolio_report",
    "load_row_profile",
    "profile_columns",
    "read_inventory_csv",
    "render_portfolio_csv",
    "render_portfolio_markdown",
    "write_portfolio",
]
