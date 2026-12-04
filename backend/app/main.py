"""FastAPI app. Run with:  uv run uvicorn app.main:app --reload --app-dir backend

Routes live in app/routes/, shared dependencies in app/deps.py.
"""

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import Settings
from .config import settings as default_settings
from .db import make_session_factory
from .deps import resume_key, team_key, warm_up
from .ranking.rerank import Reranker
from .ratelimit import RateLimiter, client_ip
from .routes import account, evaluation, feedback, insights, jobs, resumes, tracker
from .search.dense import Encoder


def create_app(settings: Settings = default_settings, encoder: Encoder | None = None,
               reranker: Reranker | None | str = "default") -> FastAPI:
    """encoder / reranker: models for search. Tests pass small fake ones (or reranker=None)."""

    def init_state(app: FastAPI) -> None:
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        app.state.settings = settings
        app.state.Session = make_session_factory(settings.database_url)
        app.state.encoder = encoder
        app.state.reranker = reranker
        # Built on first use (see deps.py).
        app.state.recommender = None
        app.state.planner = None
        app.state.job_index = None
        app.state.secret = None
        app.state.rec_cache = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Serverless hosts may not send start-up events, so the state is also made eagerly
        # below; here it is made again only if a test or server restarted the app.
        if getattr(app.state, "Session", None) is None:
            init_state(app)
        # Real models (not the small fakes used in tests): load them now, in the background,
        # so the server answers at once and the first visitor does not wait.
        if encoder is None and settings.warm_start:
            threading.Thread(target=warm_up, args=(app,), daemon=True).start()
        yield

    app = FastAPI(title="CareerAI Job Recommender API", version="0.2.0", lifespan=lifespan)
    init_state(app)

    limiter = RateLimiter(settings.rate_limits)

    @app.middleware("http")
    async def limit_requests(request, call_next):
        wait = limiter.check(client_ip(request, settings.trust_forwarded_for), request.method, request.url.path)
        if wait is not None:
            return JSONResponse({"detail": f"Too many requests. Please try again in {wait} seconds."},
                                status_code=429, headers={"Retry-After": str(wait)})
        return await call_next(request)

    @app.middleware("http")
    async def read_resume_key(request, call_next):
        token = resume_key.set(request.headers.get("x-resume-key"))
        team = team_key.set(request.headers.get("x-team-key"))
        try:
            return await call_next(request)
        finally:
            resume_key.reset(token)
            team_key.reset(team)

    for module in (resumes, jobs, insights, feedback, account, evaluation, tracker):
        app.include_router(module.router)
    # The web app (after the API routes, so /api/... is never shadowed).
    if (settings.static_dir / "index.html").exists():
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")
    return app


app = create_app()
