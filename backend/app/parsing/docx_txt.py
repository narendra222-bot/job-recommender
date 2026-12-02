"""DOCX and plain-text extraction."""

import io

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph

from .types import Line


def _para_line(p: Paragraph, column: str = "single") -> Line | None:
    text = " ".join(p.text.split())
    if not text:
        return None
    runs = [r for r in p.runs if r.text.strip()]
    bold = bool(runs) and all(r.bold for r in runs)
    sizes = [r.font.size.pt for r in runs if r.font.size is not None]
    style = (p.style.name or "").lower() if p.style is not None else ""
    return Line(
        text=text,
        column=column,
        size=max(sizes) if sizes else 0.0,
        bold=bold,
        style_heading=style.startswith("heading") or style == "title",
    )


def _table_lines(table: Table) -> list[Line]:
    """Two-column DOCX resumes are often built with a layout table.

    A table with 1-2 rows is treated as page layout and read column by column
    (whole left cell, then whole right cell). Bigger tables are real data
    tables (like marks or education rows) and are read row by row.
    """
    lines: list[Line] = []
    rows = table.rows
    if len(rows) <= 2:
        n_cols = max(len(r.cells) for r in rows)
        for ci in range(n_cols):
            col = "left" if ci == 0 else "right"
            for r in rows:
                if ci < len(r.cells):
                    for p in r.cells[ci].paragraphs:
                        if line := _para_line(p, col):
                            lines.append(line)
    else:
        for r in rows:
            cells = [" ".join(c.text.split()) for c in r.cells]
            # Merged cells appear more than once in python-docx, so drop repeats.
            unique = list(dict.fromkeys(c for c in cells if c))
            if unique:
                lines.append(Line(text=" | ".join(unique)))
    return lines


def extract_docx(data: bytes) -> list[Line]:
    document = docx.Document(io.BytesIO(data))
    lines: list[Line] = []
    # Walk the body in order so paragraphs and tables stay in sequence.
    for child in document.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            if line := _para_line(Paragraph(child, document)):
                lines.append(line)
        elif tag == "tbl":
            lines += _table_lines(Table(child, document))
    return lines


def extract_txt(data: bytes) -> list[Line]:
    text = data.decode("utf-8", errors="replace")
    return [Line(text=" ".join(t.split())) for t in text.splitlines() if t.strip()]
