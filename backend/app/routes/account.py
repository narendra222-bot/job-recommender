"""Accounts and progress tracking."""

import re

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from ..auth import hash_password, make_token, verify_password
from ..db import ProgressItem, Resume, User
from ..deps import check_family, current_user, get_db, get_planner, resume_or_404, secret
from ..erase import erase_user

router = APIRouter(prefix="/api")

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    email: str = Field(max_length=255)
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=200)


class LoginIn(BaseModel):
    email: str
    password: str


class ProgressIn(BaseModel):
    skill: str  # skill id or name
    done: bool
    family: str = ""


def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name}


@router.post("/auth/register", status_code=201)
def register(body: RegisterIn, request: Request, db=Depends(get_db)):
    email = body.email.strip().lower()
    if not EMAIL.match(email):
        raise HTTPException(400, "Please enter a valid email.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists. Please log in.")
    user = User(email=email, name=body.name.strip(), password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return {"token": make_token(user.id, secret(request)), "user": user_out(user)}


@router.post("/auth/login")
def login(body: LoginIn, request: Request, db=Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password.")
    return {"token": make_token(user.id, secret(request)), "user": user_out(user)}


class DeleteIn(BaseModel):
    password: str


@router.delete("/auth/me")
def delete_account(body: DeleteIn, db=Depends(get_db), user=Depends(current_user)):
    """Delete the account and its data. Needs the password again."""
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong password.")
    removed = erase_user(db, user)
    return {"ok": True, "resumes_deleted": removed}


@router.get("/auth/me")
def me(user=Depends(current_user)):
    return user_out(user)


@router.get("/me/resumes")
def my_resumes(db=Depends(get_db), user=Depends(current_user)):
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.uploaded_at.desc())).all()
    return [{"id": r.id, "filename": r.filename, "uploaded_at": r.uploaded_at.isoformat(), "skills": len(r.skills)}
            for r in rows]


@router.post("/me/resumes/{resume_id}/claim")
def claim_resume(resume_id: int, db=Depends(get_db), user=Depends(current_user)):
    """Save a resume that was uploaded before logging in to this account.
    Needs the resume's key (X-Resume-Key), so nobody can claim someone else's upload."""
    resume = resume_or_404(db, resume_id, user)
    resume.user_id = user.id
    db.commit()
    return {"ok": True}


@router.get("/me/progress")
def get_progress(db=Depends(get_db), user=Depends(current_user)):
    rows = db.scalars(select(ProgressItem).where(ProgressItem.user_id == user.id)
                      .order_by(ProgressItem.done_at.desc())).all()
    return [{"skill_id": r.skill_id, "skill": r.label, "family": r.family, "done_at": r.done_at.isoformat()}
            for r in rows]


@router.put("/me/progress")
def set_progress(body: ProgressIn, db=Depends(get_db), user=Depends(current_user), planner=Depends(get_planner)):
    check_family(body.family)
    sid = body.skill if body.skill in planner.tax.skills else planner.tax.lookup(body.skill)
    if sid is None:
        raise HTTPException(400, "Unknown skill.")
    db.execute(delete(ProgressItem).where(ProgressItem.user_id == user.id, ProgressItem.skill_id == sid))
    if body.done:
        db.add(ProgressItem(user_id=user.id, skill_id=sid, label=planner.label(sid), family=body.family))
    db.commit()
    return {"skill_id": sid, "done": body.done}


@router.get("/me/timeline")
def timeline(family: str, db=Depends(get_db), user=Depends(current_user), planner=Depends(get_planner)):
    """Readiness for one role across all your uploaded resumes (oldest first),
    plus "now" = latest resume + skills you marked as learned."""
    check_family(family)
    resumes = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.uploaded_at)).all()
    points = []
    for r in resumes:
        score = planner.readiness({s.skill_id for s in r.skills}, family)["score"]
        points.append({"resume_id": r.id, "filename": r.filename, "date": r.uploaded_at.isoformat(), "score": score})
    done = set(db.scalars(select(ProgressItem.skill_id).where(ProgressItem.user_id == user.id)).all())
    latest = {s.skill_id for s in resumes[-1].skills} if resumes else set()
    now = planner.readiness(latest | done, family)
    return {"family": family, "points": points, "now": now["score"], "learned": len(done),
            "missing": now["missing"]}
