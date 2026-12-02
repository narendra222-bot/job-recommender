"""FastAPI app. Run with:  uv run uvicorn app.main:app --reload --app-dir backend"""

import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from pydantic import BaseModel

from sqlalchemy import func, select

from .config import Settings, settings as default_settings
from .db import Job, RankingRun, Resume, ResumeSection, ResumeSkill, Roadmap, make_session_factory
from .gaps.catalogue import Catalogue
from .gaps.planner import TOO_BROAD, Planner, PrereqGraph, load_demand
from .jobs.families import FAMILY_NAMES
from .parsing import file_type_of, parse_resume
from .ranking.profile import build_profile
from .ranking.recommender import Recommender
from .ranking.rerank import Reranker, default_reranker
from .ranking.store import indexes_exist, load_recommender
from .search.dense import Encoder, default_encoder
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


def create_app(settings: Settings = default_settings, encoder: Encoder | None = None,
               reranker: Reranker | None | str = "default") -> FastAPI:
    """encoder / reranker: models for search. Tests pass small fake ones (or reranker=None)."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        app.state.Session = make_session_factory(settings.database_url)
        app.state.recommender = None
        yield

    app = FastAPI(title="Job Recommender API", version="0.1.0", lifespan=lifespan)

    def get_recommender(request: Request) -> Recommender:
        """Loaded on first use (the embedding model takes a few seconds to load)."""
        if request.app.state.recommender is None:
            if not indexes_exist(settings.index_dir):
                raise HTTPException(503, "Job indexes are not built. Run: uv run python scripts/build_jobs.py")
            enc = encoder or default_encoder(str(settings.model_dir))
            rr = default_reranker(str(settings.model_dir)) if reranker == "default" else reranker
            with request.app.state.Session() as s:
                request.app.state.recommender = load_recommender(s, settings.index_dir, enc, rr)
            if request.app.state.recommender is None:
                raise HTTPException(503, "No jobs in the database. Run: uv run python scripts/build_jobs.py")
        return request.app.state.recommender

    def get_db(request: Request):
        db = request.app.state.Session()
        try:
            yield db
        finally:
            db.close()

    def taxonomy():
        return load_taxonomy(str(settings.taxonomy_path))

    def soft_skill_names() -> set[str]:
        tax = taxonomy()
        return {s.name for s in tax.skills.values() if s.type == "soft"} if tax else set()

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

    # --- jobs ----------------------------------------------------------------

    @app.get("/api/families")
    def list_families(db=Depends(get_db)):
        counts = dict(db.execute(select(Job.family, func.count()).group_by(Job.family)).all())
        return [{"id": f, "name": name, "jobs": counts.get(f, 0)} for f, name in FAMILY_NAMES.items()]

    @app.get("/api/jobs")
    def list_jobs(family: str | None = None, q: str | None = None, limit: int = 20, offset: int = 0,
                  db=Depends(get_db)):
        stmt = select(Job).order_by(Job.posted_at.desc().nulls_last(), Job.id)
        if family:
            stmt = stmt.where(Job.family == family)
        if q:
            stmt = stmt.where(Job.title.ilike(f"%{q}%"))
        jobs = db.scalars(stmt.limit(min(limit, 100)).offset(offset)).all()
        return [{"id": j.id, "title": j.title, "company": j.company, "location": j.location, "family": j.family,
                 "seniority": j.seniority, "posted_at": j.posted_at} for j in jobs]

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: int, db=Depends(get_db)):
        j = db.get(Job, job_id)
        if j is None:
            raise HTTPException(404, "Job not found.")
        return {"id": j.id, "title": j.title, "company": j.company, "location": j.location, "country": j.country,
                "remote": j.remote, "employment_type": j.employment_type, "posted_at": j.posted_at, "url": j.url,
                "family": j.family, "seniority": j.seniority, "min_years": j.min_years, "source": j.source,
                "skills": sorted((s.label for s in j.skills), key=str.lower), "text": j.text}

    # --- recommendations -------------------------------------------------------

    @app.get("/api/resumes/{resume_id}/recommendations")
    def recommend(request: Request, resume_id: int, k: int = 10, family: str | None = None,
                  remote_only: bool = False, country: str | None = None, rerank: bool = True,
                  db=Depends(get_db), rec: Recommender = Depends(get_recommender)):
        resume = db.get(Resume, resume_id)
        if resume is None:
            raise HTTPException(404, "Resume not found.")
        if family and family not in FAMILY_NAMES:
            raise HTTPException(400, f"Unknown family. Use one of: {', '.join(FAMILY_NAMES)}")
        profile = build_profile([(s.name, s.text) for s in resume.sections],
                                {s.skill_id: s.label for s in resume.skills})
        results = rec.recommend(profile, k=min(k, 50), family=family, remote_only=remote_only, country=country,
                                rerank=rerank)
        # "Missing" should list learnable skills only, the same way the roadmap does:
        # not soft skills, not very broad terms, and not basics implied by what you know.
        planner = get_planner(request)
        known = {planner.label(s) for s in planner.known(set(profile.skills))}
        skip = known | soft_skill_names() | TOO_BROAD
        for r in results:
            r["missing_skills"] = [m for m in r["missing_skills"] if m not in skip][:6]
        config = {"k": k, "family": family, "remote_only": remote_only, "country": country,
                  "weights": rec.weights, "level": profile.level,
                  "reranked": rerank and rec.reranker is not None}
        db.add(RankingRun(resume_id=resume.id, config=config, results=results))
        db.commit()
        return {"resume_id": resume.id, "your_level": profile.level, "notes": profile.notes, "results": results}

    # --- skill gaps and roadmap -----------------------------------------------

    def get_planner(request: Request) -> Planner:
        if getattr(request.app.state, "planner", None) is None:
            tax = taxonomy()
            if tax is None:
                raise HTTPException(503, "Skill list is not built. Run: uv run python scripts/build_taxonomy.py")
            with request.app.state.Session() as s:
                demand = load_demand(s, tax)
            if not demand:
                raise HTTPException(503, "No jobs in the database. Run: uv run python scripts/build_jobs.py")
            graph = PrereqGraph.load(settings.prerequisites_path, tax)
            cat = Catalogue.load(settings.catalogue_path, settings.link_checks_path, tax)
            request.app.state.planner = Planner(demand, graph, cat, tax)
        return request.app.state.planner

    def resume_or_404(db, resume_id: int) -> Resume:
        resume = db.get(Resume, resume_id)
        if resume is None:
            raise HTTPException(404, "Resume not found.")
        return resume

    def check_family(family: str) -> None:
        if family not in FAMILY_NAMES:
            raise HTTPException(400, f"Unknown family. Use one of: {', '.join(FAMILY_NAMES)}")

    @app.get("/api/resumes/{resume_id}/gaps")
    def skill_gaps(resume_id: int, family: str, top: int = 8, db=Depends(get_db),
                   planner: Planner = Depends(get_planner)):
        check_family(family)
        resume = resume_or_404(db, resume_id)
        g = planner.gaps({s.skill_id for s in resume.skills}, family, top=min(top, 20))
        g["gaps"] = [{"skill": x.label, "share": round(x.share, 3), "weight": round(x.weight, 3)} for x in g["gaps"]]
        return g

    @app.get("/api/resumes/{resume_id}/roadmap")
    def roadmap(resume_id: int, family: str, max_steps: int = 8, db=Depends(get_db),
                planner: Planner = Depends(get_planner)):
        check_family(family)
        resume = resume_or_404(db, resume_id)
        content = planner.roadmap({s.skill_id for s in resume.skills}, family, max_steps=min(max_steps, 15))
        db.add(Roadmap(resume_id=resume.id, family=family, content=content))
        db.commit()
        return content

    @app.get("/api/market")
    def market(family: str | None = None, top: int = 15, planner: Planner = Depends(get_planner)):
        """Most asked-for skills per role family (share of that family's jobs)."""
        def top_skills(fam: str, n: int) -> list[dict]:
            d = planner.demand[fam]
            ranked = sorted(d.counts, key=lambda s: -d.counts[s])[:n]
            return [{"skill": d.labels[s], "type": d.types[s], "share": round(d.share(s), 3)} for s in ranked]

        if family:
            check_family(family)
            if family not in planner.demand:
                return {"family": family, "jobs": 0, "skills": []}
            return {"family": family, "name": FAMILY_NAMES[family], "jobs": planner.demand[family].jobs,
                    "skills": top_skills(family, min(top, 50))}
        return [{"family": f, "name": FAMILY_NAMES[f], "jobs": planner.demand[f].jobs, "skills": top_skills(f, 5)}
                for f in FAMILY_NAMES if f in planner.demand]

    @app.get("/api/catalogue/stats")
    def catalogue_stats(planner: Planner = Depends(get_planner)):
        return {**planner.catalogue.stats(), "prerequisite_problems": planner.graph.problems}

    return app


app = create_app()
