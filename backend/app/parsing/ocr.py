"""OCR for scanned PDFs and photos of resumes, with the Tesseract command-line tool.

Pages are rendered at 300 dpi and read with Tesseract's automatic page
layout (which also splits two-column pages). OCR text has no font sizes or
bold, so section headings are found by the heading dictionary only.
"""

import re
import shutil
import subprocess

import pymupdf

from .types import Line

MAX_PAGES = 4  # resumes are short; this also bounds the time one upload can take
PNG, JPEG = b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"


def available() -> bool:
    return shutil.which("tesseract") is not None


def _words(image: bytes, timeout: int = 60) -> tuple[list[dict], int]:
    """Words with their boxes (Tesseract TSV output), and the image width."""
    out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "3", "tsv"],
                         input=image, capture_output=True, timeout=timeout, check=True)
    rows = out.stdout.decode("utf-8", errors="replace").splitlines()
    head, words, width = rows[0].split("\t"), [], 0
    for r in rows[1:]:
        f = dict(zip(head, r.split("\t"), strict=False))
        if f.get("level") == "1":
            width = int(f["width"])
        text = (f.get("text") or "").strip()
        if f.get("level") == "5" and text:
            x, y, w, h = (int(f[k]) for k in ("left", "top", "width", "height"))
            words.append({"text": text, "x0": x, "x1": x + w, "y": y + h / 2, "h": h,
                          "key": (int(f["block_num"]), int(f["par_num"]), int(f["line_num"]))})
    return words, width


def find_gutter(words: list[dict], width: int) -> float | None:
    """x of an empty vertical band in the middle of the page (two-column layout).
    Lines crossing it (a full-width header) are allowed if they are few."""
    if width <= 0 or len(words) < 20:
        return None
    lines: dict = {}
    for w in words:
        lo, hi = lines.get(w["key"], (w["x0"], w["x1"]))
        lines[w["key"]] = (min(lo, w["x0"]), max(hi, w["x1"]))
    # A line only blocks the x positions its words cover, not the gaps between them.
    bins = 200
    cover = [0] * bins
    for w in words:
        for b in range(int(w["x0"] / width * bins), min(bins, int(w["x1"] / width * bins) + 1)):
            cover[b] += 1
    limit = max(1, len(words) // 50)
    best, run_start = (0, 0), None
    for b in range(int(bins * 0.25), int(bins * 0.75) + 1):
        empty = cover[b] <= limit
        if empty and run_start is None:
            run_start = b
        if (not empty or b == int(bins * 0.75)) and run_start is not None:
            end = b if not empty else b + 1
            if end - run_start > best[1] - best[0]:
                best = (run_start, end)
            run_start = None
    if best[1] - best[0] < bins * 0.02:
        return None
    left = sum(1 for w in words if w["x1"] / width * bins <= best[0] + 1)
    right = sum(1 for w in words if w["x0"] / width * bins >= best[1] - 1)
    if min(left, right) < len(words) * 0.15:  # one side nearly empty: not two columns
        return None
    return (best[0] + best[1]) / 2 / bins * width


def _lines(words: list[dict], width: int, page: int) -> list[Line]:
    """Words -> lines in reading order: lines across the gutter (headers) first,
    then the left column, then the right column."""
    gutter = find_gutter(words, width)
    groups: dict = {}
    for w in words:
        if gutter is None:
            col = "single"
        elif w["x1"] <= gutter:
            col = "left"
        elif w["x0"] >= gutter:
            col = "right"
        else:
            col = "full"
        groups.setdefault((col, w["key"]), []).append(w)
    order = {"full": 0, "single": 0, "left": 1, "right": 2}
    built = []
    for (col, _), ws in groups.items():
        ws.sort(key=lambda w: w["x0"])
        built.append((order[col], min(w["y"] for w in ws), col, " ".join(w["text"] for w in ws)))
    # A "full" line below the columns' start belongs to the flow, not the top: treat it as left.
    top_of_cols = min((b[1] for b in built if b[2] in ("left", "right")), default=float("inf"))
    built = [(1 if (c == "full" and y > top_of_cols) else o, y, c, t) for o, y, c, t in built]
    built.sort(key=lambda b: (b[0], b[1]))
    return [Line(text=fix_ocr(t), page=page, column=c) for _, _, c, t in built if any(ch.isalnum() for ch in t)]


# Common OCR slips in skill names: lower-case l read for capital I ("Power Bl").
_SLIPS = [(re.compile(r"\bBl\b"), "BI"), (re.compile(r"\bUl\b"), "UI"), (re.compile(r"\bAPl\b"), "API")]


def fix_ocr(text: str) -> str:
    for pattern, good in _SLIPS:
        text = pattern.sub(good, text)
    return text


def _tesseract(image: bytes, page: int = 0) -> list[Line]:
    words, width = _words(image)
    return _lines(words, width, page)


def ocr_pdf(data: bytes, dpi: int = 300) -> list[Line]:
    doc = pymupdf.open(stream=data, filetype="pdf")
    lines: list[Line] = []
    for page_no, page in enumerate(doc):
        if page_no >= MAX_PAGES:
            break
        png = page.get_pixmap(dpi=dpi).tobytes("png")
        lines += _tesseract(png, page_no)
    return lines


def is_image(data: bytes) -> bool:
    return data.startswith(PNG) or data.startswith(JPEG)


def ocr_image(data: bytes) -> list[Line]:
    if not is_image(data):
        raise ValueError("this is not a PNG or JPG image")
    return _tesseract(data)
