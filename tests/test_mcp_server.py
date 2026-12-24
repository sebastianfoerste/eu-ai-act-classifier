from __future__ import annotations

import asyncio
import json
import re
import shlex
import sys
import tomllib
import types
from pathlib import Path
from typing import Any

import pydantic
import pytest

from eu_ai_act_classifier import SystemProfile, classify, mcp_server, render_report
from eu_ai_act_classifier.intake import BLOCK, QUESTIONS
from eu_ai_act_classifier.models import (
    AnnexIII,
    ClassificationReport,
    Derogation,
    Disposition,
    ProhibitedPractice,
    RiskTier,
    Role,
)

ROOT = Path(__file__).resolve().parents[1]
PIP_COMMAND = "pip install 'eu-ai-act-classifier[mcp]'"
UVX_COMMAND = "uvx --python 3.13 --from 'eu-ai-act-classifier[mcp]' eu-ai-act-classifier-mcp"
CLONE_COMMAND = "uv run --extra mcp eu-ai-act-classifier-mcp"
EU_REG_MCP_COMMAND = "uvx --python 3.13 --from 'eu-reg-mcp[lint,classify]' eu-reg-mcp"
PROFILE = {"name": "SpamShield"}


def _exit_message(
    monkeypatch: pytest.MonkeyPatch, fastmcp: types.ModuleType | None, installed_mcp: str | None
) -> str:
    # None in sys.modules makes the import raise ModuleNotFoundError, as it does without mcp
    # and under mcp 2.x; a module without FastMCP raises a plain ImportError instead.
    monkeypatch.setitem(sys.modules, "mcp.server.fastmcp", fastmcp)
    monkeypatch.setattr(mcp_server, "_installed_mcp_version", lambda: installed_mcp)
    with pytest.raises(SystemExit) as excinfo:
        mcp_server.build_server()
    message = excinfo.value.code
    assert isinstance(message, str)
    return message


def _server() -> Any:
    # The hint tests run without mcp; the server tests skip unless a compatible mcp is
    # installed. Run them all with `uv run --extra dev --extra mcp pytest`.
    pytest.importorskip("mcp.server.fastmcp")
    return mcp_server.build_server()


@pytest.mark.parametrize("installed_mcp", [None, "2.3.0"])
def test_hint_gives_the_pypi_and_clone_commands(
    monkeypatch: pytest.MonkeyPatch, installed_mcp: str | None
) -> None:
    message = _exit_message(monkeypatch, None, installed_mcp)

    assert f"needs {mcp_server.MCP_REQUIREMENT}" in message
    for command in (PIP_COMMAND, UVX_COMMAND, CLONE_COMMAND):
        assert f"  {command}" in message.splitlines()
    assert "pip install -e" not in message


def test_hint_says_the_extra_is_missing_when_mcp_is_not_installed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    message = _exit_message(monkeypatch, None, None)

    assert message.startswith("The MCP extra is not installed.\n")


def test_hint_names_an_incompatible_mcp_instead_of_a_missing_extra(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    message = _exit_message(monkeypatch, None, "2.3.0")

    assert message.startswith("mcp 2.3.0 is installed, but mcp.server.fastmcp could not be")
    assert "not installed" not in message


def test_hint_covers_import_errors_other_than_a_missing_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    message = _exit_message(monkeypatch, types.ModuleType("mcp.server.fastmcp"), "1.30.0")

    assert message.startswith("mcp 1.30.0 is installed")
    assert "cannot import name 'FastMCP'" in message
    assert PIP_COMMAND in message


@pytest.mark.parametrize("installed_mcp", [None, "1.1.0", "1.30.0", "2.3.0"])
def test_hint_recommends_eu_reg_mcp_for_claude(
    monkeypatch: pytest.MonkeyPatch, installed_mcp: str | None
) -> None:
    message = _exit_message(monkeypatch, None, installed_mcp)

    assert "For Claude Code or Claude Desktop, use eu-reg-mcp instead." in message
    assert f"  {EU_REG_MCP_COMMAND}" in message.splitlines()


def test_requirement_in_the_hint_matches_the_mcp_extra() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

    assert pyproject["project"]["optional-dependencies"]["mcp"] == [mcp_server.MCP_REQUIREMENT]
    assert "eu-ai-act-classifier-mcp" in pyproject["project"]["scripts"]


def test_docs_give_the_eu_reg_mcp_and_clone_commands_in_the_hint() -> None:
    assert mcp_server.EU_REG_MCP_COMMAND == EU_REG_MCP_COMMAND
    for doc in ("README.md", "docs/mcp-configuration-guide.md", "docs/surfaces.md"):
        assert EU_REG_MCP_COMMAND in (ROOT / doc).read_text(encoding="utf-8"), doc
    for doc in ("docs/mcp-configuration-guide.md", "docs/surfaces.md"):
        assert CLONE_COMMAND in (ROOT / doc).read_text(encoding="utf-8"), doc


def test_guide_gives_the_eu_reg_mcp_command_on_its_own_and_as_claude_desktop_args() -> None:
    guide = (ROOT / "docs/mcp-configuration-guide.md").read_text(encoding="utf-8")
    program, *args = shlex.split(EU_REG_MCP_COMMAND)

    assert EU_REG_MCP_COMMAND in guide.splitlines()
    assert f'"command": "{program}", "args": {json.dumps(args)}' in guide


def test_server_exposes_both_classification_tools() -> None:
    tools = asyncio.run(_server().list_tools())

    assert {tool.name for tool in tools} == {"classify_ai_system", "classify_ai_system_text"}


def test_classify_tool_description_names_the_date_and_section_fields() -> None:
    tools = {tool.name: tool for tool in asyncio.run(_server().list_tools())}
    description = tools["classify_ai_system"].description

    for field in ("annex_i_section", "placing_on_market_date", "gpai_model_placing_on_market_date"):
        assert field in description


# The rules both tool descriptions carry on filling a profile, one numbered item each.
TOOLS = ("classify_ai_system", "classify_ai_system_text")
SNAKE_CASE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")
BACKTICKED = re.compile(r"`([^`]+)`")


def _rule(number: int) -> str:
    match = re.search(rf"^{number}\. (.*?)(?=^\d+\. |\Z)", mcp_server.PROFILE_RULES, re.M | re.S)
    assert match, f"PROFILE_RULES has no rule {number}"
    return " ".join(match.group(1).split())


def _intake_policy(field: str) -> Any:
    """What the guided intake does with "I don't know" for the question on `field`."""
    (question,) = [
        q
        for q in QUESTIONS
        if q.get("field") == field
        or (q["kind"] == "flags" and field in [option["field"] for option in q["options"]])
    ]
    return question["unknown"]


def _classify(**facts: Any) -> ClassificationReport:
    return classify(SystemProfile.model_validate({**PROFILE, **facts}))


@pytest.mark.parametrize("tool", TOOLS)
def test_both_tool_descriptions_carry_the_profile_rules(tool: str) -> None:
    tools = {t.name: t for t in asyncio.run(_server().list_tools())}

    assert mcp_server.PROFILE_RULES in tools[tool].description


@pytest.mark.parametrize(
    ("number", "instruction"),
    [
        (1, "Use only facts the user stated."),
        (2, "`annex_iii_area` is the listed Annex III use the system itself performs."),
        (2, 'Set "III.unsure" when the point is unclear'),
        (3, "Never assert `prohibited_practices` or a `derogation` fact on the user's behalf."),
        (4, "Before calling, ask the user about each one still open"),
        (5, "when the user does not know."),
        (6, "Relay every entry of `open_questions`"),
    ],
)
def test_each_rule_tells_the_agent_what_to_do(number: int, instruction: str) -> None:
    assert instruction in _rule(number)


def test_descriptions_stay_short_enough_to_be_read_whole() -> None:
    # A client may cut a long description, and the last rule matters as much as the first.
    for text in (mcp_server.CLASSIFY_DESCRIPTION, mcp_server.CLASSIFY_TEXT_DESCRIPTION):
        assert len(text) <= 2048, len(text)


def test_descriptions_name_only_existing_fields() -> None:
    known = {
        *SystemProfile.model_fields,
        *Derogation.model_fields,
        *ClassificationReport.model_fields,
        *[d.value for d in Disposition],
        *TOOLS,
    }
    for text in (mcp_server.CLASSIFY_DESCRIPTION, mcp_server.CLASSIFY_TEXT_DESCRIPTION):
        named = SNAKE_CASE.findall(text)
        assert named
        assert set(named) <= known, sorted(set(named) - known)


def test_rule_on_annex_iii_gives_the_value_for_an_unclear_point() -> None:
    rule = _rule(2)
    unsure = re.search(r'"(III\.[^"]+)"', rule)
    assert unsure and "`annex_iii_area`" in rule
    assert "Working in a listed sector does not by itself meet a point" in rule

    assert AnnexIII(unsure.group(1)) is AnnexIII.UNSURE
    assert _intake_policy("annex_iii_area") == {"value": unsure.group(1)}
    report = _classify(annex_iii_area=unsure.group(1))
    assert "treats the system as high-risk and sends it to review" in rule
    assert (report.risk_tier, report.disposition) == (RiskTier.HIGH, Disposition.REQUIRES_REVIEW)
    # Null, by contrast, is read as "no listed use" and raises no question.
    assert "null means that no listed use applies" in rule
    assert _classify(annex_iii_area=None).disposition is Disposition.DETERMINED


def test_rule_on_prohibited_practices_and_derogation_facts_states_their_defaults() -> None:
    rule = _rule(3)
    assert "`prohibited_practices`" in rule and "`derogation`" in rule
    assert rule.startswith("Never assert") and "Ask the user" in rule
    assert "an empty list and an omitted fact both mean that none applies" in rule
    profile = SystemProfile(**PROFILE)
    assert profile.prohibited_practices == []
    assert not any(profile.derogation.model_dump().values())
    # The guided intake does not let "I don't know" pass on these facts either.
    assert _intake_policy("prohibited_practices") == BLOCK
    for fact in Derogation.model_fields:
        assert _intake_policy(f"derogation.{fact}") == BLOCK, fact


def test_rule_on_plain_booleans_names_every_one_and_their_value_when_omitted() -> None:
    rule = _rule(4)
    named = BACKTICKED.findall(rule)
    plain = [name for name, field in SystemProfile.model_fields.items() if field.annotation is bool]
    # ADR 0007 proposes to make some of these nullable. The list then changes with the model.
    assert sorted(named) == sorted(plain)
    assert "is false when it is left out" in rule
    profile = SystemProfile(**PROFILE)
    for name in named:
        assert getattr(profile, name) is False, name
        assert _intake_policy(name) == BLOCK, name
        with pytest.raises(pydantic.ValidationError):
            SystemProfile.model_validate({**PROFILE, name: None})


def test_rule_on_null_covers_the_nullable_booleans_with_another_default() -> None:
    rule = _rule(5)
    named = BACKTICKED.findall(rule)
    defaults = {
        name: field.default
        for name, field in SystemProfile.model_fields.items()
        if field.annotation == bool | None and field.default is not None
    }
    assert sorted(named) == sorted(defaults)
    assert "the first two are true and the others are false" in rule
    # The guide gives this rule, the one that names values, in the same words.
    assert f"- {rule}\n" in (ROOT / "docs/mcp-configuration-guide.md").read_text(encoding="utf-8")
    assert [defaults[name] for name in named] == [True, True, False, False, False]
    # An explicit null is the "I don't know" answer of the guided intake, and it goes to review.
    # The engine reads the last three only on their own route.
    annex_i_route = {
        "annex_i_safety_component": True,
        "annex_i_third_party_assessment": True,
        "annex_i_legislation": "I.A.11",
    }
    routes: list[dict[str, Any]] = [{}, {}, {"annex_iii_area": "III.5.b"}]
    routes += [annex_i_route, annex_i_route]
    for name, facts in zip(named, routes, strict=True):
        assert _intake_policy(name) == {"value": None}, name
        assert _classify(**facts).disposition is Disposition.DETERMINED
        assert _classify(**facts, **{name: None}).disposition is Disposition.REQUIRES_REVIEW, name


def test_rule_on_the_answer_names_the_open_questions_in_both_outputs() -> None:
    rule = _rule(6)
    report = _classify(is_ai_system=None)
    assert report.open_questions
    assert "`open_questions`" in rule
    heading = re.search(r'"([^"]+)"', rule)
    assert heading and f"{heading.group(1)}:" in render_report(report).splitlines()
    assert "`requires_review`" in rule and report.disposition.value == "requires_review"


def test_profile_rules_repeat_no_question_of_the_guided_intake() -> None:
    # ADR 0001: the wording of each question stays in intake.py.
    rules = " ".join(mcp_server.PROFILE_RULES.split())
    for question in QUESTIONS:
        assert question["title"] not in rules, question["id"]
        assert question.get("hint", question["title"]) not in rules, question["id"]


def _example(name: str) -> dict[str, Any]:
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))


# One profile per outcome; the expected report always comes from the engine.
TOOL_PROFILES = [
    pytest.param(PROFILE, id="minimal"),
    pytest.param(_example("social_scoring"), id="social_scoring"),
    pytest.param(_example("cv_screening"), id="cv_screening"),
    pytest.param(_example("ambiguous_use_case"), id="ambiguous_use_case"),
    pytest.param(_example("support_chatbot"), id="support_chatbot"),
    pytest.param(_example("spam_filter"), id="spam_filter"),
]


def _call(tool: str, arguments: dict[str, Any]) -> tuple[Any, Any]:
    # mcp 1.30 returns (content blocks, structured output); earlier 1.x the blocks alone.
    result = asyncio.run(_server().call_tool(tool, arguments))
    return result if isinstance(result, tuple) else (result, None)


@pytest.mark.parametrize("include_advisory", [False, True])
@pytest.mark.parametrize("profile", TOOL_PROFILES)
def test_classify_ai_system_returns_the_engine_report(
    profile: dict[str, Any], include_advisory: bool
) -> None:
    expected = classify(
        SystemProfile.model_validate(profile), include_advisory=include_advisory
    ).model_dump(mode="json")

    blocks, structured = _call(
        "classify_ai_system", {"profile": profile, "include_advisory": include_advisory}
    )

    assert expected["system"] == profile["name"]
    assert json.loads(blocks[0].text) == expected
    if structured is not None:
        assert structured == expected


@pytest.mark.parametrize("profile", TOOL_PROFILES)
def test_classify_ai_system_text_returns_the_rendered_report(profile: dict[str, Any]) -> None:
    expected = render_report(classify(SystemProfile.model_validate(profile)))

    blocks, _structured = _call("classify_ai_system_text", {"profile": profile})

    assert profile["name"] in expected
    assert blocks[0].text == expected


@pytest.mark.parametrize("tool", ["classify_ai_system", "classify_ai_system_text"])
def test_invalid_profile_is_rejected_with_a_tool_error_naming_the_field(tool: str) -> None:
    server = _server()
    from mcp.server.fastmcp.exceptions import ToolError

    with pytest.raises(ToolError, match=f"^Error executing tool {tool}: ") as excinfo:
        asyncio.run(server.call_tool(tool, {"profile": {**PROFILE, "roles": "bogus"}}))

    # The SDK validates the typed `profile` argument before the tool runs; pydantic puts
    # each failing field on its own line of the message.
    assert "profile.roles" in str(excinfo.value).splitlines()
    cause = excinfo.value.__cause__
    assert isinstance(cause, pydantic.ValidationError)
    assert [error["loc"] for error in cause.errors()] == [("profile", "roles")]


@pytest.mark.parametrize("tool", ["classify_ai_system", "classify_ai_system_text"])
def test_tools_carry_read_only_annotations(tool: str) -> None:
    tools = {t.name: t for t in asyncio.run(_server().list_tools())}
    annotations = tools[tool].annotations

    assert annotations is not None
    assert annotations.readOnlyHint is True
    assert annotations.destructiveHint is False
    assert annotations.idempotentHint is True
    assert annotations.openWorldHint is False


@pytest.mark.parametrize("tool", ["classify_ai_system", "classify_ai_system_text"])
def test_tool_input_schema_is_the_profile_schema_with_its_enums(tool: str) -> None:
    tools = {t.name: t for t in asyncio.run(_server().list_tools())}
    schema = tools[tool].inputSchema
    defs = schema["$defs"]

    assert schema["properties"]["profile"] == {"$ref": "#/$defs/SystemProfile"}
    assert "profile" in schema["required"]
    assert set(defs["SystemProfile"]["properties"]) == set(SystemProfile.model_fields)
    assert defs["ProhibitedPractice"]["enum"] == [p.value for p in ProhibitedPractice]
    assert "5.1.ba" in defs["ProhibitedPractice"]["enum"]
    assert defs["AnnexIII"]["enum"] == [a.value for a in AnnexIII]
    assert defs["Role"]["enum"] == [r.value for r in Role]
    placing = defs["SystemProfile"]["properties"]["placing_on_market_date"]
    assert "first unit" in placing["description"]


def test_profile_given_as_a_json_string_is_accepted() -> None:
    expected = classify(SystemProfile.model_validate(PROFILE)).model_dump(mode="json")

    blocks, _structured = _call("classify_ai_system", {"profile": json.dumps(PROFILE)})

    assert json.loads(blocks[0].text) == expected
