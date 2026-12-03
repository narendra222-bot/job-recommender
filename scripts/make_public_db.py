"""Make data/public.db for sharing the app on a public link: the jobs and their
skills only, plus a fresh demo account with a sample resume. No real users,
resumes, feedback or grades from the local database are copied.

    uv run python scripts/make_public_db.py
"""

import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
SRC, DST = ROOT / "data" / "app.db", ROOT / "data" / "public.db"

shutil.copyfile(SRC, DST)
con = sqlite3.connect(DST)
con.execute("PRAGMA foreign_keys=OFF")
keep = {"jobs", "job_skills"}
tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
for t in tables:
    if t not in keep:
        con.execute(f"DELETE FROM {t}")
con.commit()
con.execute("VACUUM")
con.close()
print("Kept:", ", ".join(sorted(keep)), "| emptied:", ", ".join(sorted(set(tables) - keep)))

# Demo account with the sample resume, made through the app itself.
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

settings = Settings(database_url=f"sqlite:///{DST}", upload_dir=ROOT / "data" / "public_uploads",
                    static_dir=ROOT / "nonexistent")
with TestClient(create_app(settings, reranker=None)) as c:
    tok = c.post("/api/auth/register", json={"email": "demo.student@example.com", "name": "Demo Student",
                                             "password": "demo-pass-123"}).json()["token"]
    pdf = (ROOT / "data" / "samples" / "two_column.pdf").read_bytes()
    r = c.post("/api/resumes", files={"file": ("sample_resume.pdf", pdf, "application/pdf")},
               headers={"Authorization": f"Bearer {tok}"})
    print("Demo account ready:", r.status_code, "skills:", [s["label"] for s in r.json()["skills"]])
