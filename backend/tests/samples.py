"""Build small fake resumes for tests and manual trials. No real personal data."""

import io

import docx
import pymupdf

W, H = 595, 842  # A4 in points


def two_column_pdf() -> bytes:
    """Name across the top, Skills/Education on the left, Experience/Projects on the right."""
    doc = pymupdf.open()
    page = doc.new_page(width=W, height=H)
    page.insert_text((60, 60), "RAVI KUMAR", fontsize=20, fontname="hebo")
    page.insert_text((60, 80), "ravi.kumar@example.com | +91 90000 00000 | github.com/ravi-demo", fontsize=9)

    left = [
        ("SKILLS", True), ("Python, SQL, Pandas", False), ("Excel, Power BI", False),
        ("", False), ("EDUCATION", True), ("B.Tech CSE, 2026", False), ("Demo University", False),
        ("CGPA 8.1", False),
    ]
    right = [
        ("EXPERIENCE", True), ("Data Analyst Intern", False), ("Built weekly sales reports", False),
        ("Cleaned data with Pandas", False), ("", False), ("PROJECTS", True),
        ("Sales Dashboard", False), ("Made a dashboard for monthly sales", False),
    ]
    y = 130
    for (ltext, lbold), (rtext, rbold) in zip(left, right):
        if ltext:
            page.insert_text((60, y), ltext, fontsize=12 if lbold else 10, fontname="hebo" if lbold else "helv")
        if rtext:
            page.insert_text((320, y), rtext, fontsize=12 if rbold else 10, fontname="hebo" if rbold else "helv")
        y += 18
    return doc.tobytes()


def single_column_with_dates_pdf() -> bytes:
    """Single column with right-aligned dates. Must NOT be split into two columns."""
    doc = pymupdf.open()
    page = doc.new_page(width=W, height=H)
    rows = [
        ("ANITHA RAO", None, 18, "hebo"),
        ("anitha@example.com", None, 9, "helv"),
        ("SUMMARY", None, 12, "hebo"),
        ("Final year student who likes building web apps and working with data.", None, 10, "helv"),
        ("EXPERIENCE", None, 12, "hebo"),
        ("Web Developer Intern, Demo Labs", "Jun 2025 - Aug 2025", 10, "helv"),
        ("Built React pages and REST APIs", None, 10, "helv"),
        ("Teaching Assistant, Demo University", "Jan 2025 - May 2025", 10, "helv"),
        ("EDUCATION", None, 12, "hebo"),
        ("B.Tech Information Technology", "2022 - 2026", 10, "helv"),
        ("SKILLS", None, 12, "hebo"),
        ("JavaScript, React, Node.js, SQL", None, 10, "helv"),
    ]
    y = 60
    for text, date, size, font in rows:
        page.insert_text((60, y), text, fontsize=size, fontname=font)
        if date:
            page.insert_text((450, y), date, fontsize=size, fontname=font)
        y += 20
    return doc.tobytes()


def layout_table_docx() -> bytes:
    """DOCX resume built with a 1-row, 2-column layout table."""
    d = docx.Document()
    d.add_heading("Kiran Reddy", level=0)
    d.add_paragraph("kiran@example.com")
    table = d.add_table(rows=1, cols=2)
    left, right = table.rows[0].cells
    left.paragraphs[0].text = "Skills"
    left.add_paragraph("Java, Spring Boot")
    left.add_paragraph("Education")
    left.add_paragraph("B.Tech CSE")
    right.paragraphs[0].text = "Projects"
    right.add_paragraph("Library management system")
    right.add_paragraph("Certifications")
    right.add_paragraph("AWS Cloud Practitioner")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def plain_text() -> bytes:
    return (
        "Sai Teja\nsai@example.com\n\n1. Career Objective:\nWant to work as a QA engineer.\n\n"
        "2. Technical Skills:\nSelenium, Java, Manual Testing\n\n3. Education:\nB.Sc Computers\n"
    ).encode()


def scanned_pdf() -> bytes:
    """A PDF with only an image and no text, like a scanned resume."""
    doc = pymupdf.open()
    page = doc.new_page(width=W, height=H)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 50, 50), False)
    pix.clear_with(200)
    page.insert_image(pymupdf.Rect(50, 50, 300, 300), pixmap=pix)
    return doc.tobytes()


def scanned_resume_pdf() -> bytes:
    """The two-column resume as a page image only (no text layer), like a real scan."""
    src = pymupdf.open(stream=two_column_pdf(), filetype="pdf")
    jpg = src[0].get_pixmap(dpi=200).tobytes("jpg", jpg_quality=80)
    doc = pymupdf.open()
    page = doc.new_page(width=W, height=H)
    page.insert_image(page.rect, stream=jpg)
    return doc.tobytes(deflate=True)


def resume_photo_jpg() -> bytes:
    """A photo-like JPG of the two-column resume."""
    src = pymupdf.open(stream=two_column_pdf(), filetype="pdf")
    return src[0].get_pixmap(dpi=170).tobytes("jpg")


def remember_key(client, res):
    """Uploads without an account need their key on later calls (X-Resume-Key)."""
    data = res.json()
    if data.get("access_key"):
        client.headers["X-Resume-Key"] = data["access_key"]
    return data
