"""The obligation timeline: obligation graph items under the date each applies from.

The timeline may only arrange what the report carries. These tests hold it to that: every
item appears once under its own date, no date is shown that the report does not give,
whether an item already applies is the engine's answer for the profile's assessment date
and never a comparison with today, and the default text report is unchanged without
``--timeline``. The wording is the playground timeline's, so both surfaces say the same.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

from eu_ai_act_classifier import SystemProfile, citations, classify, render_report
from eu_ai_act_classifier.cli import main
from eu_ai_act_classifier.models import ClassificationReport, RiskTier
from eu_ai_act_classifier.obligation_timeline import (
    ObligationTimelineGroup,
    assessment_date_label,
    group_label,
    item_label,
    obligation_timeline,
)
from eu_ai_act_classifier.report_labels import report_text

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = sorted(
    path for path in (ROOT / "examples").glob("*.json") if path.name != "classification-packet.json"
)
SOURCES = ROOT / "src" / "eu_ai_act_classifier"
HEADING = "Obligation timeline (obligation graph items by application date):"
ISO = re.compile(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b")
# The constants of citations.py that hold an application date or a transition deadline.
ENCODED_DATES = {
    value
    for name, value in vars(citations).items()
    if name.isupper() and isinstance(value, str) and ISO.fullmatch(value)
}


def _profile(name: str, **changes: object) -> SystemProfile:
    data = json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))
    return SystemProfile.model_validate({**data, **changes})


def _report(name: str, **changes: object) -> ClassificationReport:
    return classify(_profile(name, **changes))


def _section(rendered: str) -> list[str]:
    lines = rendered.splitlines()
    start = lines.index(HEADING)
    return lines[start : lines.index("", start)]


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_every_graph_item_appears_once_under_its_own_date(path: Path) -> None:
    report = classify(SystemProfile.model_validate_json(path.read_text(encoding="utf-8")))

    groups = obligation_timeline(report)

    placed = [
        (item.obligation_id, item.actor, group.application_date)
        for group in groups
        for item in group.items
    ]
    expected = [
        (item.obligation_id, item.actor, item.application_date) for item in report.obligation_graph
    ]
    assert sorted(placed, key=repr) == sorted(expected, key=repr)
    # Within a date the engine's order is kept.
    for group in groups:
        engine_order = [
            item.obligation_id
            for item in report.obligation_graph
            if item.application_date == group.application_date
        ]
        assert [item.obligation_id for item in group.items] == engine_order


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_shows_exactly_the_dates_the_report_carries_in_date_order(path: Path) -> None:
    report = classify(SystemProfile.model_validate_json(path.read_text(encoding="utf-8")))

    groups = obligation_timeline(report)
    dates = [group.application_date for group in groups if group.application_date is not None]

    carried = {item.application_date for item in report.obligation_graph} - {None}
    assert set(dates) == carried
    assert dates == sorted(carried)
    # Every date is one the code already encodes (citations.py); none is new.
    assert carried <= ENCODED_DATES
    # The open group, if any, comes last and only once.
    assert [group.application_date for group in groups].count(None) <= 1
    if any(item.application_date is None for item in report.obligation_graph):
        assert groups[-1].application_date is None


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_items_pass_the_engine_fields_through(path: Path) -> None:
    report = classify(SystemProfile.model_validate_json(path.read_text(encoding="utf-8")))
    by_id = {(item.obligation_id, item.actor): item for item in report.obligation_graph}

    for group in obligation_timeline(report):
        for item in group.items:
            source = by_id[(item.obligation_id, item.actor)]
            assert item.article == source.article
            assert item.review_status is source.review_status
            assert item.has_date_note is bool(source.application_date_note)
            assert item.applies_on_assessment_date is source.applies_on_assessment_date


def test_an_annex_iii_provider_gets_the_encoded_chapter_iii_date() -> None:
    # The Chapter III, Sections 1 to 3 items of an Annex III system sit under the date
    # citations.py encodes for Art. 113, third paragraph, point (c)(i); the test reads the
    # constant and states no date of its own.
    groups = {
        group.application_date: group for group in obligation_timeline(_report("credit_scoring"))
    }

    section_2 = {item.obligation_id for item in groups[citations.POINT_C_ANNEX_III].items}
    assert {f"high-risk.provider.{article}" for article in range(9, 16)} <= section_2
    assert [item.obligation_id for item in groups[citations.POINT_A_DATE].items] == [
        "literacy.provider.4"
    ]


def test_a_transparency_duty_sits_under_the_general_application_date() -> None:
    groups = {
        group.application_date: group for group in obligation_timeline(_report("support_chatbot"))
    }

    assert [item.article for item in groups[citations.GENERAL_APPLICATION_DATE].items] == [
        "Art. 50(1) AIA"
    ]


def test_an_item_without_a_date_goes_to_the_open_group() -> None:
    report = _report("foundation_model_unknown_compute")

    groups = obligation_timeline(report)

    assert [group.application_date for group in groups] == [None]
    assert len(groups[0].items) == len(report.obligation_graph)
    # An open date always carries the note that names the missing fact.
    assert all(item.has_date_note for item in groups[0].items)
    assert group_label(groups[0], report_text()) == "Date open"


def test_a_value_that_is_not_an_iso_date_is_kept_after_the_iso_dates() -> None:
    report = _report("credit_scoring")
    first, second, third = report.obligation_graph[:3]
    first.application_date = "on notification"
    second.application_date = "2031-01-01"
    third.application_date = "after designation"

    groups = obligation_timeline(report)
    dates = [group.application_date for group in groups]

    iso = [date for date in dates if ISO.fullmatch(date)]
    assert iso == sorted(iso)
    assert dates[len(iso) :] == ["on notification", "after designation"]
    assert sum(len(group.items) for group in groups) == len(report.obligation_graph)


def test_no_graph_items_no_groups() -> None:
    report = classify(SystemProfile(name="Sample X", is_ai_system=False))

    assert report.risk_tier is RiskTier.OUT_OF_SCOPE
    assert obligation_timeline(report) == []


def test_item_label_words_the_note_and_the_assessment_answer() -> None:
    text = report_text()
    report = _report("credit_scoring", assessment_date="2026-12-01")
    labels = {
        item.obligation_id: item_label(item, text)
        for group in obligation_timeline(report)
        for item in group.items
    }

    assert labels["literacy.provider.4"] == (
        "literacy.provider.4: Art. 4 AIA (provider); applies on the assessment date"
    )
    assert labels["high-risk.provider.9"] == (
        "high-risk.provider.9: Art. 9 AIA (provider); not yet applicable on the assessment date"
    )
    # A contested date could fall either side: the engine gives no answer and none is added.
    assert labels["high-risk.provider.40"] == (
        "high-risk.provider.40: Art. 40 AIA (provider); see the date note"
    )
    assert assessment_date_label("2026-12-01", text) == "Assessment date: 2026-12-01"
    assert assessment_date_label(None, text) == "Assessment date: not given"


def test_without_an_assessment_date_no_item_is_said_to_apply() -> None:
    report = _report("credit_scoring")

    section = _section(render_report(report, timeline=True))

    assert section[1] == "  Assessment date: not given"
    assert not any("assessment date" in line for line in section[2:])


def test_text_report_lists_the_groups_between_the_graph_and_the_binding_timeline() -> None:
    report = _report("credit_scoring")
    rendered = render_report(report, timeline=True)
    lines = rendered.splitlines()

    section = _section(rendered)
    assert lines.index("Obligation graph:") < lines.index(HEADING)
    assert lines.index(HEADING) < lines.index("Binding application timeline:")
    groups = obligation_timeline(report)
    assert [line for line in section if re.fullmatch(r"  \S.*:", line)] == [
        f"  {group.application_date}:" for group in groups
    ]
    assert len([line for line in section if line.startswith("    - ")]) == len(
        report.obligation_graph
    )
    # Nothing but the section is added: without it the report is the default one.
    without = [line for line in lines if line not in section]
    default = render_report(report).splitlines()
    assert [line for line in default if line] == [line for line in without if line]


def test_text_report_marks_the_open_group_and_the_assessment_answers() -> None:
    section = _section(render_report(_report("intimate_imagery_generator"), timeline=True))

    assert section[1] == "  Assessment date: 2026-12-02"
    assert "  Date open:" in section
    hint = section[section.index("  Date open:") + 1]
    assert hint == (
        "      Turns on a fact the profile does not give; see each item's note in the "
        "obligation graph."
    )
    assert section[-1].endswith("; see the date note; applies on the assessment date")


def test_text_report_says_so_when_there_is_no_graph_item() -> None:
    report = classify(SystemProfile(name="Sample X", is_ai_system=False))

    assert _section(render_report(report, timeline=True)) == [
        HEADING,
        "  Assessment date: not given",
        "  No obligation graph items generated for the submitted facts.",
    ]


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_the_default_text_report_has_no_timeline_section(
    path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(path)]) in (0, 1)
    default = capsys.readouterr().out

    assert HEADING not in default
    report = classify(SystemProfile.model_validate_json(path.read_text(encoding="utf-8")))
    assert default == render_report(report) + "\n"


def test_cli_timeline_flag_adds_the_section(capsys: pytest.CaptureFixture[str]) -> None:
    example = str(ROOT / "examples" / "cv_screening.json")

    assert main([example, "--timeline"]) == 0
    out = capsys.readouterr().out

    report = _report("cv_screening")
    assert out == render_report(report, timeline=True) + "\n"
    assert HEADING in out.splitlines()
    assert f"  {citations.POINT_C_ANNEX_III}:" in out.splitlines()


@pytest.mark.parametrize("flag", ["--json", "--sources"])
def test_cli_timeline_is_for_the_text_report_only(
    flag: str, capsys: pytest.CaptureFixture[str]
) -> None:
    example = str(ROOT / "examples" / "cv_screening.json")

    assert main([example, "--timeline", flag]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: --timeline adds a section to the text report")


def test_timeline_adds_no_date_the_report_does_not_carry() -> None:
    for path in EXAMPLES:
        report = classify(SystemProfile.model_validate_json(path.read_text(encoding="utf-8")))
        section = "\n".join(_section(render_report(report, timeline=True)))
        carried = set(ISO.findall(report.model_dump_json()))

        assert set(ISO.findall(section)) <= carried, path.name


def test_docs_excerpt_is_the_real_section() -> None:
    text = (ROOT / "docs" / "report-options.md").read_text(encoding="utf-8")
    (command,) = re.findall(r"^uv run eu-ai-act-classify (\S+) --timeline$", text, re.M)
    (excerpt,) = re.findall(r"```text\n(.*?)\n```", text, re.S)

    report = _report(Path(command).stem)

    assert excerpt.splitlines() == _section(render_report(report, timeline=True))


def test_wording_matches_the_playground_timeline() -> None:
    playground = (ROOT / "docs" / "playground" / "timeline.mjs").read_text(encoding="utf-8")
    text = report_text()

    for key in ("open", "open_hint", "date_note", "applies", "not_yet"):
        assert f'"{text[f"obligation_timeline.{key}"]}"' in playground, key


@pytest.mark.parametrize(
    "module", ["obligation_timeline.py", "readiness.py", "inventory_csv.py", "report_labels.py"]
)
def test_the_new_modules_read_no_clock(module: str) -> None:
    # Whether an obligation applies on a day is the engine's answer for the assessment
    # date the profile gives. Nothing here may compare a date with today.
    tree = ast.parse((SOURCES / module).read_text(encoding="utf-8"))

    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            imported.add((node.module or "").split(".")[0])
    assert not imported & {"datetime", "time", "calendar", "zoneinfo"}


def test_group_model_round_trips_as_json() -> None:
    groups = obligation_timeline(_report("credit_scoring_deployer"))

    dumped = [group.model_dump(mode="json") for group in groups]

    assert [ObligationTimelineGroup.model_validate(group) for group in dumped] == groups
    assert {item["actor"] for group in dumped for item in group["items"]} == {"deployer"}
