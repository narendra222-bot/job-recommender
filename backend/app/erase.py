"""Delete a resume or a whole account with everything that belongs to it.

SQLite does not enforce ON DELETE CASCADE unless asked, so child rows are
removed explicitly. The uploaded file is deleted from disk too.
"""

from pathlib import Path

from sqlalchemy import delete, select

from .db import (
    Application,
    EvalProfile,
    Feedback,
    ProgressItem,
    RankingRun,
    Resume,
    ResumeSection,
    ResumeSkill,
    Roadmap,
    SkillLabel,
    User,
)


def erase_resume(db, resume: Resume) -> None:
    rid = resume.id
    for table in (ResumeSkill, ResumeSection, Feedback, RankingRun, Roadmap, SkillLabel):
        db.execute(delete(table).where(table.resume_id == rid))
    path = Path(resume.stored_path) if resume.stored_path else None
    db.delete(resume)
    db.flush()
    if path and path.is_file():
        path.unlink(missing_ok=True)


def erase_user(db, user: User) -> int:
    """Delete the account, its resumes (except ones the team uses for evaluation,
    which are detached and kept anonymous), progress and saved applications."""
    n = 0
    for resume in db.scalars(select(Resume).where(Resume.user_id == user.id)).all():
        if db.get(EvalProfile, resume.id):
            resume.user_id = None
            continue
        erase_resume(db, resume)
        n += 1
    db.execute(delete(ProgressItem).where(ProgressItem.user_id == user.id))
    db.execute(delete(Application).where(Application.user_id == user.id))
    db.delete(user)
    db.commit()
    return n
