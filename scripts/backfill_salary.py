"""Fill jobs.salary for jobs already in the database, from the raw dataset files.
Matches each job by (source, source_id), so ids do not change.

    uv run python scripts/backfill_salary.py
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import pandas as pd  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.config import settings  # noqa: E402
from app.db import Job, make_session_factory  # noqa: E402
from app.jobs.ingest import naukri_salary, salary_text  # noqa: E402

RAW = ROOT / "data" / "raw" / "jobs"
found: dict[tuple[str, str], str] = {}
p = RAW / "tech-job-postings-9-ats.parquet"
if p.exists():
    for r in pd.read_parquet(p).to_dict("records"):
        found[("ats9", str(r["job_id"]).strip())] = salary_text(r["salary_min"], r["salary_max"], r["salary_currency"],
                                                                r["salary_period"])
p = RAW / "nextgig_jobs_2026-06.parquet"
if p.exists():
    for i, r in enumerate(pd.read_parquet(p).to_dict("records")):
        sid = hashlib.md5(f"{r['title']}|{r['company_name']}|{i}".encode()).hexdigest()[:16]
        found[("nextgig", sid)] = salary_text(r["salary_min"], r["salary_max"], r["salary_currency"], r["salary_rate_unit"])
for p in sorted((RAW / "naukri").glob("naukri_*.jsonl")):
    for line in p.open(encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        found.setdefault(("naukri", str(r.get("jobId")).strip()), naukri_salary(r.get("salary")))

Session = make_session_factory(settings.database_url)
with Session() as s:
    jobs = s.scalars(select(Job)).all()
    n = 0
    for j in jobs:
        sal = found.get((j.source, j.source_id), "")
        if sal != (j.salary or ""):
            j.salary = sal
            n += 1
    s.commit()
    by_src = {}
    for j in jobs:
        by_src.setdefault(j.source, [0, 0])
        by_src[j.source][0] += 1
        by_src[j.source][1] += bool(j.salary)
print(f"Updated {n} jobs. With a salary, by source: " + ", ".join(f"{k} {v[1]}/{v[0]}" for k, v in by_src.items()))
