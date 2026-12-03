"""Application tracker: jobs a student saved and where each application stands."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from ..db import APPLICATION_STATUSES, Application, Job
from ..deps import current_user, get_db

router = APIRouter(prefix="/api/me/applications")


class ApplicationIn(BaseModel):
    status: str = "saved"
    note: str | None = Field(default=None, max_length=1000)


def app_out(a: Application, job: Job) -> dict:
    return {
        "job_id": job.id, "status": a.status, "note": a.note,
        "created_at": a.created_at.isoformat(), "updated_at": a.updated_at.isoformat(),
        "job": {"id": job.id, "title": job.title, "company": job.company, "location": job.location,
                "remote": job.remote, "family": job.family, "seniority": job.seniority, "url": job.url,
                "salary": job.salary or ""},
    }


@router.get("")
def list_applications(db=Depends(get_db), user=Depends(current_user)):
    rows = db.execute(select(Application, Job).join(Job, Job.id == Application.job_id)
                      .where(Application.user_id == user.id).order_by(Application.updated_at.desc())).all()
    return {"statuses": list(APPLICATION_STATUSES), "items": [app_out(a, j) for a, j in rows]}


@router.put("/{job_id}")
def save_application(job_id: int, body: ApplicationIn, db=Depends(get_db), user=Depends(current_user)):
    if body.status not in APPLICATION_STATUSES:
        raise HTTPException(400, f"Status must be one of: {', '.join(APPLICATION_STATUSES)}.")
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Job not found.")
    a = db.scalar(select(Application).where(Application.user_id == user.id, Application.job_id == job_id))
    if a is None:
        a = Application(user_id=user.id, job_id=job_id)
        db.add(a)
    a.status = body.status
    if body.note is not None:
        a.note = body.note.strip()
    db.commit()
    db.refresh(a)
    return app_out(a, job)


@router.delete("/{job_id}", status_code=204)
def remove_application(job_id: int, db=Depends(get_db), user=Depends(current_user)):
    a = db.scalar(select(Application).where(Application.user_id == user.id, Application.job_id == job_id))
    if a is None:
        raise HTTPException(404, "This job is not in your list.")
    db.delete(a)
    db.commit()
