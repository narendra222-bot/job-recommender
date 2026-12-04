"""App settings. Override any value with an env var, e.g. JR_DATABASE_URL."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JR_", env_file=PROJECT_ROOT / ".env", extra="ignore")

    # SQLite for local dev. For Postgres use:
    # JR_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/jobrec
    database_url: str = f"sqlite:///{PROJECT_ROOT / 'data' / 'app.db'}"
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
    llm_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:3b"
    llm_timeout: float = 60.0


settings = Settings()
