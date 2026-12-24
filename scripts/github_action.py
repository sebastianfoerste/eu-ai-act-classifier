"""Run eu-ai-act-classify --strict as the GitHub Action step that action.yml defines.

The released package named by the version input classifies each profile through uvx. The
step log and the job summary show every text report, the JSON reports go to a directory
that action.yml uploads as a job artifact, and the exit code is the gate:

    0  every profile is determined and not prohibited
    1  at least one profile is prohibited or requires review
    2  at least one profile, the version or the profile list could not be used

The inputs arrive as environment variables (GATE_PROFILES, GATE_VERSION) and reach uvx as
separate arguments, never through a shell. Profile content is untrusted: the log prints it
with workflow commands stopped, and the summary keeps it in code blocks it cannot close.
Standard library only, because the step runs it before anything is installed.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

PACKAGE = "eu-ai-act-classifier"
COMMAND = "eu-ai-act-classify"
TITLE = "EU AI Act classification gate"
PASSED, BLOCKED, FAILED = 0, 1, 2
LABELS = {PASSED: "passed", BLOCKED: "blocked", FAILED: "not classified"}
# One released version. A range or a wildcard (0.4.*) would let a release change a result.
EXACT_VERSION = re.compile(r"\d+(\.\d+)*((a|b|rc)\d+)?(\.post\d+)?(\.dev\d+)?", re.ASCII)
# GitHub drops the whole summary of a step that writes more than 1 MiB.
SUMMARY_LIMIT = 1024 * 1024
WHAT_A_PASS_MEANS = (
    "A pass means that the classification is determined and not prohibited for the facts in "
    "the profile. It does not mean that the system complies with the AI Act: a system or a "
    "general-purpose AI model can pass with obligations open, also as minimal risk, and a "
    "screen the profile leaves out counts as its default. Not legal advice. A qualified human "
    "must review every result before reliance."
)


@dataclass(frozen=True)
class Result:
    path: str
    code: int
    # What the summary shows below the result line: the text report, or why there is none.
    text: str
    report: bytes = b""
    tier: str = ""
    disposition: str = ""

    @property
    def outcome(self) -> str:
        if self.code == FAILED:
            return LABELS[FAILED]
        return f"{LABELS[self.code]}, {self.tier}, {self.disposition}"


def _run(command: list[str]) -> subprocess.CompletedProcess[bytes]:
    # UTF-8 mode, so the reports read the same on a runner with another locale. No PYTHONPATH,
    # so a job that sets it cannot replace the released modules. No standard input, so no path
    # can make the classifier wait for it.
    return subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": ""},
        check=False,
    )


def _decode(output: bytes) -> str:
    return output.decode("utf-8", errors="replace").strip("\r\n")


def _reason(run: subprocess.CompletedProcess[bytes]) -> str:
    return _decode(run.stderr) or f"{COMMAND} exited with code {run.returncode}."


def classify(command: list[str], path: str) -> Result:
    # A leading "-" would make the path an option, and "-" alone means standard input.
    argument = f"./{path}" if path.startswith("-") else path
    run = _run([*command, argument, "--json", "--strict"])
    try:
        report = json.loads(run.stdout)
        tier, disposition = report["risk_tier"], report["disposition"]
    except (ValueError, KeyError, TypeError):
        report = None
    # Exit code 1 without a report is a crash, not a strict result.
    if report is None or run.returncode not in (PASSED, BLOCKED):
        return Result(path, FAILED, _reason(run))
    # The JSON report has decided the gate. If this run fails, only the text is missing.
    readable = _run([*command, argument])
    if readable.returncode == PASSED:
        text = _decode(readable.stdout)
    else:
        text = f"No text report: {_reason(readable)}"
    return Result(path, run.returncode, text, run.stdout, tier, disposition)


def report_name(index: int, path: str) -> str:
    """A unique file name: two profiles may share a base name, and artifacts bar some characters."""
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", Path(path).name.removesuffix(".json"))
    return f"{index:02d}-{stem[:100]}.json"


def _command_data(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _command_property(text: str) -> str:
    return _command_data(text).replace(":", "%3A").replace(",", "%2C")


def _error(message: str, path: str = "") -> str:
    file = f"file={_command_property(path)}," if path else ""
    return f"::error {file}title={_command_property(TITLE)}::{_command_data(message)}"


def _backticks(text: str) -> int:
    return max((len(run) for run in re.findall(r"`+", text)), default=0)


def _code(text: str) -> str:
    ticks = "`" * (_backticks(text) + 1)
    pad = " " if "`" in text else ""
    return f"{ticks}{pad}{text}{pad}{ticks}"


def _code_block(text: str) -> str:
    fence = "`" * max(3, _backticks(text) + 1)
    return f"{fence}text\n{text}\n{fence}"


def _counts(results: list[Result]) -> str:
    counts = ", ".join(
        f"{sum(result.code == code for result in results)} {label}"
        for code, label in LABELS.items()
    )
    return f"{len(results)} profile{'' if len(results) == 1 else 's'}: {counts}"


def _quoted(text: str) -> str:
    """Untrusted text for the log, with workflow commands stopped by a random token."""
    token = secrets.token_hex(16)
    return f"::stop-commands::{token}\n{text}\n::{token}::"


def log(results: list[Result]) -> str:
    """Every report and reason, then one error annotation per profile that did not pass."""
    texts = [f"===== {result.path}: {result.outcome}\n{result.text}\n" for result in results]
    errors = [
        _error(f"{result.path}: {result.outcome}", result.path)
        for result in results
        if result.code != PASSED
    ]
    return "\n".join([_quoted("\n".join([*texts, _counts(results)])), *errors])


def summary(results: list[Result], version: str) -> str:
    """The job summary, within GitHub's size limit: result lines first, then the reports."""
    lines = [
        f"- {_code(result.path)}: **{LABELS[result.code]}**"
        + (f", {_code(result.tier)}, {_code(result.disposition)}" if result.report else "")
        for result in results
    ]
    sections = [
        f"### {_code(result.path)}: {LABELS[result.code]}\n\n{_code_block(result.text)}\n"
        for result in results
    ]
    head = f"## {TITLE}\n\n{_code(PACKAGE)} {version}. {_counts(results)}.\n"
    parts = [head, f"{WHAT_A_PASS_MEANS}\n"]
    note = (
        "\nParts of this summary are left out, because GitHub shows at most 1 MiB per step. "
        "The step log has every report, and the job artifact has the JSON reports.\n"
    )
    left = SUMMARY_LIMIT - sum(len(part.encode()) + 1 for part in [*parts, note])
    left_out = False
    for part in [*lines, "", *sections]:
        size = len(part.encode()) + 1
        if size > left:
            left_out = True
            continue
        parts.append(part)
        left -= size
    if left_out:
        parts.append(note)
    return "\n".join(parts) + "\n"


def _append(path: str | None, text: str) -> None:
    if path:
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(text)


def _input_error(profiles: list[str], version: str) -> str:
    if not EXACT_VERSION.fullmatch(version):
        return (
            f"version is {version!r}; it must be one released {PACKAGE} version such as 0.4.0. "
            "Ranges, wildcards and a leading v are not accepted."
        )
    if not profiles:
        return "profiles names no file; give one path per line."
    return ""


def main(environ: Mapping[str, str]) -> int:
    profiles = [line.strip() for line in environ.get("GATE_PROFILES", "").splitlines()]
    profiles = [path for path in profiles if path]
    version = environ.get("GATE_VERSION", "").strip()
    summary_file = environ.get("GITHUB_STEP_SUMMARY")

    problem, detail = _input_error(profiles, version), ""
    if not problem:
        command = [environ.get("GATE_UVX") or "uvx", "--python", "3.13"]
        command += ["--from", f"{PACKAGE}=={version}", COMMAND]
        # uvx exits 1 when it cannot install the version, which --strict uses for a blocked
        # profile, so the installation is checked on its own first.
        install = _run([*command, "--help"])
        if install.returncode != 0:
            problem = f"uvx could not run {PACKAGE} {version} from PyPI."
            detail = _decode(install.stderr)
    if problem:
        if detail:
            print(_quoted(detail))
        print(_error(problem))
        block = f"\n{_code_block(detail)}\n" if detail else ""
        _append(summary_file, f"## {TITLE}\n\nNothing was classified: {_code(problem)}\n{block}")
        return FAILED

    results = [classify(command, path) for path in profiles]
    print(log(results))
    _append(summary_file, summary(results, version))
    if any(result.report for result in results):
        folder = Path(tempfile.mkdtemp(prefix=f"{COMMAND}-", dir=environ.get("RUNNER_TEMP")))
        for index, result in enumerate(results, start=1):
            if result.report:
                (folder / report_name(index, result.path)).write_bytes(result.report)
        _append(environ.get("GITHUB_OUTPUT"), f"reports={folder}\n")
    return max(result.code for result in results)


if __name__ == "__main__":
    sys.exit(main(os.environ))
