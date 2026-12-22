"""DOCX copies of the draft artifacts and the review dossier (ADR 0003, part 2).

The writer covers the Markdown that ``artifacts.render_artifact`` and
``dossier.render_review_dossier_markdown`` emit: ``#`` and ``##`` headings, plain
paragraphs (one line each), ``- `` bullets and ``  - `` nested bullets. The draft notice
is the first paragraph of every document and the core properties comment, and the core
properties title starts with "DRAFT: ".

python-docx comes from the optional ``[docx]`` extra and is imported only when a
document is written, so the core package never imports ``docx``.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from .artifacts import DRAFT_NOTICE, _slug, render_artifact, selected_artifacts
from .dossier import _write_dossier_data, build_review_dossier, render_review_dossier_markdown
from .models import ClassificationReport

DOCX_INSTALL_HINT = "pip install 'eu-ai-act-classifier[docx]'"


class MissingDocxExtraError(ImportError):
    """python-docx, from the [docx] extra, could not be imported."""


def _missing_extra_message(error: ImportError) -> str:
    return "\n".join(
        [
            f"The DOCX export needs python-docx, which could not be imported: {error}",
            "The [docx] extra installs it:",
            f"  {DOCX_INSTALL_HINT}",
            "In a clone of the repository:",
            "  uv run --extra docx eu-ai-act-classify PROFILE --format docx ...",
        ]
    )


def require_docx() -> Any:
    """Return python-docx's ``Document`` factory, or raise with the install hint."""
    try:
        from docx import Document
    except ImportError as exc:
        raise MissingDocxExtraError(_missing_extra_message(exc)) from exc
    return Document


def render_docx(markdown: str, title: str) -> bytes:
    document = require_docx()()
    document.core_properties.title = f"DRAFT: {title}"
    document.core_properties.comments = DRAFT_NOTICE
    # Rule 7: the notice opens the document, ahead of the heading.
    document.add_paragraph().add_run(DRAFT_NOTICE).bold = True

    lines: list[str] = []

    def flush() -> None:
        if lines:
            paragraph = document.add_paragraph()
            for index, line in enumerate(lines):
                run = paragraph.add_run(line)
                if index < len(lines) - 1:
                    run.add_break()
            lines.clear()

    for line in markdown.splitlines():
        if line.startswith(("# ", "## ", "- ", "  - ")) or not line.strip():
            flush()
        if line.startswith("# "):
            document.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=2)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line.startswith("  - "):
            document.add_paragraph(line[4:], style="List Bullet 2")
        elif line.strip() and line != DRAFT_NOTICE:
            lines.append(line)
    flush()

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def write_artifacts_docx(
    selection: str, directory: Path, report: ClassificationReport
) -> list[Path]:
    """The DOCX counterpart of ``artifacts.write_artifacts``."""
    require_docx()
    directory.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for artifact_name in selected_artifacts(selection):
        path = directory / f"{_slug(report.system)}.{artifact_name}.docx"
        markdown = render_artifact(artifact_name, report)
        path.write_bytes(render_docx(markdown, _heading(markdown)))
        written.append(path)
    return written


def write_review_dossier_docx(
    directory: Path,
    report: ClassificationReport,
    *,
    artifact_selection: str = "all",
) -> list[Path]:
    """The DOCX counterpart of ``dossier.write_review_dossier``: the same JSON files,
    with ``dossier.docx`` and ``artifacts/*.docx`` in place of the Markdown files. The
    dossier lists the ``.docx`` file names; each artifact's ``content`` stays Markdown."""
    require_docx()
    dossier = build_review_dossier(report, artifact_selection=artifact_selection)
    dossier = dossier.model_copy(
        update={
            "artifacts": [
                artifact.model_copy(
                    update={"filename": artifact.filename.removesuffix(".md") + ".docx"}
                )
                for artifact in dossier.artifacts
            ]
        }
    )
    paths = _write_dossier_data(directory, dossier, report)

    markdown = render_review_dossier_markdown(dossier)
    path = directory / "dossier.docx"
    path.write_bytes(render_docx(markdown, _heading(markdown)))
    paths.append(path)

    for artifact in dossier.artifacts:
        path = directory / artifact.filename
        path.write_bytes(render_docx(artifact.content, _heading(artifact.content)))
        paths.append(path)
    return paths


def _heading(markdown: str) -> str:
    return next(line[2:] for line in markdown.splitlines() if line.startswith("# "))


__all__ = [
    "DOCX_INSTALL_HINT",
    "MissingDocxExtraError",
    "render_docx",
    "require_docx",
    "write_artifacts_docx",
    "write_review_dossier_docx",
]
