"""Database tables.

Rule from the paper: save every middle result with where it came from,
so a bad parse can be inspected later instead of silently reaching the user.
"""

import secrets
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def new_access_key() -> str:
    return secrets.token_urlsafe(24)

class Base(DeclarativeBase):
    pass


def _now() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Set when a logged-in student uploads (or claims) the resume.
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                index=True)
    filename: Mapped[str] = mapped_column(String(255))
    # Secret for resumes uploaded without an account: only a browser that has
    # this key can open the resume (ids are easy to guess, keys are not).
    access_key: Mapped[str] = mapped_column(String(48), default=new_access_key)
    file_type: Mapped[str] = mapped_column(String(10))  # pdf / docx / txt
    stored_path: Mapped[str] = mapped_column(String(500))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    raw_text: Mapped[str] = mapped_column(Text, default="")
    # Full parser output: every line with page, column, bbox, font info.
    parse_debug: Mapped[dict] = mapped_column(JSON, default=dict)
    warnings: Mapped[list] = mapped_column(JSON, default=list)
    contact: Mapped[dict] = mapped_column(JSON, default=dict)

    sections: Mapped[list["ResumeSection"]] = relationship(
        back_populates="resume", cascade="all, delete-orphan", order_by="ResumeSection.position"
    )
    skills: Mapped[list["ResumeSkill"]] = relationship(
        back_populates="resume", cascade="all, delete-orphan", order_by="ResumeSkill.position"
    )


class ResumeSkill(Base):
    """One skill found in a resume, with the exact text that matched (evidence)."""

    __tablename__ = "resume_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    skill_id: Mapped[str] = mapped_column(String(200), index=True)
    label: Mapped[str] = mapped_column(String(300))
    type: Mapped[str] = mapped_column(String(20))
    count: Mapped[int] = mapped_column(Integer)
    sections: Mapped[list] = mapped_column(JSON, default=list)
    evidence: Mapped[list] = mapped_column(JSON, default=list)

    resume: Mapped["Resume"] = relationship(back_populates="skills")


class ResumeSection(Base):
    __tablename__ = "resume_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(50))  # canonical name, e.g. "skills"
    heading: Mapped[str] = mapped_column(String(200))  # heading text as written in the resume
    detected_by: Mapped[str] = mapped_column(String(20))  # dictionary / formatting / start
    text: Mapped[str] = mapped_column(Text)

    resume: Mapped[Resume] = relationship(back_populates="sections")


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("source", "source_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(20))
    source_id: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(300))
    company: Mapped[str] = mapped_column(String(200), default="")
    location: Mapped[str] = mapped_column(String(300), default="")
    country: Mapped[str] = mapped_column(String(60), default="", index=True)
    remote: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    employment_type: Mapped[str] = mapped_column(String(40), default="")
    posted_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    url: Mapped[str] = mapped_column(String(600), default="")
    salary: Mapped[str] = mapped_column(String(80), default="")  # as shown, e.g. "₹10–20 LPA"; "" = not given
    family: Mapped[str] = mapped_column(String(40), index=True)
    seniority: Mapped[str] = mapped_column(String(10))
    min_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    text: Mapped[str] = mapped_column(Text)

    skills: Mapped[list["JobSkill"]] = relationship(back_populates="job", cascade="all, delete-orphan")


class JobSkill(Base):
    __tablename__ = "job_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[str] = mapped_column(String(200), index=True)
    label: Mapped[str] = mapped_column(String(300))
    count: Mapped[int] = mapped_column(Integer)

    job: Mapped[Job] = relationship(back_populates="skills")


class RankingRun(Base):
    """Every recommendation request with all score parts, so results can be checked later."""

    __tablename__ = "ranking_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    results: Mapped[list] = mapped_column(JSON, default=list)


class Roadmap(Base):
    """A generated learning roadmap, saved as shown to the student."""

    __tablename__ = "roadmaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    family: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    content: Mapped[dict] = mapped_column(JSON, default=dict)


class Feedback(Base):
    """A student's thumbs up/down (kind="thumb", value -1/1) or a grader's
    relevance grade (kind="grade", value 0-3) for one job and one resume."""

    __tablename__ = "feedback"
    __table_args__ = (UniqueConstraint("resume_id", "job_id", "kind", "grader"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    value: Mapped[int] = mapped_column(Integer)
    grader: Mapped[str] = mapped_column(String(80), default="")  # "" for normal students
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class ProgressItem(Base):
    """A roadmap skill a student marked as learned."""

    __tablename__ = "progress"
    __table_args__ = (UniqueConstraint("user_id", "skill_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[str] = mapped_column(String(200))
    label: Mapped[str] = mapped_column(String(300))
    family: Mapped[str] = mapped_column(String(40), default="")  # role it was learned for
    done_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Application(Base):
    """A job the student saved, and how far their application got."""

    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("user_id", "job_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="saved")  # see APPLICATION_STATUSES
    note: Mapped[str] = mapped_column(String(1000), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


APPLICATION_STATUSES = ("saved", "applied", "interview", "offer", "rejected")


class EvalProfile(Base):
    """A resume in the evaluation set, with the role family used for its random jobs."""

    __tablename__ = "eval_profiles"

    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), primary_key=True)
    family: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class EvalPoolItem(Base):
    """One job in a profile's grading pool, and which method put it there."""

    __tablename__ = "eval_pool"
    __table_args__ = (UniqueConstraint("resume_id", "job_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("eval_profiles.resume_id", ondelete="CASCADE"), index=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(String(20))  # bm25 / dense / random
    position: Mapped[int] = mapped_column(Integer)  # shuffled order shown to graders


class SkillLabel(Base):
    """An annotator's verdict on one skill of a resume, for extraction F1.
    verdict: correct (extracted and right), wrong (extracted but not a skill there),
    missed (in the resume but not extracted)."""

    __tablename__ = "skill_labels"
    __table_args__ = (UniqueConstraint("resume_id", "annotator", "skill_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    annotator: Mapped[str] = mapped_column(String(80))
    skill_id: Mapped[str] = mapped_column(String(200))
    label: Mapped[str] = mapped_column(String(300))
    verdict: Mapped[str] = mapped_column(String(10))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


def _add_missing_columns(engine) -> None:
    """Tiny migration for old local databases: add columns that newer code expects."""
    wanted = {"resumes": {"user_id": "INTEGER REFERENCES users(id)", "access_key": "VARCHAR(48)"},
              "jobs": {"salary": "VARCHAR(80) DEFAULT ''"}}
    insp = inspect(engine)
    with engine.begin() as conn:
        for table, cols in wanted.items():
            if not insp.has_table(table):
                continue
            have = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols.items():
                if name not in have:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
        if insp.has_table("resumes"):  # old resumes get a key too
            for (rid,) in conn.execute(text("SELECT id FROM resumes WHERE access_key IS NULL OR access_key = ''")).all():
                conn.execute(text("UPDATE resumes SET access_key = :k WHERE id = :i"), {"k": new_access_key(), "i": rid})


def make_session_factory(database_url: str):
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        if database_url.startswith("sqlite:///"):
            Path(database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    for prefix in ("postgres://", "postgresql://"):
        if database_url.startswith(prefix):
            database_url = "postgresql+psycopg://" + database_url[len(prefix):]
    if database_url.startswith("sqlite"):
        engine = create_engine(database_url, connect_args=connect_args)
    else:  # hosted Postgres: check connections before use (serverless databases drop idle ones)
        engine = create_engine(database_url, pool_pre_ping=True, pool_size=3, max_overflow=2, pool_recycle=300)
    Base.metadata.create_all(engine)
    _add_missing_columns(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)
