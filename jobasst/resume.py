"""Load the user's base resume and (optional) cover-letter template from the
resume/ folder. Supports PDF, Word (.docx), and plain text/markdown."""
from __future__ import annotations

from pathlib import Path

from . import config


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _read_docx(path: Path) -> str:
    from docx import Document
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs)


def _read_any(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _read_pdf(path)
    if suffix in (".docx", ".doc"):
        return _read_docx(path)
    return path.read_text(encoding="utf-8", errors="ignore")


def _find(*stems: str) -> Path | None:
    """Find the first file in resume/ whose name starts with one of the stems."""
    for f in sorted(config.RESUME_DIR.iterdir()):
        if not f.is_file():
            continue
        name = f.name.lower()
        if any(name.startswith(s) for s in stems):
            return f
    return None


def load_resume() -> str:
    """Return the base resume as plain text, or '' if none found."""
    # Prefer a file named like "resume.*"; otherwise take the first non-template file.
    path = _find("resume", "cv")
    if path is None:
        for f in sorted(config.RESUME_DIR.iterdir()):
            if f.is_file() and not f.name.lower().startswith(("cover", "template")):
                path = f
                break
    return _read_any(path).strip() if path else ""


def load_cover_template() -> str:
    """Return the cover-letter template text, or '' if the user hasn't added one."""
    path = _find("cover", "template")
    return _read_any(path).strip() if path else ""


DEFAULT_COVER_TEMPLATE = f"""\
[YOUR NAME]
[YOUR EMAIL] | [YOUR PHONE] | {config.JOB_LOCATION} area

Dear Hiring Manager,

I am excited to apply for the [JOB TITLE] role at [COMPANY]. With hands-on
experience in [RELEVANT BACKGROUND], I am confident I can make an immediate
contribution to your team.

[PARAGRAPH: open with the single most relevant accomplishment from my resume,
stated with a concrete result, and tie it directly to what this job needs.]

[PARAGRAPH: give a second, different proof point — a project, tool, or
responsibility from my resume that maps to the job's requirements — and show I
understand what the role involves day to day.]

[PARAGRAPH: say specifically why this company/role appeals to me and what I would
bring in the first few months.]

Thank you for your time and consideration. I would welcome the chance to discuss
how my background aligns with your needs, and I am available at your convenience.

Sincerely,
[YOUR NAME]
"""
