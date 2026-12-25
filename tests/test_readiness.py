"""Draft readiness file of a high-risk system (``--readiness-dir``).

The file is an export of what the classification report already carries: the cockpit's
evidence tracker with no saved record, the obligation timeline and the existing draft
Annex IV checklist. These tests hold it to that. It may state no date the report does not
give and no requirement of its own, it must open as a draft under the review gate, and it
is never written for a system the engine does not classify as high-risk.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from eu_ai_act_classifier import SystemProfile, classify
from eu_ai_act_classifier.artifacts import DRAFT_NOTICE, render_artifact
from eu_ai_act_classifier.cli import main
from eu_ai_act_classifier.dossier import REVIEW_STATUS
from eu_ai_act_classifier.evidence_tracker import LANES, build_evidence_view
from eu_ai_act_classifier.labels import EVIDENCE_LANE_LABELS
from eu_ai_act_classifier.models import ClassificationReport, RiskTier
from eu_ai_act_classifier.obligation_timeline import obligation_timeline
from eu_ai_act_classifier.readiness import (
    CHECKLIST_ARTIFACT,
    READINESS_SCHEMA,
    TECHNICAL_DOCUMENTATION_ITEM,
    NotHighRiskError,
    ReadinessFile,
    build_readiness_file,
    readiness_stem,
    render_readiness_markdown,
    write_readiness_file,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
ISO = re.compile(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b")


def _report(name: str, **changes: object) -> ClassificationReport:
    data = json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))
    return classify(SystemProfile.model_validate({**data, **changes}))


def _names(high_risk: bool) -> list[str]:
    names = sorted(
        path.stem for path in EXAMPLES.glob("*.json") if path.name != "classification-packet.json"
    )
    return [name for name in names if (_report(name).risk_tier is RiskTier.HIGH) is high_risk]


def _keys(value: object) -> list[str]:
    """Every key of a JSON value, at any depth."""

    if isinstance(value, dict):
        return [*value, *(key for inner in value.values() for key in _keys(inner))]
    if isinstance(value, list):
        return [key for inner in value for key in _keys(inner)]
    return []


HIGH_RISK = _names(True)
OTHER = _names(False)


def test_the_examples_cover_both_sides() -> None:
    assert len(HIGH_RISK) >= 5 and len(OTHER) >= 5
    assert {"credit_scoring", "credit_scoring_deployer", "ambiguous_use_case"} <= set(HIGH_RISK)


@pytest.mark.parametrize("name", HIGH_RISK)
def test_file_is_a_draft_under_the_review_gate(name: str) -> None:
    report = _report(name)

    readiness = build_readiness_file(report)

    assert readiness.schema_id == READINESS_SCHEMA
    assert readiness.draft_notice == DRAFT_NOTICE
    assert readiness.review_status == REVIEW_STATUS == "draft_only_human_review_required"
    assert readiness.system == report.system
    assert readiness.classifier_version == report.classifier_version
    assert readiness.risk_tier == "high_risk"
    assert readiness.disposition == report.disposition.value
    assert readiness.scope_status == report.scope.status.value
    assert readiness.assessment_date == report.scope.assessment_date
    assert readiness.open_questions == report.open_questions
    assert readiness.source_manifest == report.source_manifest
    # The review sentence is the one every draft artifact of this report carries.
    assert readiness.review_gate in render_artifact(CHECKLIST_ARTIFACT, report)


@pytest.mark.parametrize("name", HIGH_RISK)
def test_tracker_is_the_cockpit_view_with_no_saved_record(name: str) -> None:
    report = _report(name)

    readiness = build_readiness_file(report)

    assert readiness.evidence_tracker == build_evidence_view(
        system_id=readiness_stem(report), report=report, records=[], draft_notice=DRAFT_NOTICE
    )
    lanes = readiness.evidence_tracker["lanes"]
    assert [lane["lane"] for lane in lanes] == list(LANES)
    items = [item for lane in lanes for item in lane["items"]]
    # Every obligation graph item once, with its own evidence artifact and date.
    assert sorted(
        (item["obligationId"], item["actor"], item["evidenceArtifact"], item["applicationDate"])
        for item in items
    ) == sorted(
        (item.obligation_id, item.actor.value, item.evidence_artifact, item.application_date)
        for item in report.obligation_graph
    )
    # The export records no evidence, owner or review.
    assert {item["state"] for item in items} == {"not_started"}
    assert {(item["owner"], item["reviewedOn"], item["revision"]) for item in items} == {
        (None, None, 0)
    }
    assert readiness.evidence_tracker["counts"]["not_started"] == len(report.obligation_graph)
    assert readiness.evidence_tracker["orphanedRecords"] == []
    assert readiness.obligation_timeline == obligation_timeline(report)


@pytest.mark.parametrize("name", HIGH_RISK)
def test_checklist_is_the_existing_draft_artifact_where_art_11_is_in_the_graph(name: str) -> None:
    report = _report(name)

    checklist = build_readiness_file(report).technical_documentation_checklist

    has_item = any(
        item.obligation_id == TECHNICAL_DOCUMENTATION_ITEM for item in report.obligation_graph
    )
    if has_item:
        assert checklist is not None
        assert checklist.name == CHECKLIST_ARTIFACT == "annex-iv-checklist"
        assert checklist.content == render_artifact(CHECKLIST_ARTIFACT, report)
        assert checklist.filename == f"{readiness_stem(report)}.annex-iv-checklist.md"
        assert checklist.draft_only is True
    else:
        assert checklist is None


def test_a_deployer_gets_the_tracker_without_a_provider_checklist() -> None:
    report = _report("credit_scoring_deployer")

    readiness = build_readiness_file(report)

    assert readiness.technical_documentation_checklist is None
    rendered = render_readiness_markdown(readiness)
    assert (
        "- The obligation graph holds no high-risk.provider.11 item, so no checklist is "
        "attached. Confirm relevance in review."
    ) in rendered.splitlines()
    assert "Draft checklist" not in rendered


@pytest.mark.parametrize("name", OTHER)
def test_no_file_for_a_system_that_is_not_high_risk(name: str, tmp_path: Path) -> None:
    report = _report(name)
    out = tmp_path / "out"

    with pytest.raises(NotHighRiskError) as excinfo:
        write_readiness_file(out, report)

    assert str(excinfo.value) == f"the risk tier is {report.risk_tier.value}, not high_risk"
    assert not out.exists()


@pytest.mark.parametrize("name", HIGH_RISK)
def test_markdown_states_no_date_the_report_does_not_carry(name: str) -> None:
    report = _report(name)

    rendered = render_readiness_markdown(build_readiness_file(report))

    assert set(ISO.findall(rendered)) <= set(ISO.findall(report.model_dump_json()))
    for item in report.obligation_graph:
        if item.application_date:
            assert item.application_date in rendered


def test_markdown_opens_with_the_draft_notice_and_the_review_status() -> None:
    report = _report("credit_scoring")

    lines = render_readiness_markdown(build_readiness_file(report)).splitlines()

    assert lines[:3] == [f"# Readiness File: {report.system}", "", DRAFT_NOTICE]
    assert "- Risk tier: high_risk" in lines
    assert "- Review status: draft_only_human_review_required" in lines
    assert "- Assessment date: not given" in lines
    assert f"- Classifier version: {report.classifier_version}" in lines
    status = lines[lines.index("## Review Status") + 2]
    assert status == "Classifier status is determined, but human legal review is still required."
    assert "- No open questions recorded by the classifier." in lines
    for source in report.source_manifest:
        assert any(line.startswith(f"- {source.citation_label}: ") for line in lines)


def test_markdown_for_a_report_that_requires_review_says_so() -> None:
    report = _report("ambiguous_use_case")

    lines = render_readiness_markdown(build_readiness_file(report)).splitlines()

    status = lines[lines.index("## Review Status") + 2]
    assert status == "Review required before this draft is relied upon."
    questions = lines[lines.index("## Open Questions") + 2 :]
    assert [f"- {question}" for question in report.open_questions] == questions[
        : len(report.open_questions)
    ]


def test_markdown_tracker_has_a_table_row_per_item_in_its_lane() -> None:
    report = _report("credit_scoring", assessment_date="2026-12-01")
    readiness = build_readiness_file(report)

    lines = render_readiness_markdown(readiness).splitlines()

    assert "- Assessment date: 2026-12-01" in lines
    headings = [line.removeprefix("### ") for line in lines if line.startswith("### ")]
    lanes = [lane for lane in readiness.evidence_tracker["lanes"] if lane["items"]]
    assert headings == [EVIDENCE_LANE_LABELS[lane["lane"]] for lane in lanes]
    assert {"Applies on the assessment date", "Applies after the assessment date"} <= set(headings)
    rows = [line for line in lines if line.startswith("| ") and "not_started" in line]
    assert len(rows) == len(report.obligation_graph)
    art_9 = next(line for line in rows if line.startswith("| high-risk.provider.9 |"))
    item = next(i for i in report.obligation_graph if i.obligation_id == "high-risk.provider.9")
    assert art_9 == (
        f"| high-risk.provider.9 | Art. 9 AIA | provider | {item.evidence_artifact} | "
        f"{item.application_date} | determined | not_started |  |  |"
    )
    # Every date note of the obligation graph is repeated verbatim, once.
    notes = lines[lines.index("## Date Notes") + 2 : lines.index("## Obligation Timeline") - 1]
    noted = [item for item in report.obligation_graph if item.application_date_note]
    assert len(notes) == len(noted) > 0
    for item in noted:
        assert (
            f"- {item.obligation_id} ({item.article}, {item.actor.value}): "
            f"{item.application_date_note}"
        ) in notes
    assert "- Draft checklist: [creditsightscore.annex-iv-checklist.md]" in "\n".join(lines)


def test_markdown_without_a_date_note_has_no_date_notes_section() -> None:
    report = _report("credit_scoring")
    for item in report.obligation_graph:
        item.application_date_note = None

    rendered = render_readiness_markdown(build_readiness_file(report))

    assert "## Date Notes" not in rendered


def test_markdown_escapes_a_pipe_and_shows_an_open_date_as_an_empty_cell() -> None:
    report = _report("credit_scoring")
    first = report.obligation_graph[0]
    first.evidence_artifact = "Record A | Record B"
    first.application_date = None
    first.application_date_note = "Turns on a fact not given."

    lines = render_readiness_markdown(build_readiness_file(report)).splitlines()

    row = next(line for line in lines if line.startswith(f"| {first.obligation_id} |"))
    assert "| Record A \\| Record B |  | " in row
    assert any(line.startswith("- Date open: Turns on a fact") for line in lines)


def test_written_files_are_the_markdown_the_json_and_the_checklist(tmp_path: Path) -> None:
    report = _report("credit_scoring")
    out = tmp_path / "nested" / "out"

    paths = write_readiness_file(out, report)

    assert [path.name for path in paths] == [
        "creditsightscore.readiness.md",
        "creditsightscore.readiness.json",
        "creditsightscore.annex-iv-checklist.md",
    ]
    readiness = build_readiness_file(report)
    assert paths[0].read_text(encoding="utf-8") == render_readiness_markdown(readiness)
    payload = json.loads(paths[1].read_text(encoding="utf-8"))
    assert payload["schema"] == READINESS_SCHEMA
    assert ReadinessFile.model_validate(payload) == readiness
    assert paths[2].read_text(encoding="utf-8") == render_artifact(CHECKLIST_ARTIFACT, report)
    # The same report always gives the same bytes: no timestamp, no clock.
    again = write_readiness_file(tmp_path / "again", report)
    assert [path.read_bytes() for path in again] == [path.read_bytes() for path in paths]
    assert not [
        key for key in _keys(payload) if "generated" in key.lower() or "time" in key.lower()
    ]
    assert {
        item["updatedAt"] for lane in payload["evidence_tracker"]["lanes"] for item in lane["items"]
    } == {None}


def test_a_deployer_bundle_has_no_checklist_file(tmp_path: Path) -> None:
    paths = write_readiness_file(tmp_path, _report("credit_scoring_deployer"))

    assert [path.suffix for path in paths] == [".md", ".json"]
    assert len(list(tmp_path.iterdir())) == 2


def test_cli_writes_the_bundle_after_the_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    example = str(EXAMPLES / "cv_screening.json")
    out = tmp_path / "out"

    assert main([example, "--readiness-dir", str(out)]) == 0
    captured = capsys.readouterr()

    stem = readiness_stem(_report("cv_screening"))
    names = [f"{stem}.readiness.md", f"{stem}.readiness.json", f"{stem}.annex-iv-checklist.md"]
    assert sorted(path.name for path in out.iterdir()) == sorted(names)
    # The report comes first, then one line per file written.
    assert captured.out.splitlines()[-3:] == [f"readiness: {out / name}" for name in names]
    assert captured.out.startswith("EU AI Act classification: ")
    assert captured.err == ""


def test_cli_keeps_json_on_stdout_and_names_the_files_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    example = str(EXAMPLES / "cv_screening.json")

    assert main([example, "--json", "--readiness-dir", str(tmp_path)]) == 0
    captured = capsys.readouterr()

    json.loads(captured.out)
    assert len(captured.err.splitlines()) == 3
    assert all(line.startswith("readiness: ") for line in captured.err.splitlines())


def test_cli_says_why_nothing_is_written_for_another_tier(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"

    assert main([str(EXAMPLES / "spam_filter.json"), "--readiness-dir", str(out)]) == 0
    captured = capsys.readouterr()

    assert captured.err == "readiness: not written, the risk tier is minimal_risk, not high_risk\n"
    assert "readiness:" not in captured.out
    assert not out.exists()
    # The strict gate is unchanged by the flag: a prohibited system still exits 1.
    assert (
        main([str(EXAMPLES / "social_scoring.json"), "--strict", "--readiness-dir", str(out)]) == 1
    )
    assert "not written, the risk tier is prohibited" in capsys.readouterr().err


def test_cli_write_error_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")

    code = main([str(EXAMPLES / "cv_screening.json"), "--readiness-dir", str(blocker / "out")])

    assert code == 2
    assert "error: cannot write readiness file: " in capsys.readouterr().err
