"""DOCX copies of the draft artifacts and the review dossier (ADR 0003, part 2).

The writer covers the Markdown that ``artifacts.render_artifact`` and
``dossier.render_review_dossier_markdown`` emit: ``#`` and ``##`` headings, plain
lines (one paragraph per block, a line break per line), ``- `` bullets and ``  - ``
nested bullets. Lines are split on ``\\n`` only, as the renderers join them. The draft
notice is the first paragraph of every document and the core properties comment, and the
core properties title starts with "DRAFT: ", cut to the 255 characters a core property
holds. Characters outside the XML 1.0 range (C0 control characters other than tab and
newline, U+FFFE, U+FFFF and lone surrogates), and carriage return, become U+FFFD, so a
profile whose free text carries them renders instead of failing. Other control
characters, such as U+0085, are valid XML and are kept.

python-docx comes from the optional ``[docx]`` extra and is imported only when a
document is written, so the core package never imports ``docx``.
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

from .artifacts import DRAFT_NOTICE, _slug, render_artifact, selected_artifacts
from .dossier import _write_dossier_data, build_review_dossier, render_review_dossier_markdown
from .models import ClassificationReport

DOCX_INSTALL_HINT = "pip install 'eu-ai-act-classifier[docx]'"

# python-docx rejects a core property longer than this.
CORE_PROPERTY_LIMIT = 255
# Everything outside the XML 1.0 character range, and carriage return, which python-docx
# would turn into a line break the Markdown does not have.
_NOT_XML = re.compile("[^\t\n\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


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


def _xml_safe(text: str) -> str:
    return _NOT_XML.sub("\ufffd", text)


def render_docx(markdown: str, title: str) -> bytes:
    document = require_docx()()
    markdown = _xml_safe(markdown)
    core_title = _xml_safe(f"DRAFT: {title}")
    if len(core_title) > CORE_PROPERTY_LIMIT:
        core_title = core_title[: CORE_PROPERTY_LIMIT - 1] + "\u2026"
    document.core_properties.title = core_title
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

    for line in markdown.split("\n"):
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
    documents: list[tuple[Path, bytes]] = []
    for artifact_name in selected_artifacts(selection):
        path = directory / f"{_slug(report.system)}.{artifact_name}.docx"
        markdown = render_artifact(artifact_name, report)
        documents.append((path, render_docx(markdown, _heading(markdown))))
    for path, data in documents:
        path.write_bytes(data)
    return [path for path, _ in documents]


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
    # Render every document before writing anything, so a failure cannot leave a
    # dossier.json that names .docx files that were never written.
    markdown = render_review_dossier_markdown(dossier)
    documents = [(directory / "dossier.docx", render_docx(markdown, _heading(markdown)))]
    for artifact in dossier.artifacts:
        documents.append(
            (
                directory / artifact.filename,
                render_docx(artifact.content, _heading(artifact.content)),
            )
        )

    paths = _write_dossier_data(directory, dossier, report)
    for path, data in documents:
        path.write_bytes(data)
        paths.append(path)
    return paths


def _heading(markdown: str) -> str:
    return next(line[2:] for line in markdown.split("\n") if line.startswith("# "))


__all__ = [
    "DOCX_INSTALL_HINT",
    "MissingDocxExtraError",
    "render_docx",
    "require_docx",
    "write_artifacts_docx",
    "write_review_dossier_docx",
]
