"""Inventory batch mode: an inventory CSV in, a portfolio report out.

The classifier stays the source of truth: every row's tier, role, disposition and
obligations must be what the engine and the inventory projection give for that profile,
and the batch mode may add nothing of its own. A row that cannot be classified is
reported and marked for review, never dropped or guessed. The output carries no timestamp
and does not depend on the working directory.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

from eu_ai_act_classifier import SystemProfile, __version__, classify
from eu_ai_act_classifier.artifacts import DRAFT_NOTICE
from eu_ai_act_classifier.cli import main
from eu_ai_act_classifier.dossier import REVIEW_STATUS
from eu_ai_act_classifier.inventory import build_system_inventory, inventory_row
from eu_ai_act_classifier.inventory_csv import (
    LIST_SEPARATOR,
    PORTFOLIO_CSV_COLUMNS,
    PORTFOLIO_FILES,
    PORTFOLIO_SCHEMA,
    InventoryCsvError,
    InventoryCsvRow,
    PortfolioReport,
    _cell_kind,
    _cell_value,
    build_portfolio_report,
    load_row_profile,
    profile_columns,
    read_inventory_csv,
    render_portfolio_csv,
    render_portfolio_markdown,
    write_portfolio,
)
from eu_ai_act_classifier.models import ReviewStatus
from eu_ai_act_classifier.obligation_timeline import obligation_timeline

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SAMPLE = EXAMPLES / "inventory" / "systems.csv"
DOC = ROOT / "docs" / "inventory-mode.md"


def _write(tmp_path: Path, text: str, name: str = "systems.csv") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _example(name: str) -> SystemProfile:
    return SystemProfile.model_validate_json(
        (EXAMPLES / f"{name}.json").read_text(encoding="utf-8")
    )


def _portfolio_for_examples(tmp_path: Path, names: list[str]) -> PortfolioReport:
    rows = "".join(f"{name},{(EXAMPLES / f'{name}.json').as_posix()}\n" for name in names)
    return build_portfolio_report(_write(tmp_path, f"system_id,profile\n{rows}"))


ALL_EXAMPLES = sorted(
    path.stem for path in EXAMPLES.glob("*.json") if path.name != "classification-packet.json"
)


# --- the classifier and the inventory projection are the source of truth -------------


def test_every_example_row_is_what_the_classifier_and_the_inventory_give(tmp_path: Path) -> None:
    portfolio = _portfolio_for_examples(tmp_path, ALL_EXAMPLES)

    assert [system.system_id for system in portfolio.systems] == ALL_EXAMPLES
    for name, system in zip(ALL_EXAMPLES, portfolio.systems, strict=True):
        profile = _example(name)
        report = classify(profile)
        row = inventory_row(profile, report)
        assert system.status == "classified"
        assert system.error is None
        assert system.name == row.name
        assert system.role == row.role == ", ".join(role.value for role in report.roles)
        assert system.risk_tier == row.risk_tier == report.risk_tier.value
        assert system.disposition == row.disposition == report.disposition.value
        assert system.review_status == row.review_status
        assert system.source_manifest_status == row.source_manifest_status
        assert system.next_action == row.next_action
        assert system.open_facts == row.open_facts
        assert system.assessment_date == report.scope.assessment_date
        assert system.obligation_timeline == obligation_timeline(report)
        assert system.obligations == [
            f"{item.article}: {item.title} ({item.applies_to.value})" for item in report.obligations
        ]
        assert len(system.documentation_required) == len(report.documentation_required)
        assert len(system.transparency_obligations) == len(report.transparency_obligations)
        assert system.obligation_items_review_required == sum(
            item.review_status is ReviewStatus.REVIEW_REQUIRED for item in report.obligation_graph
        )
        assert system.application_dates == sorted(
            {item.application_date for item in report.obligation_graph} - {None}
        )


def test_rows_agree_with_the_cockpit_inventory(tmp_path: Path) -> None:
    portfolio = _portfolio_for_examples(tmp_path, ALL_EXAMPLES)
    inventory = build_system_inventory(
        [_example(name) for name in ALL_EXAMPLES], generated_at="2026-01-01T00:00:00+00:00"
    )

    for system, row in zip(portfolio.systems, inventory.systems, strict=True):
        assert (system.name, system.role, system.risk_tier, system.disposition) == (
            row.name,
            row.role,
            row.risk_tier,
            row.disposition,
        )
        assert system.review_status == row.review_status
        assert system.next_action == row.next_action


def test_needs_review_is_the_strict_gate_of_a_single_profile(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    portfolio = _portfolio_for_examples(tmp_path, ALL_EXAMPLES)

    for name, system in zip(ALL_EXAMPLES, portfolio.systems, strict=True):
        strict_exit = main([str(EXAMPLES / f"{name}.json"), "--strict"])
        capsys.readouterr()
        assert system.needs_review is (strict_exit == 1), name
        if system.risk_tier == "prohibited":
            assert system.review_reasons == ["prohibited"]
        elif system.needs_review:
            assert system.review_reasons == ["requires_review"]
        else:
            assert system.review_reasons == []

    summary = portfolio.summary
    assert summary.systems == summary.classified == len(ALL_EXAMPLES)
    assert summary.not_classified == 0
    assert summary.needs_review == sum(system.needs_review for system in portfolio.systems)
    assert sum(summary.by_risk_tier.values()) == len(ALL_EXAMPLES)


def test_report_head_is_draft_and_review_gated() -> None:
    portfolio = build_portfolio_report(SAMPLE)

    assert portfolio.schema_id == PORTFOLIO_SCHEMA
    assert portfolio.draft_notice == DRAFT_NOTICE
    assert portfolio.review_status == REVIEW_STATUS
    assert portfolio.classifier_version == __version__
    assert portfolio.inventory == "systems.csv"
    report = classify(_example("spam_filter"))
    assert portfolio.regulation == report.regulation
    assert portfolio.disclaimer == report.disclaimer


# --- determinism -----------------------------------------------------------------------


def test_same_inventory_same_report_from_any_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = build_portfolio_report(SAMPLE)
    monkeypatch.chdir(tmp_path)
    second = build_portfolio_report(SAMPLE)

    assert first == second
    assert render_portfolio_markdown(first) == render_portfolio_markdown(second)
    assert render_portfolio_csv(first) == render_portfolio_csv(second)
    dumped = first.model_dump_json(by_alias=True)
    # No timestamp and no absolute path: the report says the same thing tomorrow.
    assert set(json.loads(dumped)) == {
        "schema",
        "draft_notice",
        "review_status",
        "inventory",
        "classifier_version",
        "regulation",
        "summary",
        "systems",
        "disclaimer",
    }
    assert str(ROOT) not in dumped
    assert str(ROOT) not in render_portfolio_markdown(first)


def test_rows_keep_the_csv_order(tmp_path: Path) -> None:
    names = ["spam_filter", "credit_scoring", "social_scoring"]

    portfolio = _portfolio_for_examples(tmp_path, names)

    assert [system.system_id for system in portfolio.systems] == names
    assert [system.csv_line for system in portfolio.systems] == [2, 3, 4]
    assert list(portfolio.summary.by_risk_tier) == ["minimal_risk", "high_risk", "prohibited"]


# --- the sample inventory ----------------------------------------------------------------


def test_sample_inventory_mixes_profile_paths_and_profile_columns() -> None:
    rows = read_inventory_csv(SAMPLE)
    portfolio = build_portfolio_report(SAMPLE)

    assert any(row.profile_path for row in rows) and any(row.cells for row in rows)
    assert all(system.status == "classified" for system in portfolio.systems)
    assert {system.needs_review for system in portfolio.systems} == {True, False}
    by_id = {system.system_id: system for system in portfolio.systems}
    assert by_id["sys-001"].name == _example("credit_scoring").name
    assert by_id["sys-006"].name == "Sample X"
    assert by_id["sys-006"].obligation_timeline == obligation_timeline(
        classify(
            SystemProfile(name="Sample X", roles=["provider"], interacts_with_natural_persons=True)
        )
    )


def test_docs_table_is_the_real_output_for_the_sample_inventory() -> None:
    rendered = render_portfolio_markdown(build_portfolio_report(SAMPLE)).splitlines()
    table = [line for line in rendered if line.startswith("|")]
    documented = [
        line for line in DOC.read_text(encoding="utf-8").splitlines() if line.startswith("| ")
    ]

    assert table, "the portfolio has no systems table"
    assert [line for line in documented if line in table] == table, (
        f"{DOC.name}: copy the systems table from "
        "`eu-ai-act-classify --inventory examples/inventory/systems.csv`"
    )


# --- profile columns -------------------------------------------------------------------


def test_every_profile_field_is_a_column_with_a_known_kind() -> None:
    kinds = {name: _cell_kind(name) for name in profile_columns()}

    assert set(kinds) == set(SystemProfile.model_fields)
    assert set(kinds.values()) == {"text", "list", "object", "scalar"}
    assert kinds["name"] == kinds["assessment_date"] == kinds["placing_on_market_date"] == "text"
    assert kinds["roles"] == kinds["prohibited_practices"] == kinds["excluded_use_flags"] == "list"
    assert kinds["derogation"] == kinds["intimate_imagery"] == "object"
    assert kinds["child_sexual_abuse_material"] == "object"
    assert kinds["is_ai_system"] == kinds["training_flops"] == kinds["enterprise_size"] == "scalar"
    assert kinds["annex_iii_area"] == kinds["is_gpai_model"] == "scalar"


def test_cell_values_by_kind() -> None:
    assert _cell_value("name", "123") == "123"
    assert _cell_value("assessment_date", "2027-01-01") == "2027-01-01"
    assert _cell_value("roles", "provider; deployer;") == ["provider", "deployer"]
    assert _cell_value("roles", '["provider", "importer"]') == ["provider", "importer"]
    assert _cell_value("derogation", '{"performs_profiling": true}') == {"performs_profiling": True}
    assert _cell_value("is_ai_system", "null") is None
    assert _cell_value("is_gpai_model", "TRUE") == "TRUE"
    assert _cell_value("training_flops", "1e25") == "1e25"
    assert LIST_SEPARATOR == ";"


def test_inline_row_equals_the_profile_it_spells_out(tmp_path: Path) -> None:
    area = json.loads((EXAMPLES / "credit_scoring.json").read_text(encoding="utf-8"))[
        "annex_iii_area"
    ]
    header = (
        "system_id,name,description,roles,annex_iii_area,is_ai_system,eu_nexus,is_gpai_model,"
        "training_flops,enterprise_size,assessment_date,excluded_use_flags,derogation,"
        "interacts_with_natural_persons"
    )
    row = (
        f'inline-1,Sample X,"Scores, ranks",provider;deployer,{area},TRUE,null,false,1e25,sme,'
        '2027-01-01,"[""free_open_source""]","{""performs_profiling"": true}",yes'
    )
    path = _write(tmp_path, f"{header}\n{row}\n")

    profile = load_row_profile(read_inventory_csv(path)[0], tmp_path)

    expected = SystemProfile.model_validate(
        {
            "name": "Sample X",
            "description": "Scores, ranks",
            "roles": ["provider", "deployer"],
            "annex_iii_area": area,
            "is_ai_system": True,
            "eu_nexus": None,
            "is_gpai_model": False,
            "training_flops": 1e25,
            "enterprise_size": "sme",
            "assessment_date": "2027-01-01",
            "excluded_use_flags": ["free_open_source"],
            "derogation": {"performs_profiling": True},
            "interacts_with_natural_persons": True,
        }
    )
    assert profile == expected
    system = build_portfolio_report(path).systems[0]
    assert system.system_id == "inline-1"
    assert system.risk_tier == classify(expected).risk_tier.value
    assert system.assessment_date == "2027-01-01"


def test_empty_cells_leave_the_profile_defaults(tmp_path: Path) -> None:
    path = _write(tmp_path, "name,roles,is_ai_system,description\nSample X,,,\n")

    profile = load_row_profile(read_inventory_csv(path)[0], tmp_path)

    assert profile == SystemProfile(name="Sample X")


def test_system_id_defaults_to_the_inventory_row_id(tmp_path: Path) -> None:
    path = _write(tmp_path, "name\nSample X Router\n")

    system = build_portfolio_report(path).systems[0]

    profile = SystemProfile(name="Sample X Router")
    assert (
        system.system_id
        == inventory_row(profile, classify(profile)).system_id
        == ("sample-x-router")
    )


def test_profile_path_resolves_against_the_csv_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    nested = tmp_path / "inventory"
    (nested / "profiles").mkdir(parents=True)
    (nested / "profiles" / "one.json").write_text('{"name": "Sample X"}', encoding="utf-8")
    path = _write(nested, "system_id,profile\nA1,profiles/one.json\n")
    monkeypatch.chdir(tmp_path)

    system = build_portfolio_report(path).systems[0]

    assert (system.status, system.name) == ("classified", "Sample X")


def test_profile_file_may_carry_a_schema_reference_and_a_bom(tmp_path: Path) -> None:
    (tmp_path / "one.json").write_text('{"$schema": "x", "name": "Sample X"}', encoding="utf-8")
    path = tmp_path / "systems.csv"
    path.write_bytes(b"\xef\xbb\xbfsystem_id,profile\r\nA1,one.json\r\n\r\n,,\r\n")

    portfolio = build_portfolio_report(path)

    # A spreadsheet's byte order mark, CRLF line ends and blank rows change nothing.
    assert [(s.system_id, s.status, s.csv_line) for s in portfolio.systems] == [
        ("A1", "classified", 2)
    ]


# --- rows that cannot be classified are reported, not dropped --------------------------


def _single(tmp_path: Path, text: str) -> tuple[str, str]:
    system = build_portfolio_report(_write(tmp_path, text)).systems[0]
    assert system.status == "not_classified"
    assert system.needs_review is True
    assert system.review_reasons == ["not_classified"]
    assert system.risk_tier is None and system.obligation_timeline == []
    assert system.error
    return system.system_id, system.error


def test_missing_profile_file_names_the_path_as_given(tmp_path: Path) -> None:
    system_id, error = _single(tmp_path, "system_id,profile\nA1,missing/one.json\n")

    assert system_id == "A1"
    assert error == "cannot read profile 'missing/one.json': No such file or directory"
    assert str(tmp_path) not in error


def test_profile_that_is_not_utf8(tmp_path: Path) -> None:
    (tmp_path / "one.json").write_bytes(b"\xff\xfe\x00")

    _, error = _single(tmp_path, "profile\none.json\n")

    assert error == "profile 'one.json' is not UTF-8 text"


def test_profile_that_is_not_json(tmp_path: Path) -> None:
    (tmp_path / "one.json").write_text("not json", encoding="utf-8")

    system_id, error = _single(tmp_path, "profile\none.json\n")

    assert system_id == "line-2"
    assert error.startswith("invalid system profile 'one.json' (profile: Invalid JSON")


def test_invalid_profile_lists_fields_without_the_submitted_values(tmp_path: Path) -> None:
    (tmp_path / "one.json").write_text(
        '{"name": "Sample X", "roles": ["secret-role"], "assessment_date": "soon", "extra": 1}',
        encoding="utf-8",
    )

    _, error = _single(tmp_path, "profile\none.json\n")

    assert error.startswith("invalid system profile 'one.json' (roles.0: Input should be")
    assert "assessment_date: must be an ISO date in YYYY-MM-DD form" in error
    assert "extra: Extra inputs are not permitted" in error
    assert "secret-role" not in error and "soon" not in error
    assert "Value error" not in error and "pydantic.dev" not in error


def test_inline_row_with_an_invalid_value(tmp_path: Path) -> None:
    _, error = _single(tmp_path, "name,is_gpai_model,roles\nSample X,perhaps,auditor\n")

    assert error.startswith("invalid system profile (")
    assert "is_gpai_model: Input should be a valid boolean" in error
    assert "roles.0: Input should be" in error
    assert "perhaps" not in error and "auditor" not in error


def test_inline_row_without_a_name(tmp_path: Path) -> None:
    _, error = _single(tmp_path, "name,roles\n,provider\n")

    assert error == "invalid system profile (name: Field required)"


@pytest.mark.parametrize(
    ("column", "cell"),
    [("derogation", "performs_profiling"), ("roles", "[provider"), ("intimate_imagery", "{")],
)
def test_inline_cell_that_is_not_valid_json(tmp_path: Path, column: str, cell: str) -> None:
    _, error = _single(tmp_path, f"name,{column}\nSample X,{cell}\n")

    assert error == f"{column}: the cell is not valid JSON"


def test_row_with_a_path_and_profile_columns_is_not_guessed(tmp_path: Path) -> None:
    (tmp_path / "one.json").write_text('{"name": "Sample X"}', encoding="utf-8")

    _, error = _single(tmp_path, "profile,name,roles\none.json,Sample Y,deployer\n")

    assert error == (
        "the row gives a profile path and profile columns (name, roles); give one or the other"
    )


def test_row_with_neither_a_path_nor_profile_columns(tmp_path: Path) -> None:
    system_id, error = _single(tmp_path, "system_id,profile,name\nA1,,\n")

    assert system_id == "A1"
    assert error == "the row gives no profile path and no profile columns"


def test_row_with_more_cells_than_the_header(tmp_path: Path) -> None:
    system_id, error = _single(tmp_path, "system_id,name\nA1,Sample X,stray\n")

    assert system_id == "line-2"
    assert error == "the row has 3 cells, the header 2 columns"


def test_one_bad_row_does_not_stop_the_others(tmp_path: Path) -> None:
    spam = (EXAMPLES / "spam_filter.json").as_posix()
    path = _write(tmp_path, f"system_id,profile\nA1,{spam}\nA2,nowhere.json\nA3,{spam}\n")

    portfolio = build_portfolio_report(path)

    assert [system.status for system in portfolio.systems] == [
        "classified",
        "not_classified",
        "classified",
    ]
    assert portfolio.summary.model_dump() == {
        "systems": 3,
        "classified": 2,
        "not_classified": 1,
        "needs_review": 1,
        "by_risk_tier": {"minimal_risk": 2},
    }
    # A1 and A3 name the same profile under different ids: no duplicate.
    assert portfolio.systems[0].review_reasons == []


def test_duplicate_system_ids_are_marked_for_review(tmp_path: Path) -> None:
    spam = (EXAMPLES / "spam_filter.json").as_posix()
    social = (EXAMPLES / "social_scoring.json").as_posix()
    path = _write(tmp_path, f"system_id,profile\nA1,{spam}\nA1,{social}\nA2,{spam}\n,{spam}\n")

    systems = build_portfolio_report(path).systems

    assert systems[0].review_reasons == ["duplicate_system_id"]
    assert systems[1].review_reasons == ["prohibited", "duplicate_system_id"]
    assert systems[0].needs_review and systems[1].needs_review
    assert (systems[2].needs_review, systems[2].review_reasons) == (False, [])
    # Without a system_id the id comes from the profile name, like the cockpit's.
    profile = _example("spam_filter")
    assert systems[3].system_id == inventory_row(profile, classify(profile)).system_id
    assert systems[3].review_reasons == []


# --- an inventory that cannot be used as a whole ---------------------------------------


def _csv_error(path: Path) -> str:
    with pytest.raises(InventoryCsvError) as excinfo:
        read_inventory_csv(path)
    return str(excinfo.value)


def test_missing_inventory_file(tmp_path: Path) -> None:
    message = _csv_error(tmp_path / "none.csv")

    assert message == "cannot read inventory: No such file or directory"


def test_inventory_that_is_not_utf8(tmp_path: Path) -> None:
    path = tmp_path / "systems.csv"
    path.write_bytes(b"system_id,name\nA1,\xff\xfe\n")

    assert _csv_error(path) == "cannot read inventory: the file is not UTF-8 text"


@pytest.mark.parametrize("text", ["", "\n", " , \n"])
def test_inventory_without_a_header(tmp_path: Path, text: str) -> None:
    assert _csv_error(_write(tmp_path, text)) == "inventory has no header row"


@pytest.mark.parametrize("text", ["system_id,name\n", "system_id,name\n\n,\n"])
def test_inventory_without_a_system_row(tmp_path: Path, text: str) -> None:
    assert _csv_error(_write(tmp_path, text)) == "inventory has no system rows"


def test_semicolon_separated_inventory_gets_a_hint(tmp_path: Path) -> None:
    message = _csv_error(_write(tmp_path, "system_id;name\nA1;Sample X\n"))

    assert message.startswith("inventory header has one column that contains ';'")
    assert "comma-separated" in message


def test_unknown_column_is_refused_so_a_misspelt_field_cannot_drop_out(tmp_path: Path) -> None:
    message = _csv_error(_write(tmp_path, "name,anex_iii_area,owner\nSample X,x,y\n"))

    assert message.startswith("unknown inventory column(s): 'anex_iii_area', 'owner'.")
    assert "--schema profile" in message


def test_repeated_column_is_refused(tmp_path: Path) -> None:
    message = _csv_error(_write(tmp_path, "name,roles,name\nSample X,provider,Sample Y\n"))

    assert message == "repeated inventory column(s): name"


def test_malformed_csv_is_refused(tmp_path: Path) -> None:
    message = _csv_error(_write(tmp_path, 'name,roles\n"Sample X,provider\n'))

    assert message.startswith("inventory is not valid CSV: ")


def test_row_dataclass_defaults() -> None:
    row = InventoryCsvRow(line=2, system_id=None, profile_path=None)

    assert row.cells == {} and row.problem is None
    with pytest.raises(ValueError, match="no profile path and no profile columns"):
        load_row_profile(row, ROOT)


# --- Markdown, JSON and CSV output -----------------------------------------------------


def _mixed(tmp_path: Path) -> PortfolioReport:
    (tmp_path / "pipe.json").write_text(
        json.dumps({"name": "=Sample | X\nline two", "roles": ["provider", "deployer"]}),
        encoding="utf-8",
    )
    lines = [
        "system_id,profile",
        f"A1,{(EXAMPLES / 'credit_scoring.json').as_posix()}",
        f"A2,{(EXAMPLES / 'foundation_model_unknown_compute.json').as_posix()}",
        f"A3,{(EXAMPLES / 'intimate_imagery_generator.json').as_posix()}",
        ",pipe.json",
        "A5,nowhere.json",
        '"-A6 | x",pipe.json',
    ]
    return build_portfolio_report(_write(tmp_path, "\n".join(lines) + "\n"))


def test_markdown_has_a_table_row_and_a_section_per_system(tmp_path: Path) -> None:
    portfolio = _mixed(tmp_path)

    rendered = render_portfolio_markdown(portfolio)
    lines = rendered.splitlines()

    assert lines[0] == "# EU AI Act Portfolio Report"
    assert lines[2] == DRAFT_NOTICE
    assert "- Systems: 6 (classified: 5, not classified: 1)" in lines
    assert f"- Rows that need review: {portfolio.summary.needs_review}" in lines
    assert f"- Review status: {REVIEW_STATUS}" in lines
    table = [line for line in lines if line.startswith("| ")][2:]
    assert len(table) == len(portfolio.systems)
    assert table[0].startswith("| 2 | A1 | provider | high_risk | determined | no | 25 (")
    assert table[4] == "| 6 | A5 |  |  |  | yes: not_classified |  |  |"
    # A pipe or a line break in a name cannot break the table or a heading.
    assert "| 5 | =sample-\\|-x line-two | provider, deployer |" in table[3]
    assert "## -A6 | x" in lines
    assert "- Name: =Sample | X line two" in lines
    sections = [line for line in lines if line.startswith("## ") and line != "## Systems"]
    assert len(sections) == len(portfolio.systems)
    assert lines[-3] == portfolio.regulation
    assert lines[-1] == portfolio.disclaimer
    assert rendered.endswith("\n") and not rendered.endswith("\n\n")


def test_markdown_system_sections_carry_the_obligations_and_their_dates(tmp_path: Path) -> None:
    portfolio = _mixed(tmp_path)
    lines = render_portfolio_markdown(portfolio).splitlines()

    credit = lines[lines.index("## A1") : lines.index("## A2")]
    report = classify(_example("credit_scoring"))
    assert "- Risk tier: high_risk" in credit and "- Role: provider" in credit
    assert "- Needs review: no" in credit
    assert "- Assessment date: not given" in credit
    assert "### Obligations" in credit and "### Documentation To Maintain" in credit
    assert "### Transparency Obligations" not in credit
    assert "### Open Facts" not in credit
    for group in obligation_timeline(report):
        assert f"- {group.application_date}" in credit
    assert sum(line.startswith("  - ") for line in credit) == len(report.obligation_graph)

    gpai = lines[lines.index("## A2") : lines.index("## A3")]
    assert "### Open Facts" in gpai
    assert "- Needs review: yes: requires_review" in gpai
    assert any(line.startswith("- Date open: Turns on a fact") for line in gpai)

    dated = lines[lines.index("## A3") : lines.index("## =sample-|-x line-two")]
    assert "- Assessment date: 2026-12-02" in dated
    assert "- Needs review: yes: prohibited" in dated
    assert any(line.endswith("; applies on the assessment date") for line in dated)

    failed = lines[lines.index("## A5") : lines.index("## -A6 | x")]
    assert failed[2:] == [
        "- CSV line: 6",
        "- Status: not classified",
        "- Needs review: yes: not_classified",
        "- Reason: cannot read profile 'nowhere.json': No such file or directory",
        "",
    ]


def test_markdown_for_a_system_without_obligation_graph_items(tmp_path: Path) -> None:
    path = _write(tmp_path, "name,is_ai_system\nSample X,false\n")

    lines = render_portfolio_markdown(build_portfolio_report(path)).splitlines()

    assert "| 2 | sample-x | provider | outside_scope | determined | no | 0 |  |" in lines
    assert "- No obligation graph items generated for the submitted facts." in lines
    assert "### Obligations" not in lines


def test_json_output_round_trips_and_names_its_schema(tmp_path: Path) -> None:
    portfolio = _mixed(tmp_path)

    payload = json.loads(portfolio.model_dump_json(by_alias=True))

    assert payload["schema"] == PORTFOLIO_SCHEMA
    assert PortfolioReport.model_validate(payload) == portfolio
    assert [system["csv_line"] for system in payload["systems"]] == [2, 3, 4, 5, 6, 7]
    assert payload["systems"][4]["status"] == "not_classified"
    assert payload["systems"][0]["obligation_timeline"][0]["items"][0]["actor"] == "provider"


def test_csv_output_has_a_line_per_obligation_graph_item(tmp_path: Path) -> None:
    portfolio = _mixed(tmp_path)

    rendered = render_portfolio_csv(portfolio)
    rows = list(csv.DictReader(io.StringIO(rendered)))

    assert tuple(rows[0]) == PORTFOLIO_CSV_COLUMNS
    assert "\r" not in rendered
    credit = [row for row in rows if row["system_id"] == "A1"]
    report = classify(_example("credit_scoring"))
    assert [(row["obligation_id"], row["application_date"]) for row in credit] == [
        (item.obligation_id, group.application_date)
        for group in obligation_timeline(report)
        for item in group.items
    ]
    assert {row["risk_tier"] for row in credit} == {"high_risk"}
    assert {row["needs_review"] for row in credit} == {"false"}
    assert {row["applies_on_assessment_date"] for row in credit} == {""}
    noted = {row["obligation_id"]: row["date_note"] for row in credit}
    assert noted["high-risk.provider.40"] == "true" and noted["high-risk.provider.9"] == "false"

    open_dates = [row for row in rows if row["system_id"] == "A2"]
    assert {row["application_date"] for row in open_dates} == {""}
    assert {row["review_reasons"] for row in open_dates} == {"requires_review"}
    dated = [row for row in rows if row["system_id"] == "A3"]
    assert {row["applies_on_assessment_date"] for row in dated} == {"true"}
    assert {row["assessment_date"] for row in dated} == {"2026-12-02"}

    failed = [row for row in rows if row["system_id"] == "A5"]
    assert len(failed) == 1
    assert failed[0]["status"] == "not_classified" and failed[0]["obligation_id"] == ""


def test_csv_output_does_not_let_a_name_run_as_a_formula(tmp_path: Path) -> None:
    rows = list(csv.DictReader(io.StringIO(render_portfolio_csv(_mixed(tmp_path)))))

    names = {row["name"] for row in rows if row["csv_line"] == "5"}
    assert names == {"'=Sample | X\nline two"}
    assert {row["system_id"] for row in rows if row["csv_line"] == "5"} == {
        "'=sample-|-x\nline-two"
    }
    assert {row["system_id"] for row in rows if row["csv_line"] == "7"} == {"'-A6 | x"}


def test_write_portfolio_writes_the_three_files(tmp_path: Path) -> None:
    portfolio = build_portfolio_report(SAMPLE)
    out = tmp_path / "nested" / "out"

    paths = write_portfolio(out, portfolio)

    assert [path.name for path in paths] == list(PORTFOLIO_FILES)
    assert paths[0].read_text(encoding="utf-8") == render_portfolio_markdown(portfolio)
    written = json.loads(paths[1].read_text(encoding="utf-8"))
    assert PortfolioReport.model_validate(written) == portfolio
    assert paths[2].read_bytes() == render_portfolio_csv(portfolio).encode("utf-8")
    again = write_portfolio(out, build_portfolio_report(SAMPLE))
    assert [path.read_bytes() for path in again] == [path.read_bytes() for path in paths]


# --- the CLI ---------------------------------------------------------------------------


def test_cli_prints_the_markdown_portfolio(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--inventory", str(SAMPLE)]) == 0

    captured = capsys.readouterr()
    assert captured.out == render_portfolio_markdown(build_portfolio_report(SAMPLE))
    assert captured.err == ""


def test_cli_json_is_the_portfolio_report(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--inventory", str(SAMPLE), "--json"]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert PortfolioReport.model_validate(payload) == build_portfolio_report(SAMPLE)


def test_cli_strict_exits_1_when_a_row_needs_review(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spam = (EXAMPLES / "spam_filter.json").as_posix()
    clean = _write(tmp_path, f"system_id,profile\nA1,{spam}\n", "clean.csv")
    broken = _write(tmp_path, f"system_id,profile\nA1,{spam}\nA2,nowhere.json\n", "broken.csv")

    assert main(["--inventory", str(clean), "--strict"]) == 0
    assert main(["--inventory", str(SAMPLE), "--strict"]) == 1
    assert main(["--inventory", str(SAMPLE)]) == 0
    capsys.readouterr()

    # A row that cannot be classified is reported, warned about and fails the gate.
    assert main(["--inventory", str(broken)]) == 0
    captured = capsys.readouterr()
    assert captured.err == (
        "warning: broken.csv line 3 not classified: cannot read profile 'nowhere.json': "
        "No such file or directory\n"
    )
    assert "| 3 | A2 |  |  |  | yes: not_classified |  |  |" in captured.out
    assert main(["--inventory", str(broken), "--strict"]) == 1


def test_cli_portfolio_dir_writes_files_and_names_them(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"

    assert main(["--inventory", str(SAMPLE), "--portfolio-dir", str(out)]) == 0
    captured = capsys.readouterr()

    names = [f"portfolio: {out / name}" for name in PORTFOLIO_FILES]
    assert captured.out.splitlines()[-3:] == names
    assert sorted(path.name for path in out.iterdir()) == sorted(PORTFOLIO_FILES)

    assert main(["--inventory", str(SAMPLE), "--portfolio-dir", str(out), "--json"]) == 0
    captured = capsys.readouterr()
    # The JSON on stdout stays parseable: the paths go to stderr.
    json.loads(captured.out)
    assert captured.err.splitlines() == names


def test_cli_portfolio_write_error_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")

    assert main(["--inventory", str(SAMPLE), "--portfolio-dir", str(blocker / "out")]) == 2
    assert "error: cannot write portfolio: " in capsys.readouterr().err


def test_cli_unusable_inventory_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--inventory", str(tmp_path / "none.csv")]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "error: cannot read inventory: No such file or directory\n"

    assert main(["--inventory", str(_write(tmp_path, "name,owner\nSample X,y\n"))]) == 2
    assert capsys.readouterr().err.startswith("error: unknown inventory column(s): 'owner'.")


@pytest.mark.parametrize(
    ("extra", "named"),
    [
        (["--advisory"], "--advisory"),
        (["--sources"], "--sources"),
        (["--timeline"], "--timeline"),
        (["--artifact", "fria", "--artifacts-dir", "out"], "--artifact, --artifacts-dir"),
        (["--dossier-dir", "out"], "--dossier-dir"),
        (["--readiness-dir", "out"], "--readiness-dir"),
        (["--format", "docx"], "--format"),
    ],
)
def test_cli_inventory_refuses_single_system_flags(
    extra: list[str], named: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--inventory", str(SAMPLE), *extra]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"error: --inventory cannot be combined with {named}\n"


def test_cli_inventory_and_a_profile_argument_do_not_mix(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([str(EXAMPLES / "spam_filter.json"), "--inventory", str(SAMPLE)]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: --inventory takes the systems from the CSV")


def test_cli_portfolio_dir_needs_the_inventory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main([str(EXAMPLES / "spam_filter.json"), "--portfolio-dir", str(tmp_path / "out")])

    assert code == 2
    assert capsys.readouterr().err == "error: --portfolio-dir requires --inventory\n"
    assert not (tmp_path / "out").exists()
