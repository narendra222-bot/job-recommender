"""Run skill extraction again on every stored job and resume, after the skill list
(data/taxonomy/skills.json) changed, then rebuild the search indexes.

Job and resume ids stay the same, so feedback, applications and evaluation data
keep pointing at the right rows.

    uv run python scripts/reextract_skills.py
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import delete, select  # noqa: E402
from sqlalchemy.orm import selectinload  # noqa: E402

from app.config import settings  # noqa: E402
from app.db import Job, JobSkill, Resume, ResumeSkill, make_session_factory  # noqa: E402
from app.ranking.store import build_indexes  # noqa: E402
from app.search.dense import default_encoder  # noqa: E402
from app.skills.extract import extract_skills, summarize  # noqa: E402
from app.skills.taxonomy import load_taxonomy  # noqa: E402
from app.ranking.store import job_sections  # noqa: E402

tax = load_taxonomy(str(settings.taxonomy_path))
if tax is None:
    sys.exit("Skill list missing. Run: uv run python scripts/build_taxonomy.py")
Session = make_session_factory(settings.database_url)

t = time.time()
with Session() as s:
    s.execute(delete(JobSkill))
    for job in s.scalars(select(Job)):
        rows = summarize(extract_skills(job_sections(job.text), tax))
        s.add_all(JobSkill(job_id=job.id, skill_id=x["skill_id"], label=x["label"], count=x["count"]) for x in rows)
    s.commit()
    n_jobs = s.query(Job).count()
print(f"Jobs: skills extracted again for {n_jobs} jobs in {time.time() - t:.0f}s")

t = time.time()
with Session() as s:
    resumes = s.scalars(select(Resume).options(selectinload(Resume.sections), selectinload(Resume.skills))).all()
    for r in resumes:
        rows = summarize(extract_skills([(sec.name, sec.text.splitlines()) for sec in r.sections], tax))
        r.skills = [ResumeSkill(position=i, **{k: x[k] for k in ("skill_id", "label", "type", "count", "sections", "evidence")})
                    for i, x in enumerate(rows)]
    s.commit()
print(f"Resumes: {len(resumes)} updated in {time.time() - t:.0f}s")

t = time.time()
with Session() as s:
    n = build_indexes(s, settings.index_dir, default_encoder(str(settings.model_dir)))
print(f"Built BM25 + dense indexes for {n} jobs in {time.time() - t:.0f}s")
