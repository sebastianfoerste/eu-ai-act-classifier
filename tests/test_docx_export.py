"""DOCX export (ADR 0003, part 2): the draft notice opens every document, and the
core package never imports python-docx."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pytest

from eu_ai_act_classifier import SystemProfile, classify, docx_export
from eu_ai_act_classifier.artifacts import DRAFT_NOTICE, render_artifact, selected_artifacts
from eu_ai_act_classifier.cli import main
from eu_ai_act_classifier.docx_export import (
    DOCX_INSTALL_HINT,
    MissingDocxExtraError,
    render_docx,
)
from eu_ai_act_classifier.dossier import build_review_dossier, render_review_dossier_markdown

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = sorted(
    path for path in (ROOT / "examples").glob("*.json") if path.name != "classification-packet.json"
)


def _report(path: Path):
    return classify(SystemProfile.model_validate_json(path.read_text(encoding="utf-8")))


def _documents(path: Path) -> list[tuple[str, str]]:
    """(name, Markdown) for every artifact and the review dossier of one example."""
    report = _report(path)
    documents = [(name, render_artifact(name, report)) for name in selected_artifacts("all")]
    documents.append(("dossier", render_review_dossier_markdown(build_review_dossier(report))))
    return documents


def test_an_installed_python_docx_imports() -> None:
    # The rendering tests skip without docx. This keeps a python-docx that is installed
    # but cannot import (a release below the [docx] floor) from passing as a skip.
    try:
        metadata.version("python-docx")
    except metadata.PackageNotFoundError:
        pytest.skip("python-docx is not installed")
    import docx  # noqa: F401


def _open(data: bytes):
    docx = pytest.importorskip("docx")
    return docx.Document(io.BytesIO(data))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_every_docx_opens_with_the_draft_notice_and_a_draft_title(path: Path) -> None:
    pytest.importorskip("docx")
    for name, markdown in _documents(path):
        title = next(line[2:] for line in markdown.splitlines() if line.startswith("# "))
        document = _open(render_docx(markdown, title))

        assert document.paragraphs[0].text == DRAFT_NOTICE, name
        assert [p.text for p in document.paragraphs].count(DRAFT_NOTICE) == 1, name
        assert document.core_properties.title == f"DRAFT: {title}", name
        assert document.core_properties.comments == DRAFT_NOTICE, name


_PREFIX = {
    "Heading 1": "# ",
    "Heading 2": "## ",
    "List Bullet": "- ",
    "List Bullet 2": "  - ",
    "Normal": "",
}


def _rebuilt_markdown(document) -> list[str]:
    """The document after the notice, back as Markdown lines: the style gives the
    prefix, and each line break in a paragraph starts a new line."""
    return [
        _PREFIX[p.style.name] + line for p in document.paragraphs[1:] for line in p.text.split("\n")
    ]


def _markdown_lines(markdown: str) -> list[str]:
    return [line for line in markdown.split("\n") if line.strip() and line != DRAFT_NOTICE]


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_headings_bullets_and_paragraphs_keep_their_structure(path: Path) -> None:
    pytest.importorskip("docx")
    for name, markdown in _documents(path):
        document = _open(render_docx(markdown, name))

        # Order, styles, line breaks and the grouping of plain lines, all at once.
        assert _rebuilt_markdown(document) == _markdown_lines(markdown), name


def test_consecutive_plain_lines_share_one_paragraph_with_line_breaks() -> None:
    pytest.importorskip("docx")
    document = _open(render_docx("# T\nA\nB\n\nC\n## H\nD\n", "T"))

    assert [(p.style.name, p.text) for p in document.paragraphs[1:]] == [
        ("Heading 1", "T"),
        ("Normal", "A\nB"),
        ("Normal", "C"),
        ("Heading 2", "H"),
        ("Normal", "D"),
    ]


def _profile(name: str) -> dict:
    data = json.loads((ROOT / "examples/spam_filter.json").read_text(encoding="utf-8"))
    data["name"] = name
    return data


@pytest.mark.parametrize(
    "name", ["Inbox\u2028- injected", "Inbox\x85Guard", "Inbox\u2029# Heading"]
)
def test_unicode_line_separators_stay_inside_their_line(name: str, tmp_path: Path) -> None:
    # The renderers join lines with "\n" only; str.splitlines would also break here.
    pytest.importorskip("docx")
    report = classify(SystemProfile.model_validate(_profile(name)))
    for artifact in selected_artifacts("all"):
        markdown = render_artifact(artifact, report)
        assert name in markdown
        document = _open(render_docx(markdown, artifact))

        assert _rebuilt_markdown(document) == _markdown_lines(markdown), artifact

    # The dossier heading holds the name, and the core title comes from that heading.
    docx_export.write_review_dossier_docx(tmp_path, report)
    dossier = _open((tmp_path / "dossier.docx").read_bytes())
    assert dossier.core_properties.title == f"DRAFT: EU AI Act Review Dossier: {name}"


@pytest.mark.parametrize("name", ["A" * 300, "Inbox\x01Guard\x0b\r"], ids=["long", "control"])
def test_long_or_control_character_names_write_a_whole_docx_dossier(
    name: str, tmp_path: Path
) -> None:
    pytest.importorskip("docx")
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps(_profile(name)), encoding="utf-8")
    dossier_dir = tmp_path / "dossier"

    code = main([str(profile), "--dossier-dir", str(dossier_dir), "--format", "docx"])

    assert code == 0
    dossier = json.loads((dossier_dir / "dossier.json").read_text(encoding="utf-8"))
    for path in [dossier_dir / "dossier.docx"] + [
        dossier_dir / item["filename"] for item in dossier["artifacts"]
    ]:
        document = _open(path.read_bytes())
        title = document.core_properties.title
        assert title.startswith("DRAFT: ") and len(title) <= 255, path.name
        assert document.paragraphs[0].text == DRAFT_NOTICE, path.name
    text = "\n".join(p.text for p in _open((dossier_dir / "dossier.docx").read_bytes()).paragraphs)
    if name.startswith("Inbox"):
        # Each character XML cannot hold becomes U+FFFD, in place; the line stays one line.
        assert "Inbox\ufffdGuard\ufffd\ufffd" in text
    else:
        assert name in text


def test_long_core_title_is_cut_to_255_characters_and_keeps_the_draft_prefix() -> None:
    pytest.importorskip("docx")
    title = _open(render_docx("# T\n", "A" * 300)).core_properties.title

    assert len(title) == 255
    assert title.startswith("DRAFT: AAA") and title.endswith("\u2026")


def _render_failing_on_call(number: int):
    real = docx_export.render_docx
    calls = []

    def render(markdown: str, title: str) -> bytes:
        calls.append(title)
        if len(calls) == number:
            raise ValueError("boom")
        return real(markdown, title)

    return render


def test_a_render_failure_writes_no_part_of_the_dossier_or_the_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("docx")
    report = _report(ROOT / "examples/spam_filter.json")

    # The dossier renders 8 documents (dossier.docx and 7 artifacts); the last one fails.
    monkeypatch.setattr(docx_export, "render_docx", _render_failing_on_call(8))
    with pytest.raises(ValueError, match="boom"):
        docx_export.write_review_dossier_docx(tmp_path / "dossier", report)
    assert not (tmp_path / "dossier").exists()

    monkeypatch.setattr(docx_export, "render_docx", _render_failing_on_call(7))
    with pytest.raises(ValueError, match="boom"):
        docx_export.write_artifacts_docx("all", tmp_path / "artifacts", report)
    assert not list((tmp_path / "artifacts").iterdir())


def test_dossier_nested_bullets_become_second_level_list_paragraphs() -> None:
    pytest.importorskip("docx")
    markdown = render_review_dossier_markdown(
        build_review_dossier(_report(ROOT / "examples/cv_screening.json"))
    )
    assert "\n  - " in markdown
    document = _open(render_docx(markdown, "dossier"))

    assert any(p.style.name == "List Bullet 2" for p in document.paragraphs)


def test_cli_format_docx_writes_docx_files_that_open(tmp_path: Path, capsys) -> None:
    pytest.importorskip("docx")
    artifacts_dir = tmp_path / "artifacts"
    dossier_dir = tmp_path / "dossier"
    profile = str(ROOT / "examples/credit_scoring.json")

    code = main(
        [
            profile,
            "--artifact",
            "all",
            "--artifacts-dir",
            str(artifacts_dir),
            "--dossier-dir",
            str(dossier_dir),
            "--format",
            "docx",
        ]
    )

    assert code == 0
    artifacts = sorted(artifacts_dir.iterdir())
    assert len(artifacts) == 7
    assert all(path.suffix == ".docx" for path in artifacts)
    dossier_docs = [dossier_dir / "dossier.docx", *sorted((dossier_dir / "artifacts").iterdir())]
    assert len(dossier_docs) == 8
    assert not list(dossier_dir.rglob("*.md"))
    for path in [*artifacts, *dossier_docs]:
        document = _open(path.read_bytes())
        assert document.paragraphs[0].text == DRAFT_NOTICE
        assert document.core_properties.title.startswith("DRAFT: ")

    dossier = json.loads((dossier_dir / "dossier.json").read_text(encoding="utf-8"))
    assert all(item["filename"].endswith(".docx") for item in dossier["artifacts"])
    assert all((dossier_dir / item["filename"]).is_file() for item in dossier["artifacts"])
    out = capsys.readouterr().out
    assert "dossier.docx" in out and ".fria.docx" in out


def test_importing_the_package_and_the_cli_does_not_import_docx() -> None:
    code = (
        "import sys\n"
        "import eu_ai_act_classifier, eu_ai_act_classifier.cli, eu_ai_act_classifier.docx_export\n"
        "assert 'docx' not in sys.modules, sorted(m for m in sys.modules if 'docx' in m)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stderr


def test_missing_extra_gives_the_install_hint_and_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    # None in sys.modules makes `import docx` raise ModuleNotFoundError, as without the extra.
    monkeypatch.setitem(sys.modules, "docx", None)
    dossier_dir = tmp_path / "dossier"

    code = main(
        [
            str(ROOT / "examples/spam_filter.json"),
            "--dossier-dir",
            str(dossier_dir),
            "--format",
            "docx",
        ]
    )

    assert code == 2
    out, err = capsys.readouterr()
    assert DOCX_INSTALL_HINT in err
    assert out == ""
    assert not dossier_dir.exists()

    with pytest.raises(MissingDocxExtraError, match=r"\[docx\]"):
        render_docx("# Title\n", "Title")


def test_format_docx_alone_changes_nothing(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setitem(sys.modules, "docx", None)

    # Without --artifact or --dossier-dir the format has nothing to apply to, so a
    # missing extra does not matter.
    assert main([str(ROOT / "examples/spam_filter.json"), "--format", "docx"]) == 0
    out, err = capsys.readouterr()
    assert "InboxGuard" in out
    assert err == ""


@pytest.mark.parametrize("output_format", ["md", "docx"])
def test_a_long_system_name_still_gives_writable_artifact_file_names(
    output_format: str, tmp_path: Path
) -> None:
    # The file name is built from the system name; a long name is cut so it stays writable.
    if output_format == "docx":
        pytest.importorskip("docx")
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps(_profile("A" * 300)), encoding="utf-8")
    out = tmp_path / "artifacts"

    code = main(
        [str(profile), "--artifact", "all", "--artifacts-dir", str(out), "--format", output_format]
    )

    assert code == 0
    names = sorted(path.name for path in out.iterdir())
    assert len(names) == 7
    assert all(name.startswith("a" * 80 + ".") for name in names)
    assert all(len(name.encode()) < 255 for name in names)
