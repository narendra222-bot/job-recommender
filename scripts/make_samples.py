"""Write the fake test resumes to data/samples/ so you can upload them by hand."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from tests import samples  # noqa: E402

out = ROOT / "data" / "samples"
out.mkdir(parents=True, exist_ok=True)
files = {
    "two_column.pdf": samples.two_column_pdf(),
    "single_column_dates.pdf": samples.single_column_with_dates_pdf(),
    "layout_table.docx": samples.layout_table_docx(),
    "numbered_headings.txt": samples.plain_text(),
    "scanned.pdf": samples.scanned_pdf(),
    "scanned_resume.pdf": samples.scanned_resume_pdf(),
    "resume_photo.jpg": samples.resume_photo_jpg(),
}
for name, data in files.items():
    (out / name).write_bytes(data)
    print("wrote", out / name)
