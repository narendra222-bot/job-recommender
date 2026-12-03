"""Feedback on recommended jobs.

- Students: thumbs up / down (kind="thumb", value 1 or -1).
- Graders (evaluation): relevance grade 0-3 (kind="grade") with their name.
  0 unrelated, 1 adjacent field, 2 plausible match, 3 strong match.
The export is what the evaluation scripts read.
"""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from ..db import EvalProfile, Feedback, Job
from ..deps import current_user_optional, get_db, require_team, resume_or_404, team_ok

router = APIRouter(prefix="/api")


class FeedbackIn(BaseModel):
    resume_id: int
    job_id: int
    kind: Literal["thumb", "grade"]
    value: int
    grader: str = Field(default="", max_length=80)


@router.post("/feedback")
def save_feedback(body: FeedbackIn, request: Request, db=Depends(get_db), user=Depends(current_user_optional)):
    if body.kind == "grade":
        require_team(request)  # grades are team work; graders open evaluation resumes without their key
    in_eval = body.kind == "grade" and db.get(EvalProfile, body.resume_id) is not None
    resume_or_404(db, body.resume_id, user, trusted=in_eval)
    if db.get(Job, body.job_id) is None:
        raise HTTPException(404, "Job not found.")
    grader = body.grader.strip()
    if body.kind == "thumb":
        if body.value not in (-1, 0, 1):
            raise HTTPException(400, "Thumb value must be 1 (up), -1 (down) or 0 (clear).")
        grader = ""
    else:
        if body.value not in (0, 1, 2, 3):
            raise HTTPException(400, "Grade must be 0, 1, 2 or 3.")
        if not grader:
            raise HTTPException(400, "Graders must give their name.")

    row = db.scalar(select(Feedback).where(Feedback.resume_id == body.resume_id, Feedback.job_id == body.job_id,
                                           Feedback.kind == body.kind, Feedback.grader == grader))
    if body.kind == "thumb" and body.value == 0:
        if row:
            db.delete(row)
            db.commit()
        return {"ok": True, "value": None}
    if row is None:
        row = Feedback(resume_id=body.resume_id, job_id=body.job_id, kind=body.kind, grader=grader, value=body.value)
        db.add(row)
    else:
        row.value = body.value
    db.commit()
    return {"ok": True, "value": row.value}


@router.get("/resumes/{resume_id}/feedback")
def resume_feedback(resume_id: int, request: Request, grader: str = "", db=Depends(get_db),
                    user=Depends(current_user_optional)):
    """{job_id: {"thumb": 1, "grade": 2}} for this resume (grades only for the given grader)."""
    trusted = bool(grader.strip()) and team_ok(request) and db.get(EvalProfile, resume_id) is not None
    resume_or_404(db, resume_id, user, trusted=trusted)
    rows = db.scalars(select(Feedback).where(Feedback.resume_id == resume_id)).all()
    out: dict[int, dict] = {}
    for r in rows:
        if r.kind == "grade" and r.grader != grader.strip():
            continue
        out.setdefault(r.job_id, {})[r.kind] = r.value
    return out


@router.get("/feedback/export", dependencies=[Depends(require_team)])
def export_feedback(kind: Literal["thumb", "grade"] | None = None, db=Depends(get_db)):
    """All feedback rows, for evaluation. No resume text or personal data is included."""
    stmt = select(Feedback).order_by(Feedback.resume_id, Feedback.job_id)
    if kind:
        stmt = stmt.where(Feedback.kind == kind)
    return [{"resume_id": r.resume_id, "job_id": r.job_id, "kind": r.kind, "value": r.value, "grader": r.grader,
             "updated_at": r.updated_at.isoformat()} for r in db.scalars(stmt).all()]
