"""Resume parsing entry point: file bytes in, structured result out."""

import re
import shutil

from .docx_txt import extract_docx, extract_txt
from .pdf import extract_pdf
from .sections import split_sections
from .types import ParseResult

SUPPORTED = {"pdf", "docx", "txt"}

# Sections we expect in most student resumes. Missing ones produce a warning.
TARGET_SECTIONS = ["summary", "education", "skills", "projects", "experience", "certifications"]

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){9,11}\d")
LINK = re.compile(r"(?:https?://)?(?:www\.)?(?:linkedin\.com|github\.com)/[\w\-/]+", re.I)


def file_type_of(filename: str) -> str | None:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext if ext in SUPPORTED else None


def ocr_available() -> bool:
    return shutil.which("tesseract") is not None


def _contact(text: str) -> dict:
    head = text[:1500]
    email = EMAIL.search(head)
    phone = PHONE.search(head)
    return {
        "email": email.group(0) if email else None,
        "phone": " ".join(phone.group(0).split()) if phone else None,
        "links": sorted(set(LINK.findall(head))),
    }


def parse_resume(data: bytes, file_type: str) -> ParseResult:
    warnings: list[str] = []
    pages: list[dict] = []

    if file_type == "pdf":
        lines, pages, looks_scanned = extract_pdf(data)
        if looks_scanned:
            if ocr_available():
                warnings.append("Scanned resume detected. OCR step is not built yet.")
            else:
                warnings.append("Scanned resume detected, but OCR (Tesseract) is not installed.")
    elif file_type == "docx":
        lines = extract_docx(data)
    elif file_type == "txt":
        lines = extract_txt(data)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    if not lines:
        warnings.append("No text could be read from this file.")

    sections = split_sections(lines)
    found = {s.name for s in sections}
    missing = [name for name in TARGET_SECTIONS if name not in found]
    if lines and "skills" not in found:
        warnings.append("No Skills section found. Skill extraction will use the whole resume.")
    if lines and len(missing) >= 4:
        warnings.append(f"Few standard sections found (missing: {', '.join(missing)}). "
                        "Please check that the resume was read correctly.")

    result = ParseResult(
        file_type=file_type, lines=lines, sections=sections, warnings=warnings, contact={}, pages=pages
    )
    result.contact = _contact(result.text)
    return result
