import shutil

import pytest

from app.parsing import parse_resume
from app.parsing.sections import dictionary_match, normalize_heading

from . import samples


def section_map(result):
    return {s.name: s.text for s in result.sections}


def test_two_column_pdf_keeps_columns_apart():
    result = parse_resume(samples.two_column_pdf(), "pdf")
    assert result.pages[0]["columns"] == 2
    sections = section_map(result)
    # Without the column fix, skills and experience lines would be mixed together.
    assert sections["skills"] == "Python, SQL, Pandas\nExcel, Power BI"
    assert "Demo University" in sections["education"]
    assert "Data Analyst Intern" in sections["experience"]
    assert "Python" not in sections["experience"]
    assert sections["projects"].startswith("Sales Dashboard")
    # The name and the full-width contact line are read first.
    assert result.lines[0].text == "RAVI KUMAR"
    assert result.lines[1].column == "full"
    # Whole left column comes before the right column.
    texts = [ln.text for ln in result.lines]
    assert texts.index("CGPA 8.1") < texts.index("EXPERIENCE")


def test_two_column_pdf_contact():
    result = parse_resume(samples.two_column_pdf(), "pdf")
    assert result.contact["email"] == "ravi.kumar@example.com"
    assert result.contact["phone"] == "+91 90000 00000"
    assert "github.com/ravi-demo" in result.contact["links"]


def test_right_aligned_dates_are_not_a_second_column():
    result = parse_resume(samples.single_column_with_dates_pdf(), "pdf")
    assert result.pages[0]["columns"] == 1
    sections = section_map(result)
    # The date stays on the same line as its job title.
    assert "Web Developer Intern, Demo Labs Jun 2025 - Aug 2025" in sections["experience"]
    assert sections["skills"] == "JavaScript, React, Node.js, SQL"


def test_docx_layout_table_read_column_by_column():
    result = parse_resume(samples.layout_table_docx(), "docx")
    sections = section_map(result)
    assert sections["skills"] == "Java, Spring Boot"
    assert sections["education"] == "B.Tech CSE"
    assert sections["projects"] == "Library management system"
    assert sections["certifications"] == "AWS Cloud Practitioner"


def test_plain_text_with_numbered_headings():
    result = parse_resume(samples.plain_text(), "txt")
    sections = section_map(result)
    assert sections["summary"] == "Want to work as a QA engineer."
    assert sections["skills"] == "Selenium, Java, Manual Testing"
    assert sections["education"] == "B.Sc Computers"


def test_scanned_pdf_gives_warning():
    result = parse_resume(samples.scanned_pdf(), "pdf")
    assert any("scan or photo" in w for w in result.warnings)


def test_heading_normalization():
    assert normalize_heading("2. TECHNICAL SKILLS:") == "technical skills"
    assert normalize_heading("S K I L L S") == "skills"
    assert normalize_heading("• Skills & Tools") == "skills and tools"
    assert dictionary_match("Interests") == "interests"  # leading "i" is not eaten as a roman numeral
    assert dictionary_match("Worked on many interesting projects in college") is None


# --- OCR (scans and photos) ---------------------------------------------------

def _word(text, x0, x1, y, key):
    return {"text": text, "x0": x0, "x1": x1, "y": y, "h": 10, "key": key}


def test_ocr_gutter_splits_two_columns():
    from app.parsing.ocr import _lines, find_gutter
    words = [_word("RAVI", 100, 200, 10, (1, 1, 1)), _word("KUMAR", 210, 330, 10, (1, 1, 1))]
    for i in range(12):  # left column words and right column words on the same OCR lines
        words.append(_word(f"L{i}", 50, 300, 40 + i * 20, (2, 1, i)))
        words.append(_word(f"R{i}", 560, 900, 40 + i * 20, (2, 1, i)))
    g = find_gutter(words, 1000)
    assert g is not None and 300 < g < 560
    lines = [ln.text for ln in _lines(words, 1000, 0)]
    assert lines[0] == "RAVI KUMAR"
    assert lines[1:13] == [f"L{i}" for i in range(12)] and lines[13:] == [f"R{i}" for i in range(12)]


def test_ocr_single_column_has_no_gutter():
    from app.parsing.ocr import find_gutter
    words = [_word(f"w{i}", 50, 900, i * 20, (1, 1, i)) for i in range(30)]
    assert find_gutter(words, 1000) is None


def test_ocr_fixes_common_slips():
    from app.parsing.ocr import fix_ocr
    assert fix_ocr("Excel, Power Bl and Ul design") == "Excel, Power BI and UI design"


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract not installed")
def test_scanned_pdf_and_photo_are_read_with_ocr():
    for data, kind in [(samples.scanned_resume_pdf(), "pdf"), (samples.resume_photo_jpg(), "jpg")]:
        r = parse_resume(data, kind)
        assert any("OCR" in w for w in r.warnings)
        assert {"skills", "education", "experience", "projects"} <= {s.name for s in r.sections}
        assert "Python, SQL, Pandas" in r.text


def test_photo_upload_must_be_an_image():
    with pytest.raises(ValueError):
        parse_resume(b"not an image", "jpg")
