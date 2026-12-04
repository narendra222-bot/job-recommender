"""App settings. Override any value with an env var, e.g. JR_DATABASE_URL."""

from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JR_", env_file=PROJECT_ROOT / ".env", extra="ignore",
                                      populate_by_name=True)

    # SQLite for local dev. For Postgres use:
    # JR_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/jobrec
    # JR_DATABASE_URL, or DATABASE_URL as set by hosting add-ons (Vercel + Neon).
    database_url: str = Field(default=f"sqlite:///{PROJECT_ROOT / 'data' / 'app.db'}",
                              validation_alias=AliasChoices("JR_DATABASE_URL", "DATABASE_URL", "database_url"))
    # Load models in the background at start-up (scripts and serverless can switch it off).
    warm_start: bool = True
    # Load the cross-encoder for "AI rerank" (needs ~90 MB more; off on Vercel).
    rerank_model: bool = True
    # Take the client address from X-Forwarded-For (only behind a trusted proxy such as Vercel).
    trust_forwarded_for: bool = False
    upload_dir: Path = PROJECT_ROOT / "data" / "uploads"
    max_upload_mb: int = 10  # phone scans of a 2-page resume can be 5-8 MB
    # Built by scripts/build_taxonomy.py
    taxonomy_path: Path = PROJECT_ROOT / "data" / "taxonomy" / "skills.json"
    # Built by scripts/build_jobs.py
    index_dir: Path = PROJECT_ROOT / "data" / "index"
    # Downloaded embedding / reranker models
    model_dir: Path = PROJECT_ROOT / "data" / "models"
    # Roadmap inputs (hand-written, plus link check results from scripts/check_links.py)
    prerequisites_path: Path = PROJECT_ROOT / "data" / "taxonomy" / "prerequisites.yaml"
    catalogue_path: Path = PROJECT_ROOT / "data" / "catalogue" / "resources.yaml"
    link_checks_path: Path = PROJECT_ROOT / "data" / "catalogue" / "link_checks.json"
    # Hand-written interview practice questions
    interview_path: Path = PROJECT_ROOT / "data" / "interview" / "questions.yaml"
    # Login tokens are signed with this. Set JR_APP_SECRET in production;
    # otherwise a random one is created in secret_file.
    app_secret: str = ""
    secret_file: Path = PROJECT_ROOT / "data" / ".app_secret"
    # Built frontend (cd frontend && pnpm build). When it exists the API also serves the
    # web app, so one server (or one Docker container) runs everything.
    static_dir: Path = PROJECT_ROOT / "frontend" / "dist"
    # Per-IP request limits (see ratelimit.py). Keep on for any public link.
    rate_limits: bool = True
    # Password for the team tools (evaluation, grading, feedback export). Empty = open,
    # which is fine on a laptop; ALWAYS set JR_TEAM_PASSWORD before putting the app online.
    team_password: str = ""
    # Optional local LLM (Ollama) for plain-English match explanations.
    # When it is not running, a template explanation is used instead.
    llm_url: str = "http://localhost:11434"  # empty = no LLM, template explanations only
    llm_model: str = "qwen2.5:3b"
    llm_timeout: float = 60.0


    @field_validator("database_url")
    @classmethod
    def _driver(cls, v: str) -> str:
        """Hosted Postgres gives "postgres://" or "postgresql://" URLs; use the psycopg 3 driver."""
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v


settings = Settings()
