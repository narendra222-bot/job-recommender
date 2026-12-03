"""Resume parsing entry point: file bytes in, structured result out."""

import re

from . import ocr
from .docx_txt import extract_docx, extract_txt
from .pdf import extract_pdf
from .sections import split_sections
from .types import ParseResult

SUPPORTED = {"pdf", "docx", "txt", "png", "jpg"}
ALIASES = {"jpeg": "jpg"}

# Sections we expect in most student resumes. Missing ones produce a warning.
TARGET_SECTIONS = ["summary", "education", "skills", "projects", "experience", "certifications"]

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){9,11}\d")
LINK = re.compile(r"(?:https?://)?(?:www\.)?(?:linkedin\.com|github\.com)/[\w\-/]+", re.I)


def file_type_of(filename: str) -> str | None:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    ext = ALIASES.get(ext, ext)
    return ext if ext in SUPPORTED else None


def ocr_available() -> bool:
    return ocr.available()


OCR_NOTE = "Read with OCR (the file is a scan or photo). Please check the skills we found."
NO_OCR = "This looks like a scan or photo, but OCR (Tesseract) is not installed on the server."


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
                lines = ocr.ocr_pdf(data)
                warnings.append(OCR_NOTE)
            else:
                warnings.append(NO_OCR)
    elif file_type in ("png", "jpg"):
        if not ocr.is_image(data):
            raise ValueError("this is not a PNG or JPG image")
        if ocr_available():
            lines = ocr.ocr_image(data)
            warnings.append(OCR_NOTE)
        else:
            lines = []
            warnings.append(NO_OCR)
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
