"""Copy the public data (jobs and their skills, from data/public.db) into a Postgres
database such as Neon, and add the demo account. No real users or resumes are copied.

    uv run python scripts/make_public_db.py            # once: builds data/public.db
    DATABASE_URL='postgresql://...' uv run python scripts/copy_to_postgres.py
    # or: uv run python scripts/copy_to_postgres.py --env-file .env.deploy

Run it again to refresh the jobs (existing jobs are replaced, accounts are kept).
"""

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import create_engine, delete, func, insert, select, text  # noqa: E402

from app.db import Job, JobSkill, User, make_session_factory  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--env-file", help="file with a DATABASE_URL=... line (kept out of git)")
args = ap.parse_args()
url = os.environ.get("DATABASE_URL", "")
if args.env_file:
    for line in Path(args.env_file).read_text().splitlines():
        if line.startswith("DATABASE_URL="):
            url = line.split("=", 1)[1].strip().strip('"').strip("'")
if not url.startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
    sys.exit("Give a Postgres URL in DATABASE_URL or --env-file.")
src_path = ROOT / "data" / "public.db"
if not src_path.exists():
    sys.exit("Run scripts/make_public_db.py first.")

Session = make_session_factory(url)  # creates the tables in Postgres
dst_engine = Session.kw["bind"]
src = create_engine(f"sqlite:///{src_path}")

t = time.time()
with src.connect() as s_conn, dst_engine.begin() as d:
    d.execute(delete(JobSkill))
    d.execute(delete(Job))
    for table in (Job.__table__, JobSkill.__table__):
        rows = [dict(r._mapping) for r in s_conn.execute(select(table))]
        for i in range(0, len(rows), 2000):
            d.execute(insert(table), rows[i:i + 2000])
        print(f"{table.name}: {len(rows)} rows")
    # ids were copied as they are, so move the id counters past them
    for name in ("jobs", "job_skills"):
        d.execute(text(f"SELECT setval(pg_get_serial_sequence('{name}', 'id'), COALESCE((SELECT MAX(id) FROM {name}), 1))"))
print(f"Copied in {time.time() - t:.0f}s")

with Session() as s:
    has_demo = s.scalar(select(func.count()).select_from(User).where(User.email == "demo.student@example.com"))
if not has_demo:
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    settings = Settings(database_url=url, upload_dir=Path(tempfile.mkdtemp()), static_dir=ROOT / "nonexistent",
                        rerank_model=False, llm_url="", warm_start=False)
    with TestClient(create_app(settings, reranker=None)) as c:
        tok = c.post("/api/auth/register", json={"email": "demo.student@example.com", "name": "Demo Student",
                                                 "password": "demo-pass-123"}).json()["token"]
        pdf = (ROOT / "data" / "samples" / "two_column.pdf").read_bytes()
        r = c.post("/api/resumes", files={"file": ("sample_resume.pdf", pdf, "application/pdf")},
                   headers={"Authorization": f"Bearer {tok}"})
        print("Demo account added:", r.status_code)
else:
    print("Demo account already there")
