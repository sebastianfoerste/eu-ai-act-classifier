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

from eu_ai_act_classifier import SystemProfile, classify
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


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_headings_bullets_and_paragraphs_keep_their_structure(path: Path) -> None:
    pytest.importorskip("docx")
    for name, markdown in _documents(path):
        document = _open(render_docx(markdown, name))
        styled = [(p.style.name, p.text) for p in document.paragraphs[1:]]
        lines = markdown.splitlines()

        expected = []
        for line in lines:
            if line.startswith("# "):
                expected.append(("Heading 1", line[2:]))
            elif line.startswith("## "):
                expected.append(("Heading 2", line[3:]))
            elif line.startswith("- "):
                expected.append(("List Bullet", line[2:]))
            elif line.startswith("  - "):
                expected.append(("List Bullet 2", line[4:]))
        structural = [item for item in styled if item[0] != "Normal"]
        assert structural == expected, name

        # Every plain line is in a Normal paragraph; consecutive lines share one.
        plain = "\n".join(text for style, text in styled if style == "Normal")
        for line in lines:
            if line.strip() and line != DRAFT_NOTICE and not line.startswith(("#", "- ", "  - ")):
                assert line in plain, name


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
