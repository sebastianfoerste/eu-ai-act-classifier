"""One fixture set, every surface: the CLI, the playground, the MCP tools and the local API.

``examples/*.json`` are the shared fixtures. For each of them, with and without the
advisory notes, the report and the text a user gets from the playground, from the MCP
server and from the local API must be the ones the CLI prints. An invalid profile must be
refused by all of them, for the same fields.

Every surface is entered where a user enters it: the CLI and the local API through their
``main``, the MCP server through a tool call, and the playground through the files the
page loads, which are the committed wheel and ``docs/playground/classify.py``, in a Python
process of their own. A wheel that is not rebuilt after a rule change therefore shows up
here as a different result; ``uv run python scripts/build_playground.py`` rebuilds it.
"""

from __future__ import annotations

import asyncio
import io
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import pytest

from eu_ai_act_classifier import local_api
from eu_ai_act_classifier.cli import main as cli_main
from eu_ai_act_classifier.mcp_server import build_server

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
PLAYGROUND = ROOT / "docs" / "playground"
FIXTURES = {
    path.stem: json.loads(path.read_text(encoding="utf-8"))
    for path in sorted(EXAMPLES.glob("*.json"))
    # Not a SystemProfile: the classification packet the examples README describes.
    if path.name != "classification-packet.json"
}
# Profiles every surface refuses, with the fields at fault.
INVALID: dict[str, tuple[dict[str, Any], set[str]]] = {
    "missing_name": ({"roles": ["provider"]}, {"name"}),
    # A misspelt field name. The value names no Annex III point: docs/coverage.md lists every
    # test file that quotes one, and a refused profile exercises none.
    "unknown_field": ({"name": "Sample X", "is_gpai_modell": True}, {"is_gpai_modell"}),
    "unknown_values": (
        {"name": "Sample X", "roles": ["provider", "auditor"], "annex_iii_area": "III.9"},
        {"roles.1", "annex_iii_area"},
    ),
    "not_a_date": ({"name": "Sample X", "assessment_date": "soon"}, {"assessment_date"}),
    "null_for_a_plain_boolean": ({"name": "Sample X", "is_gpai_model": None}, {"is_gpai_model"}),
}

# Runs in a separate process: the wheel comes first on sys.path, so the bridge imports the
# package the browser installs and not the working tree. The script checks that it did.
PLAYGROUND_RUN = """
import json, runpy, sys
wheel, bridge = sys.argv[1:]
sys.path.insert(0, wheel)
import eu_ai_act_classifier
assert eu_ai_act_classifier.__file__.startswith(wheel), eu_ai_act_classifier.__file__
classify_profile = runpy.run_path(bridge)["classify_profile"]
calls = json.load(sys.stdin)
print(json.dumps([json.loads(classify_profile(text, advisory)) for text, advisory in calls]))
"""


def _dump(report: object) -> str:
    """A report as JSON text, so that two reports are equal in key order as well."""

    return json.dumps(report, ensure_ascii=False)


@lru_cache(maxsize=1)
def _playground_results() -> dict[tuple[str, bool], dict[str, Any]]:
    """The playground's answer for every fixture, valid and invalid, from one process."""

    keys = [(name, advisory) for name in FIXTURES for advisory in (False, True)]
    keys += [(name, False) for name in INVALID]
    profiles = {**FIXTURES, **{name: profile for name, (profile, _) in INVALID.items()}}
    (wheel,) = PLAYGROUND.glob("*.whl")
    run = subprocess.run(
        [sys.executable, "-I", "-c", PLAYGROUND_RUN, str(wheel), str(PLAYGROUND / "classify.py")],
        input=json.dumps([(json.dumps(profiles[name]), advisory) for name, advisory in keys]),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert run.returncode == 0, run.stderr
    return dict(zip(keys, json.loads(run.stdout), strict=True))


def _cli(capsys: pytest.CaptureFixture[str], name: str, *flags: str) -> str:
    assert cli_main([str(EXAMPLES / f"{name}.json"), *flags]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    return captured.out


@lru_cache(maxsize=1)
def _mcp_server() -> Any:
    return build_server()


def _mcp_text(tool: str, profile: dict[str, Any], advisory: bool) -> str:
    """The text block a tool call returns; the JSON report for ``classify_ai_system``."""

    pytest.importorskip("mcp.server.fastmcp")
    result = asyncio.run(
        _mcp_server().call_tool(tool, {"profile": profile, "include_advisory": advisory})
    )
    # mcp 1.30 returns (content blocks, structured output); earlier 1.x the blocks alone.
    blocks = result[0] if isinstance(result, tuple) else result
    return blocks[0].text


def _local_api(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    profile: dict[str, Any],
    advisory: bool,
) -> tuple[int, str, str]:
    payload = json.dumps({"profile": profile, "include_advisory": advisory})
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    code = local_api.main(["classify"])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_the_surfaces_share_one_fixture_set() -> None:
    samples = json.loads((PLAYGROUND / "samples.json").read_text(encoding="utf-8"))["profiles"]
    goldens = {
        path.name.removesuffix(".cli-golden.json")
        for path in (ROOT / "tests" / "goldens").glob("*.cli-golden.json")
    }

    assert len(FIXTURES) >= 19
    assert set(samples) == set(FIXTURES) == goldens


@pytest.mark.parametrize("advisory", [False, True], ids=["binding", "advisory"])
@pytest.mark.parametrize("name", FIXTURES)
def test_the_playground_gives_the_cli_report_and_text(
    name: str, advisory: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    flags = ["--advisory"] if advisory else []

    result = _playground_results()[(name, advisory)]

    assert _dump(result["report"]) == _dump(json.loads(_cli(capsys, name, "--json", *flags)))
    assert result["text"] + "\n" == _cli(capsys, name, *flags)


@pytest.mark.parametrize("advisory", [False, True], ids=["binding", "advisory"])
@pytest.mark.parametrize("name", FIXTURES)
def test_the_mcp_tools_give_the_cli_report_and_text(
    name: str, advisory: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    flags = ["--advisory"] if advisory else []

    report = json.loads(_mcp_text("classify_ai_system", FIXTURES[name], advisory))
    text = _mcp_text("classify_ai_system_text", FIXTURES[name], advisory)

    assert _dump(report) == _dump(json.loads(_cli(capsys, name, "--json", *flags)))
    assert text + "\n" == _cli(capsys, name, *flags)


@pytest.mark.parametrize("advisory", [False, True], ids=["binding", "advisory"])
@pytest.mark.parametrize("name", FIXTURES)
def test_the_local_api_gives_the_cli_report(
    name: str,
    advisory: bool,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    flags = ["--advisory"] if advisory else []

    code, out, err = _local_api(monkeypatch, capsys, FIXTURES[name], advisory)

    assert (code, err) == (0, "")
    assert _dump(json.loads(out)) == _dump(json.loads(_cli(capsys, name, "--json", *flags)))


@pytest.mark.parametrize("name", INVALID)
def test_every_surface_refuses_an_invalid_profile_for_the_same_fields(
    name: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile, fields = INVALID[name]
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile), encoding="utf-8")

    assert cli_main([str(path), "--json"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    lines = captured.err.splitlines()
    assert lines[0] == "error: invalid SystemProfile:"
    assert {line.strip().split(": ")[0] for line in lines[1:]} == fields

    result = _playground_results()[(name, False)]
    assert set(result) == {"errors"}
    assert {error["loc"] for error in result["errors"]} == fields

    code, out, err = _local_api(monkeypatch, capsys, profile, False)
    assert (code, out) == (2, "")
    message = json.loads(err)["error"].splitlines()
    # One line per field and one, indented, per reason, after the header.
    assert {line for line in message[1:] if not line.startswith("  ")} == fields


@pytest.mark.parametrize("tool", ["classify_ai_system", "classify_ai_system_text"])
@pytest.mark.parametrize("name", INVALID)
def test_the_mcp_tools_refuse_an_invalid_profile_for_the_same_fields(name: str, tool: str) -> None:
    pytest.importorskip("mcp.server.fastmcp")
    from mcp.server.fastmcp.exceptions import ToolError

    profile, fields = INVALID[name]

    with pytest.raises(ToolError) as excinfo:
        asyncio.run(_mcp_server().call_tool(tool, {"profile": profile}))

    # The SDK validates the typed `profile` argument, so each location starts with it.
    errors = excinfo.value.__cause__.errors()
    assert {".".join(str(part) for part in error["loc"][1:]) for error in errors} == fields
    assert {error["loc"][0] for error in errors} == {"profile"}
