"""Render a draft (Markdown-ish text) into a clean, professional Word (.docx)
document — proper name header, section headings, and bullet points. ATS-friendly
(simple, single-column, standard fonts)."""
from __future__ import annotations

import io
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor


def _add_runs(paragraph, text: str) -> None:
    """Handle inline **bold** within a line."""
    for i, chunk in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if not chunk:
            continue
        run = paragraph.add_run(chunk)
        if i % 2 == 1:  # odd chunks were inside ** **
            run.bold = True


def render_docx(content: str, kind: str) -> bytes:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    for section in doc.sections:
        section.top_margin = section.bottom_margin = Pt(54)      # ~0.75"
        section.left_margin = section.right_margin = Pt(72)      # 1"

    lines = content.replace("\r\n", "\n").split("\n")
    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()

        if not stripped or stripped == "---":
            if not stripped:
                doc.add_paragraph()
            continue

        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if kind == "resume" else WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(stripped[2:].strip())
            run.bold = True
            run.font.size = Pt(18)
            run.font.color.rgb = RGBColor(0x1a, 0x33, 0x5c)
        elif stripped.startswith("## "):
            p = doc.add_paragraph()
            run = p.add_run(stripped[3:].strip().upper())
            run.bold = True
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0x1a, 0x33, 0x5c)
        elif stripped.startswith("### "):
            p = doc.add_paragraph()
            run = p.add_run(stripped[4:].strip())
            run.bold = True
        elif stripped[:2] in ("- ", "* "):
            p = doc.add_paragraph(style="List Bullet")
            _add_runs(p, stripped[2:].strip())
        else:
            p = doc.add_paragraph()
            _add_runs(p, stripped)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
