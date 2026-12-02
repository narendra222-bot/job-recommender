"""FastAPI app. Run with:  uv run uvicorn app.main:app --reload --app-dir backend"""

import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from pydantic import BaseModel

from .config import Settings, settings as default_settings
from .db import Resume, ResumeSection, ResumeSkill, make_session_factory
from .parsing import file_type_of, parse_resume
from .skills.extract import extract_skills, summarize
from .skills.taxonomy import load_taxonomy


class SectionOut(BaseModel):
    name: str
    heading: str
    detected_by: str
    text: str


class SkillOut(BaseModel):
    skill_id: str
    label: str
    type: str
    count: int
    sections: list[str]
    matched: list[str]  # how it was written in the resume


class ResumeOut(BaseModel):
    id: int
    filename: str
    file_type: str
    contact: dict
    warnings: list[str]
    columns_per_page: list[int]
    sections: list[SectionOut]
    skills: list[SkillOut]


class TextIn(BaseModel):
    text: str
    section: str = "skills"


def _skill_out(row: dict) -> SkillOut:
    matched = list(dict.fromkeys(e["matched"] for e in row["evidence"]))
    return SkillOut(**{k: row[k] for k in ("skill_id", "label", "type", "count", "sections")}, matched=matched)


def create_app(settings: Settings = default_settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        if settings.database_url.startswith("sqlite:///"):
            from pathlib import Path

            Path(settings.database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        app.state.Session = make_session_factory(settings.database_url)
        yield

    app = FastAPI(title="Job Recommender API", version="0.1.0", lifespan=lifespan)

    def get_db(request: Request):
        db = request.app.state.Session()
        try:
            yield db
        finally:
            db.close()

    def taxonomy():
        return load_taxonomy(str(settings.taxonomy_path))

    def to_out(r: Resume) -> ResumeOut:
        return ResumeOut(
            id=r.id,
            filename=r.filename,
            file_type=r.file_type,
            contact=r.contact or {},
            warnings=r.warnings or [],
            columns_per_page=[p["columns"] for p in (r.parse_debug or {}).get("pages", [])],
            sections=[
                SectionOut(name=s.name, heading=s.heading, detected_by=s.detected_by, text=s.text)
                for s in r.sections
            ],
            skills=[
                _skill_out({"skill_id": s.skill_id, "label": s.label, "type": s.type, "count": s.count,
                            "sections": s.sections, "evidence": s.evidence})
                for s in r.skills
            ],
        )

    @app.get("/api/health")
    def health():
        tax = taxonomy()
        return {"status": "ok", "skills_in_taxonomy": len(tax) if tax else 0}

    @app.post("/api/skills/extract", response_model=list[SkillOut])
    def extract_from_text(body: TextIn):
        """Find skills in any text. Handy for quick testing."""
        tax = taxonomy()
        if tax is None:
            raise HTTPException(503, "Skill list is not built. Run: uv run python scripts/build_taxonomy.py")
        mentions = extract_skills([(body.section, body.text.splitlines())], tax)
        return [_skill_out(r) for r in summarize(mentions)]

    @app.post("/api/resumes", response_model=ResumeOut, status_code=201)
    async def upload_resume(file: UploadFile, db=Depends(get_db)):
        file_type = file_type_of(file.filename or "")
        if file_type is None:
            raise HTTPException(400, "Only PDF, DOCX or TXT files are supported.")
        data = await file.read()
        if not data:
            raise HTTPException(400, "The file is empty.")
        if len(data) > settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(413, f"File is bigger than {settings.max_upload_mb} MB.")

        try:
            result = parse_resume(data, file_type)
        except Exception as exc:  # broken or password-protected files
            raise HTTPException(422, f"Could not read this file: {exc}") from exc

        stored = settings.upload_dir / f"{uuid.uuid4().hex}.{file_type}"
        stored.write_bytes(data)

        tax = taxonomy()
        skill_rows: list[dict] = []
        if tax is None:
            result.warnings.append("Skill list is not built yet, so no skills were extracted.")
        else:
            mentions = extract_skills([(s.name, s.lines) for s in result.sections], tax)
            skill_rows = summarize(mentions)

        resume = Resume(
            filename=file.filename,
            file_type=file_type,
            stored_path=str(stored),
            raw_text=result.text,
            parse_debug=result.debug(),
            warnings=result.warnings,
            contact=result.contact,
            sections=[
                ResumeSection(position=i, name=s.name, heading=s.heading, detected_by=s.detected_by, text=s.text)
                for i, s in enumerate(result.sections)
            ],
            skills=[
                ResumeSkill(position=i, **{k: r[k] for k in ("skill_id", "label", "type", "count", "sections",
                                                             "evidence")})
                for i, r in enumerate(skill_rows)
            ],
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return to_out(resume)

    @app.get("/api/resumes/{resume_id}", response_model=ResumeOut)
    def get_resume(resume_id: int, db=Depends(get_db)):
        resume = db.get(Resume, resume_id)
        if resume is None:
            raise HTTPException(404, "Resume not found.")
        return to_out(resume)

    @app.get("/api/resumes/{resume_id}/debug")
    def get_resume_debug(resume_id: int, db=Depends(get_db)):
        """Every parsed line with page, column, position and font. For debugging."""
        resume = db.get(Resume, resume_id)
        if resume is None:
            raise HTTPException(404, "Resume not found.")
        return {"id": resume.id, "raw_text": resume.raw_text, **(resume.parse_debug or {})}

    return app


app = create_app()
