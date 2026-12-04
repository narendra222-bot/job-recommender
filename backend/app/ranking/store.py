"""Save jobs to the database, build search indexes, and load the recommender."""

from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from ..db import Job, JobSkill
from ..jobs.ingest import JobRecord
from ..search.bm25 import BM25Index
from ..search.dense import DenseIndex, Encoder
from ..skills.extract import extract_skills, summarize
from ..skills.taxonomy import Taxonomy
from .profile import job_embed_text
from .recommender import JobMeta, Recommender
from .rerank import Reranker


def job_sections(text: str) -> list[tuple[str, list[str]]]:
    """Lines like "Skills: Python, SQL" are treated as a Skills section."""
    skills, other = [], []
    for line in text.split("\n"):
        (skills if line.lower().startswith(("skills:", "required skills", "tech stack")) else other).append(line)
    return [("job", other), ("skills", skills)]


def save_jobs(session: Session, records: list[JobRecord], tax: Taxonomy) -> int:
    """Replace all jobs in the database with these records (and their skills)."""
    session.execute(delete(JobSkill))
    session.execute(delete(Job))
    for r in records:
        job = Job(source=r.source, source_id=r.source_id, title=r.title[:300], company=r.company[:200],
                  location=r.location[:300], country=r.country[:60], remote=r.remote,
                  employment_type=r.employment_type[:40], posted_at=r.posted_at, url=r.url[:600], salary=r.salary[:80],
                  family=r.family, seniority=r.seniority, min_years=r.min_years, text=r.text)
        rows = summarize(extract_skills(job_sections(r.text), tax))
        job.skills = [JobSkill(skill_id=x["skill_id"], label=x["label"], count=x["count"]) for x in rows]
        session.add(job)
    session.commit()
    return len(records)


def replace_source(session: Session, records: list[JobRecord], tax: Taxonomy, source: str) -> int:
    """Swap in the jobs of one source and leave every other job (and its id) alone,
    so feedback, saved applications and evaluation pools keep pointing at the right jobs."""
    old = select(Job.id).where(Job.source == source)
    session.execute(delete(JobSkill).where(JobSkill.job_id.in_(old)))
    session.execute(delete(Job).where(Job.source == source))
    for r in records:
        job = Job(source=r.source, source_id=r.source_id, title=r.title[:300], company=r.company[:200],
                  location=r.location[:300], country=r.country[:60], remote=r.remote,
                  employment_type=r.employment_type[:40], posted_at=r.posted_at, url=r.url[:600], salary=r.salary[:80],
                  family=r.family, seniority=r.seniority, min_years=r.min_years, text=r.text)
        rows = summarize(extract_skills(job_sections(r.text), tax))
        job.skills = [JobSkill(skill_id=x["skill_id"], label=x["label"], count=x["count"]) for x in rows]
        session.add(job)
    session.commit()
    return len(records)


def load_job_metas(session: Session) -> tuple[list[JobMeta], dict[int, str]]:
    """Job info for ranking, plus job id -> text for building indexes."""
    jobs = session.scalars(select(Job).options(selectinload(Job.skills)).order_by(Job.id)).all()
    metas, texts = [], {}
    for j in jobs:
        metas.append(JobMeta(id=j.id, title=j.title, company=j.company, location=j.location, country=j.country,
                             remote=j.remote, family=j.family, seniority=j.seniority, min_years=j.min_years,
                             posted_at=j.posted_at, url=j.url, skills={s.skill_id: s.label for s in j.skills},
                             salary=j.salary or ""))
        texts[j.id] = j.text
    return metas, texts


def build_indexes(session: Session, index_dir: Path, encoder: Encoder) -> int:
    metas, texts = load_job_metas(session)
    if not metas:
        raise ValueError("No jobs in the database. Run scripts/build_jobs.py first.")
    ids = [m.id for m in metas]
    BM25Index.build(ids, [f"{m.title}\n{texts[m.id]}" for m in metas]).save(index_dir / "bm25")
    embed_texts = [job_embed_text(m.title, list(m.skills.values()), texts[m.id]) for m in metas]
    DenseIndex.build(ids, embed_texts, encoder).save(index_dir / "dense")
    return len(ids)


def indexes_exist(index_dir: Path) -> bool:
    return (index_dir / "bm25" / "job_ids.npy").exists() and (index_dir / "dense" / "vectors.npy").exists()


def load_recommender(session: Session, index_dir: Path, encoder: Encoder,
                     reranker: Reranker | None = None) -> Recommender | None:
    if not indexes_exist(index_dir):
        return None
    metas, texts = load_job_metas(session)
    if not metas:
        return None
    return Recommender(metas, BM25Index.load(index_dir / "bm25"), DenseIndex.load(index_dir / "dense"), encoder,
                       texts=texts, reranker=reranker)
