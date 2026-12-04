"""Shared FastAPI dependencies. Heavy objects (models, indexes, demand tables)
are built on first use and kept in app.state."""

import hmac
import threading
from contextvars import ContextVar
from types import SimpleNamespace

from fastapi import Depends, HTTPException, Request

from .auth import load_secret, read_token
from .config import Settings
from .db import Resume, User
from .gaps.catalogue import Catalogue
from .gaps.insights import JobSkillIndex
from .gaps.planner import Planner, PrereqGraph, load_demand
from .jobs.families import FAMILY_NAMES
from .ranking.recommender import Recommender
from .ranking.rerank import default_reranker
from .ranking.store import indexes_exist, load_recommender
from .search.dense import default_encoder
from .skills.taxonomy import Taxonomy, load_taxonomy

NOT_BUILT_TAX = "Skill list is not built. Run: uv run python scripts/build_taxonomy.py"
NOT_BUILT_JOBS = "No jobs in the database. Run: uv run python scripts/build_jobs.py"


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request):
    db = request.app.state.Session()
    try:
        yield db
    finally:
        db.close()


def get_taxonomy_or_none(request: Request) -> Taxonomy | None:
    return load_taxonomy(str(get_settings(request).taxonomy_path))


def get_taxonomy(request: Request) -> Taxonomy:
    tax = get_taxonomy_or_none(request)
    if tax is None:
        raise HTTPException(503, NOT_BUILT_TAX)
    return tax


# Heavy objects are built once; the lock stops the start-up warm-up thread and a first
# request from building the same thing twice at the same time.
_build_lock = threading.RLock()


def get_recommender(request: Request) -> Recommender:
    """Loaded on first use (the embedding model takes a few seconds to load)."""
    state = request.app.state
    if state.recommender is not None:
        return state.recommender
    with _build_lock:
        return _build_recommender(request, state)


def _build_recommender(request: Request, state) -> Recommender:
    if state.recommender is None:
        settings = get_settings(request)
        if not indexes_exist(settings.index_dir):
            raise HTTPException(503, "Job indexes are not built. Run: uv run python scripts/build_jobs.py")
        enc = state.encoder or default_encoder(str(settings.model_dir))
        if state.reranker == "default":
            rr = default_reranker(str(settings.model_dir)) if settings.rerank_model else None
        else:
            rr = state.reranker
        with state.Session() as s:
            state.recommender = load_recommender(s, settings.index_dir, enc, rr)
        if state.recommender is None:
            raise HTTPException(503, NOT_BUILT_JOBS)
    return state.recommender


def get_planner(request: Request, tax: Taxonomy = Depends(get_taxonomy)) -> Planner:
    state = request.app.state
    if state.planner is not None:
        return state.planner
    with _build_lock:
        return _build_planner(request, state, tax)


def _build_planner(request: Request, state, tax: Taxonomy) -> Planner:
    if state.planner is None:
        settings = get_settings(request)
        with state.Session() as s:
            demand = load_demand(s, tax)
        if not demand:
            raise HTTPException(503, NOT_BUILT_JOBS)
        graph = PrereqGraph.load(settings.prerequisites_path, tax)
        cat = Catalogue.load(settings.catalogue_path, settings.link_checks_path, tax)
        state.planner = Planner(demand, graph, cat, tax)
    return state.planner


def get_job_index(request: Request, tax: Taxonomy = Depends(get_taxonomy)) -> JobSkillIndex:
    state = request.app.state
    if state.job_index is not None:
        return state.job_index
    with _build_lock:
        return _build_job_index(state, tax)


def _build_job_index(state, tax: Taxonomy) -> JobSkillIndex:
    if state.job_index is None:
        with state.Session() as s:
            state.job_index = JobSkillIndex.load(s, tax)
        if not state.job_index.jobs:
            state.job_index = None
            raise HTTPException(503, NOT_BUILT_JOBS)
    return state.job_index


def secret(request: Request) -> bytes:
    state = request.app.state
    if state.secret is None:
        s = get_settings(request)
        state.secret = load_secret(s.app_secret, s.secret_file)
    return state.secret


def current_user_optional(request: Request, db=Depends(get_db)) -> User | None:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    uid = read_token(header[7:].strip(), secret(request))
    return db.get(User, uid) if uid else None


def current_user(user: User | None = Depends(current_user_optional)) -> User:
    if user is None:
        raise HTTPException(401, "Please log in.")
    return user


# The X-Resume-Key header of the current request (set by a middleware in main.py),
# so every route that opens a resume checks it without extra parameters.
resume_key: ContextVar[str | None] = ContextVar("resume_key", default=None)
# The X-Team-Key header (team password), set by the same middleware.
team_key: ContextVar[str | None] = ContextVar("team_key", default=None)


def team_ok(request: Request) -> bool:
    """True when no team password is set (local use) or the request carries it."""
    password = request.app.state.settings.team_password
    return not password or hmac.compare_digest((team_key.get() or "").encode(), password.encode())


def require_team(request: Request) -> None:
    if not team_ok(request):
        raise HTTPException(401, "Team password needed. Turn on Grader mode and enter the team password.")


def resume_or_404(db, resume_id: int, user: User | None = None, trusted: bool = False) -> Resume:
    """A resume saved to an account is only visible to that account. A resume
    uploaded without an account needs its secret key (X-Resume-Key header).
    `trusted`: resumes already in the team's evaluation set (team tools)."""
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(404, "Resume not found.")
    if resume.user_id is not None:
        if user is None or user.id != resume.user_id:
            raise HTTPException(404, "Resume not found.")
    elif not trusted and not (resume.access_key and hmac.compare_digest(resume_key.get() or "", resume.access_key)):
        raise HTTPException(404, "Resume not found.")
    return resume


def check_family(family: str | None) -> None:
    if family and family not in FAMILY_NAMES:
        raise HTTPException(400, f"Unknown family. Use one of: {', '.join(FAMILY_NAMES)}")


def warm_up(app) -> None:
    """Build the models, indexes and tables before the first visitor needs them
    (run in a background thread at start-up; errors are left for the first request)."""
    req = SimpleNamespace(app=app)
    try:
        rec = get_recommender(req)
        tax = get_taxonomy(req)
        get_planner(req, tax)
        get_job_index(req, tax)
        rec.encoder.encode(["warm up"])
        if rec.reranker is not None:
            rec.reranker.score("warm up", ["warm up"])
    except Exception:  # noqa: BLE001 - a missing index etc. is reported by the first real request
        pass
