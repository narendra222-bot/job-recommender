"""Evaluation tools for the team: grading pools and skill labels.

Evaluation resumes must be uploaded WITHOUT logging in (so every grader can open
them). Grades are saved through POST /api/feedback with kind="grade".
"""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select

from ..db import EvalPoolItem, EvalProfile, Feedback, Job, Resume, SkillLabel
from ..deps import check_family, get_db, get_planner, get_recommender, get_taxonomy, require_team, resume_or_404
from ..evaluation.rankers import build_pool
from ..jobs.families import FAMILY_NAMES
from ..ranking.profile import build_profile

# Every evaluation route needs the team password (when one is set).
router = APIRouter(prefix="/api", dependencies=[Depends(require_team)])


@router.get("/eval/check")
def check_team(request: Request):
    """Lets the UI test the team password before showing the tools."""
    return {"ok": True, "protected": bool(request.app.state.settings.team_password)}


def profile_of(resume: Resume):
    return build_profile([(s.name, s.text) for s in resume.sections], {s.skill_id: s.label for s in resume.skills})


@router.post("/eval/profiles/{resume_id}", status_code=201)
def add_profile(resume_id: int, family: str | None = None, db=Depends(get_db), rec=Depends(get_recommender),
                planner=Depends(get_planner)):
    """Add a resume to the evaluation set and build its 60-job grading pool."""
    check_family(family)
    # Resumes saved to an account are private (404 here), so evaluation resumes
    # must be uploaded without logging in. Adding one needs its key; once it is in
    # the evaluation set, every grader can open it.
    resume = resume_or_404(db, resume_id)
    if db.get(EvalProfile, resume_id):
        raise HTTPException(409, "This resume is already in the evaluation set.")
    if not family:
        family = planner.readiness_all({s.skill_id for s in resume.skills})[0]["family"]
    pool = build_pool(rec, profile_of(resume), family, seed=resume_id)
    db.add(EvalProfile(resume_id=resume_id, family=family))
    db.flush()
    for pos, (jid, source) in enumerate(pool):
        db.add(EvalPoolItem(resume_id=resume_id, job_id=jid, source=source, position=pos))
    db.commit()
    return {"resume_id": resume_id, "family": family, "pool_size": len(pool)}


@router.delete("/eval/profiles/{resume_id}")
def remove_profile(resume_id: int, db=Depends(get_db)):
    db.execute(delete(EvalPoolItem).where(EvalPoolItem.resume_id == resume_id))
    db.execute(delete(EvalProfile).where(EvalProfile.resume_id == resume_id))
    db.commit()
    return {"ok": True}


@router.get("/eval/profiles")
def list_profiles(grader: str = "", db=Depends(get_db)):
    grader = grader.strip()
    profiles = db.scalars(select(EvalProfile).order_by(EvalProfile.created_at)).all()
    out = []
    for p in profiles:
        resume = db.get(Resume, p.resume_id)
        pool_ids = select(EvalPoolItem.job_id).where(EvalPoolItem.resume_id == p.resume_id)
        size = db.scalar(select(func.count()).select_from(EvalPoolItem).where(EvalPoolItem.resume_id == p.resume_id))
        graded = db.scalar(select(func.count()).select_from(Feedback).where(
            Feedback.resume_id == p.resume_id, Feedback.kind == "grade", Feedback.grader == grader,
            Feedback.job_id.in_(pool_ids))) if grader else 0
        labelled = db.scalar(select(func.count()).select_from(SkillLabel).where(
            SkillLabel.resume_id == p.resume_id, SkillLabel.annotator == grader)) if grader else 0
        out.append({"resume_id": p.resume_id, "filename": resume.filename if resume else "?", "family": p.family,
                    "family_name": FAMILY_NAMES.get(p.family, p.family), "pool_size": size, "graded": graded,
                    "skills_extracted": len(resume.skills) if resume else 0, "skills_labelled": labelled})
    return out


@router.get("/eval/profiles/{resume_id}/pool")
def get_pool(resume_id: int, grader: str = "", db=Depends(get_db)):
    """The jobs to grade, in shuffled order, with this grader's grades. No system scores are shown."""
    p = db.get(EvalProfile, resume_id)
    if p is None:
        raise HTTPException(404, "Not in the evaluation set.")
    resume = resume_or_404(db, resume_id, trusted=True)
    items = db.scalars(select(EvalPoolItem).where(EvalPoolItem.resume_id == resume_id)
                       .order_by(EvalPoolItem.position)).all()
    grades = dict(db.execute(select(Feedback.job_id, Feedback.value).where(
        Feedback.resume_id == resume_id, Feedback.kind == "grade", Feedback.grader == grader.strip())).all())
    jobs = []
    for it in items:
        j = db.get(Job, it.job_id)
        if j is None:
            continue
        jobs.append({"job_id": j.id, "title": j.title, "company": j.company, "location": j.location,
                     "seniority": j.seniority, "min_years": j.min_years,
                     "skills": sorted({s.label for s in j.skills}, key=str.lower)[:15],
                     "summary": " ".join(j.text.split()[:90]), "grade": grades.get(j.id)})
    return {"resume_id": resume_id, "filename": resume.filename, "family": p.family,
            "family_name": FAMILY_NAMES.get(p.family, p.family),
            "sections": [{"name": s.name, "heading": s.heading, "text": s.text} for s in resume.sections],
            "jobs": jobs}


class LabelIn(BaseModel):
    resume_id: int
    annotator: str = Field(min_length=1, max_length=80)
    skill: str  # skill id or name
    verdict: Literal["correct", "wrong", "missed", "clear"]


@router.get("/eval/profiles/{resume_id}/skills")
def get_skill_labels(resume_id: int, annotator: str = "", db=Depends(get_db)):
    resume = resume_or_404(db, resume_id, trusted=db.get(EvalProfile, resume_id) is not None)
    labels = {r.skill_id: r for r in db.scalars(select(SkillLabel).where(
        SkillLabel.resume_id == resume_id, SkillLabel.annotator == annotator.strip())).all()}
    extracted = {s.skill_id for s in resume.skills}
    return {
        "resume_id": resume_id,
        "filename": resume.filename,
        "sections": [{"name": s.name, "heading": s.heading, "text": s.text} for s in resume.sections],
        "extracted": [{"skill_id": s.skill_id, "label": s.label, "matched": list(dict.fromkeys(e["matched"] for e in s.evidence)),
                       "verdict": labels[s.skill_id].verdict if s.skill_id in labels else None} for s in resume.skills],
        "missed": [{"skill_id": r.skill_id, "label": r.label} for r in labels.values()
                   if r.verdict == "missed" and r.skill_id not in extracted],
    }


@router.put("/eval/skill-labels")
def set_skill_label(body: LabelIn, db=Depends(get_db), tax=Depends(get_taxonomy)):
    resume = resume_or_404(db, body.resume_id, trusted=db.get(EvalProfile, body.resume_id) is not None)
    sid = body.skill if body.skill in tax.skills else tax.lookup(body.skill)
    if sid is None:
        raise HTTPException(400, f"\"{body.skill}\" is not in the skill list. Add it to aliases.yaml if it should be.")
    extracted = {s.skill_id for s in resume.skills}
    if body.verdict == "missed" and sid in extracted:
        raise HTTPException(400, "This skill was extracted. Mark it correct or wrong instead.")
    if body.verdict in ("correct", "wrong") and sid not in extracted:
        raise HTTPException(400, "Only extracted skills can be marked correct or wrong.")
    annotator = body.annotator.strip()
    db.execute(delete(SkillLabel).where(SkillLabel.resume_id == body.resume_id, SkillLabel.annotator == annotator,
                                        SkillLabel.skill_id == sid))
    if body.verdict != "clear":
        db.add(SkillLabel(resume_id=body.resume_id, annotator=annotator, skill_id=sid, label=tax.skills[sid].name,
                          verdict=body.verdict))
    db.commit()
    return {"skill_id": sid, "verdict": None if body.verdict == "clear" else body.verdict}


@router.get("/skills/search")
def search_skills(q: str, limit: int = 10, tax=Depends(get_taxonomy)):
    """Skill names that start with (or contain) the text, well-known skills first."""
    q = q.strip().lower()
    if len(q) < 1:
        return []
    hits = []
    for s in tax.skills.values():
        names = [s.name, s.label, *s.aliases]
        best = min((0 if n.lower().startswith(q) else 1 for n in names if q in n.lower()), default=None)
        if best is not None:
            hits.append((best, not (s.hot or s.source == "custom"), -s.occupations, s.name, s.id))
    hits.sort()
    return [{"skill_id": h[4], "name": h[3]} for h in hits[: min(limit, 25)]]
