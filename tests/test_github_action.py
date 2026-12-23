"""The composite action: its metadata and pins, and the gate step run as a runner runs it.

The step's own shell line and environment come from action.yml. Only uvx is a stub: it starts
this interpreter for `python`, and runs the working copy's CLI in place of the released
package. .github/workflows/action-smoke.yml runs the action itself on a GitHub-hosted runner.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

import block_yaml
from eu_ai_act_classifier import SystemProfile, classify, render_report

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "action.yml"
GUIDE = ROOT / "docs" / "github-action.md"
WORKFLOWS = ROOT / ".github" / "workflows"
USES = re.compile(r"^\s*(?:- )?uses: +(\S+)(?: +# (v[\d.]+))?$", re.M)
PINNED = re.compile(r"([\w.-]+/[\w./-]+)@([0-9a-f]{40})")
VERSION = "0.4.0"

# `uvx python` starts Python itself. Like uvx, the stub exits 1 for a version it cannot install.
# CRASH names the last argument of a call that ends without a report or a message.
STUB_UVX = """#!{python}
import json, os, sys
if sys.argv[1:4] == ["--python", "3.13", "python"]:
    os.execv(sys.executable, [sys.executable, *sys.argv[4:]])
with open({calls!r}, "a") as handle:
    handle.write(json.dumps(sys.argv[1:]) + "\\n")
assert sys.argv[1:4] == ["--python", "3.13", "--from"], sys.argv
assert sys.argv[5] == "eu-ai-act-classify", sys.argv
if sys.argv[4] != "eu-ai-act-classifier=={version}":
    sys.exit("No solution found when resolving tool dependencies")
if sys.argv[-1] == os.environ.get("CRASH"):
    sys.exit(3)
from eu_ai_act_classifier.cli import main
sys.exit(main(sys.argv[6:]))
"""


def _action() -> dict[str, Any]:
    return block_yaml.load(ACTION.read_text(encoding="utf-8"))


def _step(step_id: str) -> dict[str, Any]:
    (step,) = [step for step in _action()["runs"]["steps"] if step.get("id") == step_id]
    return step


@dataclass(frozen=True)
class Gate:
    code: int
    log: str
    summary: str
    # The step output that action.yml uploads from; empty, it skips the upload.
    outputs: str
    reports: dict[str, dict[str, Any]]
    calls: list[list[str]]


class Runner:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.workspace = tmp / "workspace"
        self.workspace.mkdir()
        self.calls = tmp / "calls.jsonl"
        self.uvx = tmp / "uvx"
        self.uvx.write_text(
            STUB_UVX.format(python=sys.executable, calls=str(self.calls), version=VERSION)
        )
        self.uvx.chmod(0o755)

    def profile(self, path: str, **facts: Any) -> dict[str, Any]:
        profile = {"name": "SpamShield", **facts}
        self.write(path, json.dumps(profile).encode())
        return profile

    def write(self, path: str, content: bytes) -> None:
        (self.workspace / path).parent.mkdir(parents=True, exist_ok=True)
        (self.workspace / path).write_bytes(content)

    def run(self, profiles: str, version: str = VERSION, **job_env: str) -> Gate:
        step = _step("gate")
        values = {
            "inputs.profiles": profiles,
            "inputs.version": version,
            "steps.uv.outputs.uvx-path": str(self.uvx),
        }
        env = {
            name: values[expression[len("${{ ") : -len(" }}")]]
            for name, expression in step["env"].items()
        }
        summary, output = self.tmp / "summary.md", self.tmp / "output"
        summary.write_text("")
        output.write_text("")
        run = subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", step["run"]],
            cwd=self.workspace,
            env={
                **job_env,
                "PATH": "/usr/bin:/bin",
                "GITHUB_ACTION_PATH": str(ROOT),
                "GITHUB_STEP_SUMMARY": str(summary),
                "GITHUB_OUTPUT": str(output),
                "RUNNER_TEMP": str(self.tmp),
                **env,
            },
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert run.stderr == ""
        folder = re.fullmatch(r"reports=(.+)\n", output.read_text(encoding="utf-8"))
        return Gate(
            code=run.returncode,
            log=run.stdout,
            summary=summary.read_text(encoding="utf-8"),
            outputs=output.read_text(encoding="utf-8"),
            reports={
                file.name: json.loads(file.read_text(encoding="utf-8"))
                for file in (Path(folder.group(1)).iterdir() if folder else [])
            },
            calls=[json.loads(line) for line in self.calls.read_text().splitlines()]
            if self.calls.exists()
            else [],
        )


@pytest.fixture
def runner(tmp_path: Path) -> Runner:
    return Runner(tmp_path)


def _live_commands(log: str) -> list[str]:
    """The workflow commands GitHub acts on: none between stop-commands and its token."""
    live, token = [], None
    for line in log.splitlines():
        if token:
            token = None if line == f"::{token}::" else token
        elif line.startswith("::stop-commands::"):
            token = line.removeprefix("::stop-commands::")
        elif line.lstrip().startswith(("::", "##[")):
            live.append(line)
    assert token is None, "workflow commands stay stopped"
    return live


# --- metadata ------------------------------------------------------------------------------


def test_action_is_composite_and_takes_profiles_and_a_version_without_default() -> None:
    action = _action()

    assert action["name"] == "EU AI Act classification gate"
    assert action["runs"]["using"] == "composite"
    assert {name: value.get("default") for name, value in action["inputs"].items()} == {
        "profiles": None,
        "version": None,
        "artifact-name": "eu-ai-act-classification",
    }
    for name in ("profiles", "version"):
        assert action["inputs"][name]["required"] == "true"


def test_inputs_reach_shell_steps_only_through_env() -> None:
    shell_steps = [step for step in _action()["runs"]["steps"] if "run" in step]

    assert [step["id"] for step in shell_steps] == ["gate"]
    for step in shell_steps:
        assert "${{" not in step["run"]
        assert step["shell"] == "bash"
    assert (ROOT / "scripts" / "github_action.py").is_file()


def test_the_step_never_takes_python_from_the_checkout() -> None:
    # `uv run`, also with --no-project or --isolated, starts the python of a .venv in the
    # working directory, so a checkout could bring its own interpreter. `uvx python` does not.
    # -I keeps the modules of the checkout and PYTHONPATH out of the script as well.
    assert _step("gate")["run"] == (
        '"$GATE_UVX" --python 3.13 python -I -X utf8 "$GITHUB_ACTION_PATH/scripts/github_action.py"'
    )


@pytest.mark.parametrize("path", [ACTION, *sorted(WORKFLOWS.glob("*.yml"))], ids=lambda p: p.name)
def test_actions_are_pinned_by_commit_and_by_one_commit_per_action(path: Path) -> None:
    pins: dict[str, set[tuple[str, str]]] = {}
    for file in (ACTION, *WORKFLOWS.glob("*.yml")):
        for uses, version in USES.findall(file.read_text(encoding="utf-8")):
            if uses.startswith("./"):
                continue
            pin = PINNED.fullmatch(uses)
            assert pin and version, f"{file.name}: {uses} is not pinned with its version named"
            if file == path:
                pins.setdefault(pin.group(1), set())
            if pin.group(1) in pins:
                pins[pin.group(1)].add((pin.group(2), version))
    assert pins
    assert {name: found for name, found in pins.items() if len(found) != 1} == {}


def test_action_uses_only_setup_uv_and_upload_artifact() -> None:
    uses = [step["uses"].split("@")[0] for step in _action()["runs"]["steps"] if "uses" in step]

    assert uses == ["astral-sh/setup-uv", "actions/upload-artifact"]
    # uv itself is fixed by the setup-uv commit: its newest bundled version, checksum required.
    # setup-uv starts the python that uv finds in its working directory, the checkout by default.
    setup = _step("uv")
    assert setup["with"] == {
        "version": "latest-known",
        "require-checksums": "true",
        "enable-cache": "false",
        "add-problem-matchers": "false",
        "working-directory": "${{ runner.temp }}",
    }
    # The guide says that later steps of the job keep the uv they had.
    assert setup["env"] == {"UV_NO_MODIFY_PATH": "1"}


def test_reports_are_uploaded_after_a_failed_gate_too() -> None:
    upload = _action()["runs"]["steps"][-1]

    assert upload["uses"].startswith("actions/upload-artifact@")
    assert upload["if"] == "${{ !cancelled() && steps.gate.outputs.reports != '' }}"
    assert upload["with"] == {
        "name": "${{ inputs.artifact-name }}",
        "path": "${{ steps.gate.outputs.reports }}",
        "if-no-files-found": "error",
    }


# --- the gate ------------------------------------------------------------------------------


def test_a_determined_profile_passes_with_its_text_and_json_report(runner: Runner) -> None:
    profile = runner.profile("ai systems/spam filter.json")
    report = classify(SystemProfile.model_validate(profile))

    gate = runner.run("ai systems/spam filter.json")

    assert gate.code == 0
    assert _live_commands(gate.log) == []
    assert render_report(report) in gate.log
    assert f"```text\n{render_report(report)}\n```" in gate.summary
    assert "1 profile: 1 passed, 0 blocked, 0 not classified" in gate.summary
    assert gate.reports == {"01-spam-filter.json": report.model_dump(mode="json")}
    package = ["--python", "3.13", "--from", f"eu-ai-act-classifier=={VERSION}"]
    assert [call[:5] for call in gate.calls] == [[*package, "eu-ai-act-classify"]] * 3


@pytest.mark.parametrize(
    ("facts", "outcome"),
    [
        ({"prohibited_practices": ["5.1.c"]}, "blocked, prohibited, determined"),
        ({"is_ai_system": None}, "blocked, minimal_risk, requires_review"),
    ],
)
def test_a_prohibited_or_review_required_profile_fails_with_exit_1(
    runner: Runner, facts: dict[str, Any], outcome: str
) -> None:
    runner.profile("system.json", **facts)

    gate = runner.run("system.json")

    assert gate.code == 1
    (error,) = _live_commands(gate.log)
    assert error == (
        "::error file=system.json,title=EU AI Act classification gate::" + f"system.json: {outcome}"
    )
    assert list(gate.reports) == ["01-system.json"]
    assert "- `system.json`: **blocked**, " in gate.summary


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (None, "cannot read profile"),
        (b"{", "Invalid JSON"),
        (b'{"name": "x", "sectr": "HR"}', "sectr: unknown field"),
        # The CLI ends in a traceback with exit code 1 here, which is no strict result.
        (b'{"name": "\xff"}', "UnicodeDecodeError"),
    ],
    ids=["missing", "no-json", "unknown-field", "not-utf-8"],
)
def test_an_unusable_profile_fails_with_exit_2_and_its_reason(
    runner: Runner, content: bytes | None, reason: str
) -> None:
    if content is not None:
        runner.write("system.json", content)

    gate = runner.run("system.json")

    assert gate.code == 2
    assert reason in gate.summary and reason in gate.log
    assert len(_live_commands(gate.log)) == 1
    assert gate.outputs == ""


def test_a_run_without_a_report_or_a_message_still_gives_a_reason(runner: Runner) -> None:
    runner.profile("system.json")
    reason = "eu-ai-act-classify exited with code 3."

    # No JSON report: the profile is not classified.
    gate = runner.run("system.json", CRASH="--strict")
    assert (gate.code, gate.outputs) == (2, "")
    assert f"```text\n{reason}\n```" in gate.summary and reason in gate.log

    # Only the text report is missing: the JSON report decides, and the summary says why.
    gate = runner.run("system.json", CRASH="system.json")
    assert gate.code == 0 and list(gate.reports) == ["01-system.json"]
    assert f"```text\nNo text report: {reason}\n```" in gate.summary
    assert f"No text report: {reason}" in gate.log


def test_every_profile_is_classified_and_the_worst_exit_code_wins(runner: Runner) -> None:
    runner.profile("a/system.json", prohibited_practices=["5.1.c"])
    runner.profile("b/system.json", name="Second")

    both = runner.run("\n  a/system.json\r\n\n  b/system.json  \n")
    assert both.code == 1
    # Two profiles with the same file name keep one report each.
    assert {name: report["system"] for name, report in both.reports.items()} == {
        "01-system.json": "SpamShield",
        "02-system.json": "Second",
    }

    gate = runner.run("missing.json\na/system.json\nb/system.json")
    assert gate.code == 2
    assert "3 profiles: 1 passed, 1 blocked, 1 not classified" in gate.summary
    assert sorted(gate.reports) == ["02-system.json", "03-system.json"]


@pytest.mark.parametrize(
    "version",
    ["", "latest", ">=0.4.0", "0.4.*", "v0.4.0", "0.4.0,<1", "0.4.0 --index-url https://x.test"],
)
def test_only_one_exact_version_is_accepted(runner: Runner, version: str) -> None:
    runner.profile("system.json")

    gate = runner.run("system.json", version=version)

    assert gate.code == 2
    assert gate.calls == [], "uvx must not run"
    assert "it must be one released" in gate.summary
    assert len(_live_commands(gate.log)) == 1


def test_an_empty_profile_list_fails(runner: Runner) -> None:
    gate = runner.run(" \n\n")

    assert (gate.code, gate.calls) == (2, [])
    assert "profiles names no file" in gate.summary


def test_a_version_uvx_cannot_install_is_no_strict_result(runner: Runner) -> None:
    # uvx exits 1 here, the exit code --strict uses for a blocked profile.
    runner.profile("system.json")

    gate = runner.run("system.json", version="0.3.0")

    assert gate.code == 2
    assert "uvx could not run eu-ai-act-classifier 0.3.0 from PyPI." in gate.summary
    assert "No solution found" in gate.summary and "No solution found" in gate.log
    assert len(gate.calls) == 1 and gate.outputs == ""


def test_paths_are_data_and_never_shell_code_or_options(runner: Runner) -> None:
    names = ["$(touch pwned).json", "`touch pwned`.json", "a;touch pwned.json", "--version", "-"]
    for name in names:
        runner.profile(name)

    gate = runner.run("\n".join(names))

    assert gate.code == 0, gate.log
    assert len(gate.reports) == len(names)
    assert not (runner.workspace / "pwned").exists()


def test_modules_in_the_checkout_never_reach_the_classifier(runner: Runner) -> None:
    runner.profile("system.json")
    runner.write("pydantic.py", b'raise SystemExit("module of the checkout imported")')

    gate = runner.run("system.json", PYTHONPATH=str(runner.workspace))

    assert gate.code == 0, gate.log


def test_profile_content_cannot_issue_workflow_commands(runner: Runner) -> None:
    attack = "x\n::error::forged\n::stop-commands::x\n::x::\n##[error]forged\n::add-path::/tmp"
    runner.profile("system.json", name=attack)
    runner.write("::error::forged.json", b'{"name": "x", "roles": ["\\n::error::forged"]}')

    gate = runner.run("system.json\n::error::forged.json")

    assert gate.code == 2
    assert "\n::error::forged\n" in gate.log
    (error,) = _live_commands(gate.log)
    assert error.startswith("::error file=%3A%3Aerror%3A%3Aforged.json,title=")

    # GitHub decodes %0A in a command, so a path that contains it is escaped.
    (error,) = _live_commands(runner.run("x%0Ay.json").log)
    assert error.startswith("::error file=x%250Ay.json,title=")
    assert error.endswith("::x%250Ay.json: not classified")


def test_profile_content_cannot_leave_its_code_block_in_the_summary(runner: Runner) -> None:
    attack = "x\n````\n<img src=https://x.test>\n# forged"
    runner.profile("sys`tem.json", name=attack)

    gate = runner.run("sys`tem.json")

    fences = re.findall(r"^(`{3,})(text)?$", gate.summary, re.M)
    assert fences == [("`" * 5, "text"), ("`" * 4, ""), ("`" * 5, "")]
    assert "- `` sys`tem.json ``: **passed**" in gate.summary


def test_the_summary_stays_within_the_github_limit(runner: Runner) -> None:
    for index in range(3):
        runner.profile(f"{index}.json", name="\u00e9" * 250_000)

    gate = runner.run("0.json\n1.json\n2.json")

    assert gate.code == 0
    assert len(gate.summary.encode()) <= 1024 * 1024
    # Two of the reports fit. The result lines are all there, and a note says what is not.
    assert [f"- `{i}.json`: **passed**" in gate.summary for i in range(3)] == [True] * 3
    assert gate.summary.count("```text") == 2
    assert "Parts of this summary are left out" in gate.summary
    assert len(gate.reports) == 3


def test_the_summary_says_what_a_pass_does_not_mean(runner: Runner) -> None:
    runner.profile("system.json")

    summary = runner.run("system.json").summary

    assert "It does not mean that the system complies with the AI Act" in summary
    assert "Not legal advice." in summary


# --- documentation and the hosted run ------------------------------------------------------


def _uses_of_the_action(text: str, reference: str) -> list[dict[str, Any]]:
    workflow = block_yaml.load(text)
    return [
        step
        for job in workflow["jobs"].values()
        for step in job["steps"]
        if step.get("uses", "").split("@")[0] == reference
    ]


def test_guide_shows_a_workflow_that_fits_the_action() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    example = re.search(r"```yaml\n(.*?)\n```", guide, re.S)
    assert example
    (step,) = _uses_of_the_action(example.group(1), "sebastianfoerste/eu-ai-act-classifier")

    inputs = _action()["inputs"]
    assert set(step["with"]) <= set(inputs)
    assert {name for name, value in inputs.items() if value["required"] == "true"} <= set(
        step["with"]
    )
    # A pull request that changes only `version` runs the gate too.
    file, *_ = example.group(1).splitlines()
    assert file.startswith("# .github/workflows/")
    paths = block_yaml.load(example.group(1))["on"]["pull_request"]["paths"]
    assert file.removeprefix("# ") in paths
    # Unquoted, YAML would read a version such as 0.10 as the number 0.1.
    assert 'version: "' in example.group(1)
    for name in inputs:
        assert f"| `{name}` |" in guide


def test_hosted_run_covers_a_pass_a_blocked_and_an_unreadable_profile() -> None:
    text = (WORKFLOWS / "action-smoke.yml").read_text(encoding="utf-8")
    workflow = block_yaml.load(text)
    steps = {step["id"]: step for step in _uses_of_the_action(text, "./")}

    assert workflow["permissions"] == {"contents": "read"}
    assert set(steps) == {"passes", "blocked", "unreadable"}
    names = [step["with"].get("artifact-name") for step in steps.values()]
    assert len(set(names)) == len(names)
    for path in steps["passes"]["with"]["profiles"].split("\n"):
        if path:
            profile = SystemProfile.model_validate_json((ROOT / path).read_text(encoding="utf-8"))
            assert classify(profile).disposition.value == "determined", path
    assert not (ROOT / steps["unreadable"]["with"]["profiles"]).exists()
    assert "continue-on-error" not in steps["passes"]
    for name in ("blocked", "unreadable"):
        assert steps[name]["continue-on-error"] == "true"
        assert "${{ steps." + name + ".outcome }}" in text
