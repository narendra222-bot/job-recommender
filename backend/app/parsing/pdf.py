"""PDF text extraction with a two-column fix.

Problem: many resumes have two columns (e.g. Skills on the left, Experience on
the right). Reading line by line across the page mixes both columns together.

Fix: find an empty vertical strip (a "gutter") in the middle of the page using
the x-positions of the text. Text left of the gutter is the left column, text
right of it is the right column, and text crossing it (like a name header) is
full width. We then read: full-width text above the columns, the left column,
the right column, and full-width text below.
"""

import re
from dataclasses import dataclass

import pymupdf

from .types import Line

BOLD_FLAG = 16  # PyMuPDF span flag for bold

# Text that is only a date or date range, e.g. "Jun 2025 - Aug 2025", "2022 - Present", "03/2024".
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE = rf"(?:{_MONTH}\s*'?\d{{2,4}}|\d{{1,2}}/\d{{2,4}}|\d{{4}}|present|current|now|till date)"
DATE_LIKE = re.compile(rf"\(?{_DATE}(?:\s*(?:-|–|—|to)\s*{_DATE})?\)?", re.I)


@dataclass
class Chunk:
    """A piece of text on the page (a PyMuPDF span)."""

    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    size: float
    bold: bool

    @property
    def yc(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def height(self) -> float:
        return max(self.y1 - self.y0, 1.0)


def _page_chunks(page: pymupdf.Page) -> list[Chunk]:
    chunks = []
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            for span in line["spans"]:
                if not span["text"].strip():
                    continue
                x0, y0, x1, y1 = span["bbox"]
                bold = bool(span["flags"] & BOLD_FLAG) or "bold" in span["font"].lower()
                chunks.append(Chunk(span["text"], x0, y0, x1, y1, round(span["size"], 1), bold))
    return chunks


def find_gutter(chunks: list[Chunk], page_width: float) -> float | None:
    """Return the x-position of the column gap, or None for a single-column page."""
    if len(chunks) < 8:
        return None
    width = int(page_width) + 2
    coverage = [0] * width
    # Text wider than 45% of the page cannot fit inside one column, so it is
    # full-width (name, contact line) and is left out of the gap search.
    narrow = [c for c in chunks if c.x1 - c.x0 <= 0.45 * page_width]
    for c in narrow:
        for x in range(max(int(c.x0), 0), min(int(c.x1) + 1, width)):
            coverage[x] += 1

    # A few other chunks (like a short centered title) may still cross the gap.
    tolerance = max(2, int(0.05 * len(chunks)))
    lo, hi = int(0.2 * page_width), int(0.8 * page_width)

    best_start, best_len, run_start = None, 0, None
    for x in range(lo, hi + 1):
        if coverage[x] <= tolerance:
            if run_start is None:
                run_start = x
            if x - run_start + 1 > best_len:
                best_start, best_len = run_start, x - run_start + 1
        else:
            run_start = None
    if best_start is None or best_len < 8:
        return None
    gutter = best_start + best_len / 2

    left = [c for c in chunks if c.x1 <= gutter]
    right = [c for c in chunks if c.x0 >= gutter]
    # Both sides need real content. This stops right-aligned dates
    # ("Jun 2023 - Aug 2023") in a single-column resume from being
    # treated as a second column.
    for side in (left, right):
        if len(side) < 3 or len(side) < 0.15 * len(chunks):
            return None
        side_width = max(c.x1 for c in side) - min(c.x0 for c in side)
        if side_width < 0.12 * page_width:
            return None
        dates = sum(1 for c in side if DATE_LIKE.fullmatch(c.text.strip()))
        if dates >= 0.6 * len(side):
            return None
    # The two columns must sit next to each other vertically.
    overlap = min(max(c.y1 for c in left), max(c.y1 for c in right)) - max(
        min(c.y0 for c in left), min(c.y0 for c in right)
    )
    if overlap <= 0:
        return None
    return gutter


def chunks_to_lines(chunks: list[Chunk], page: int, column: str) -> list[Line]:
    """Group chunks that sit at the same height into lines, left to right."""
    lines: list[list[Chunk]] = []
    for c in sorted(chunks, key=lambda c: (c.yc, c.x0)):
        if lines:
            current = lines[-1]
            ref = sum(x.yc for x in current) / len(current)
            if abs(c.yc - ref) <= 0.5 * min(c.height, current[0].height):
                current.append(c)
                continue
        lines.append([c])

    out = []
    for group in lines:
        group.sort(key=lambda c: c.x0)
        text = group[0].text
        for prev, cur in zip(group, group[1:]):
            gap = cur.x0 - prev.x1
            sep = " " if gap > 0.15 * cur.size and not text.endswith(" ") else ""
            text += sep + cur.text
        text = " ".join(text.split())
        if not text:
            continue
        out.append(
            Line(
                text=text,
                page=page,
                column=column,
                bbox=(
                    round(min(c.x0 for c in group), 1),
                    round(min(c.y0 for c in group), 1),
                    round(max(c.x1 for c in group), 1),
                    round(max(c.y1 for c in group), 1),
                ),
                size=max(c.size for c in group),
                bold=all(c.bold for c in group),
            )
        )
    return out


def extract_pdf(data: bytes) -> tuple[list[Line], list[dict], bool]:
    """Return (lines in reading order, per-page info, looks_scanned)."""
    doc = pymupdf.open(stream=data, filetype="pdf")
    all_lines: list[Line] = []
    pages: list[dict] = []
    text_chars = 0
    image_pages = 0
    for page_no, page in enumerate(doc):
        chunks = _page_chunks(page)
        text_chars += sum(len(c.text.strip()) for c in chunks)
        if page.get_images():
            image_pages += 1

        gutter = find_gutter(chunks, page.rect.width)
        if gutter is None:
            pages.append({"page": page_no, "columns": 1})
            all_lines += chunks_to_lines(chunks, page_no, "single")
            continue

        pages.append({"page": page_no, "columns": 2, "gutter_x": round(gutter, 1)})
        left = [c for c in chunks if c.x1 <= gutter]
        right = [c for c in chunks if c.x0 >= gutter]
        full = [c for c in chunks if c.x0 < gutter < c.x1]
        # Columns "start" where both sides have text. Everything above that
        # (name, contact line) is a header and is read in normal line order.
        col_top = max(min(c.y0 for c in left), min(c.y0 for c in right))
        col_bottom = max(c.y1 for c in left + right)
        header = [c for c in chunks if c.y1 <= col_top + 1]
        below = [c for c in full if c.y0 >= col_bottom - 1 and c not in header]
        middle = [c for c in full if c not in header and c not in below]

        all_lines += chunks_to_lines(header, page_no, "full")
        all_lines += chunks_to_lines([c for c in left if c not in header] + middle, page_no, "left")
        all_lines += chunks_to_lines([c for c in right if c not in header], page_no, "right")
        all_lines += chunks_to_lines(below, page_no, "full")

    looks_scanned = text_chars < 50 and image_pages > 0
    return all_lines, pages, looks_scanned
