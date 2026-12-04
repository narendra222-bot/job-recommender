"""Jobs, recommendations and market numbers."""

import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select

from ..db import Job, RankingRun
from ..deps import (check_family, current_user_optional, get_db, get_planner, get_recommender, get_taxonomy,
                    resume_or_404)
from ..gaps.planner import TOO_BROAD
from ..jobs.families import FAMILY_NAMES
from ..ranking.profile import build_profile

from ..jobs.trends import skill_trends
from .insights import warm_explanations

router = APIRouter(prefix="/api")


@router.get("/families")
def list_families(db=Depends(get_db)):
    counts = dict(db.execute(select(Job.family, func.count()).group_by(Job.family)).all())
    return [{"id": f, "name": name, "jobs": counts.get(f, 0)} for f, name in FAMILY_NAMES.items()]


@router.get("/jobs")
def list_jobs(family: str | None = None, q: str | None = None, limit: int = 20, offset: int = 0,
              db=Depends(get_db)):
    stmt = select(Job).order_by(Job.posted_at.desc().nulls_last(), Job.id)
    if family:
        stmt = stmt.where(Job.family == family)
    if q:
        stmt = stmt.where(Job.title.ilike(f"%{q}%"))
    jobs = db.scalars(stmt.limit(min(limit, 100)).offset(offset)).all()
    return [{"id": j.id, "title": j.title, "company": j.company, "location": j.location, "family": j.family,
             "seniority": j.seniority, "posted_at": j.posted_at} for j in jobs]


@router.get("/jobs/{job_id}")
def get_job(job_id: int, db=Depends(get_db)):
    j = db.get(Job, job_id)
    if j is None:
        raise HTTPException(404, "Job not found.")
    return {"id": j.id, "title": j.title, "company": j.company, "location": j.location, "country": j.country,
            "remote": j.remote, "employment_type": j.employment_type, "posted_at": j.posted_at, "url": j.url,
            "family": j.family, "family_name": FAMILY_NAMES.get(j.family, j.family), "seniority": j.seniority,
            "min_years": j.min_years, "source": j.source, "salary": j.salary or "",
            "skills": sorted((s.label for s in j.skills), key=str.lower), "text": j.text}


@router.get("/resumes/{resume_id}/recommendations")
def recommend(resume_id: int, request: Request, k: int = 10, family: str | None = None, remote_only: bool = False,
              country: str | None = None, hide_old: bool = False, rerank: bool = True, db=Depends(get_db),
              rec=Depends(get_recommender), planner=Depends(get_planner), tax=Depends(get_taxonomy),
              user=Depends(current_user_optional)):
    check_family(family)
    resume = resume_or_404(db, resume_id, user)
    profile = build_profile([(s.name, s.text) for s in resume.sections], {s.skill_id: s.label for s in resume.skills})
    # Same resume + same filters within 15 minutes: reuse the answer (reranking takes seconds).
    cache = getattr(request.app.state, "rec_cache", None)
    key = (resume.id, str(resume.uploaded_at), k, family, remote_only, country, hide_old, rerank)
    hit = cache.get(key) if cache is not None else None
    if hit and time.monotonic() - hit[0] < 900:
        return {"resume_id": resume.id, "your_level": profile.level, "notes": profile.notes, "results": hit[1],
                "cached": True}
    results = rec.recommend(profile, k=min(k, 50), family=family, remote_only=remote_only, country=country,
                            rerank=rerank, hide_old=hide_old)
    # "Missing" lists learnable skills only, the same way the roadmap does:
    # no soft skills, no very broad terms, and no basics implied by what you know.
    known = {planner.label(s) for s in planner.known(set(profile.skills))}
    soft = {s.name for s in tax.skills.values() if s.type == "soft"}
    skip = known | soft | TOO_BROAD
    for r in results:
        r["missing_skills"] = [m for m in r["missing_skills"] if m not in skip][:6]
    config = {"k": k, "family": family, "remote_only": remote_only, "country": country, "hide_old": hide_old,
              "weights": rec.weights,
              "level": profile.level, "reranked": rerank and rec.reranker is not None}
    db.add(RankingRun(resume_id=resume.id, config=config, results=results))
    db.commit()
    if cache is not None:
        if len(cache) > 500:
            cache.clear()
        cache[key] = (time.monotonic(), results)
    warm_explanations(request.app, resume.id, [r["job_id"] for r in results[:3]])
    return {"resume_id": resume.id, "your_level": profile.level, "notes": profile.notes, "results": results}


_TRENDS: dict = {}


@router.get("/market/trends")
def market_trends(family: str | None = None, db=Depends(get_db), planner=Depends(get_planner)):
    """Skills asked for more or less over time (dated posts only, equal-size periods)."""
    if family:
        check_family(family)
    if family not in _TRENDS:
        kind = lambda s: planner.tax.skills[s].type if planner.tax and s in planner.tax.skills else "tool"  # noqa: E731
        _TRENDS[family] = skill_trends(db, planner.label, kind, family)
    return _TRENDS[family]


@router.get("/market")
def market(family: str | None = None, top: int = 15, planner=Depends(get_planner)):
    """Most asked-for skills per role family (share of that family's jobs)."""
    def top_skills(fam: str, n: int) -> list[dict]:
        d = planner.demand[fam]
        ranked = sorted(d.counts, key=lambda s: -d.counts[s])[:n]
        return [{"skill": d.labels[s], "type": d.types[s], "share": round(d.share(s), 3)} for s in ranked]

    if family:
        check_family(family)
        if family not in planner.demand:
            return {"family": family, "name": FAMILY_NAMES[family], "jobs": 0, "skills": []}
        return {"family": family, "name": FAMILY_NAMES[family], "jobs": planner.demand[family].jobs,
                "skills": top_skills(family, min(top, 50))}
    return [{"family": f, "name": FAMILY_NAMES[f], "jobs": planner.demand[f].jobs, "skills": top_skills(f, 5)}
            for f in FAMILY_NAMES if f in planner.demand]
