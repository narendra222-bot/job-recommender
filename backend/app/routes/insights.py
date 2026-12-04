"""Skill gaps, roadmap, readiness, what-if and the resume-vs-job checker."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select

from ..db import Job, ProgressItem, Resume, Roadmap, User
from ..deps import (check_family, current_user_optional, get_db, get_job_index, get_planner, resume_or_404)
from ..explain import explain
from ..gaps.insights import GOOD_MATCH, what_if
from ..gaps.interview import build_set, load_bank
from ..gaps.study_plan import build_plan
from ..gaps.resume_check import quality_checks, quality_score
from ..jobs.families import FAMILY_NAMES, LEVELS
from ..ranking.profile import resume_level

router = APIRouter(prefix="/api")


def resume_sections(resume: Resume) -> dict[str, str]:
    out: dict[str, str] = {}
    for s in resume.sections:
        out[s.name] = (out.get(s.name, "") + "\n" + s.text).strip()
    return out


def done_skills(db, user: User | None) -> set[str]:
    if user is None:
        return set()
    return set(db.scalars(select(ProgressItem.skill_id).where(ProgressItem.user_id == user.id)).all())


def skills_of(db, resume: Resume, user: User | None, include_done: bool) -> set[str]:
    """Skills from the resume, plus roadmap skills the owner marked as learned."""
    skills = {s.skill_id for s in resume.skills}
    if include_done and user is not None and resume.user_id == user.id:
        skills |= done_skills(db, user)
    return skills


@router.get("/resumes/{resume_id}/gaps")
def skill_gaps(resume_id: int, family: str, top: int = 8, db=Depends(get_db), planner=Depends(get_planner),
               user=Depends(current_user_optional)):
    check_family(family)
    resume = resume_or_404(db, resume_id, user)
    g = planner.gaps({s.skill_id for s in resume.skills}, family, top=min(top, 20))
    g["gaps"] = [{"skill": x.label, "share": round(x.share, 3), "weight": round(x.weight, 3)} for x in g["gaps"]]
    return g


@router.get("/resumes/{resume_id}/roadmap")
def roadmap(resume_id: int, family: str, max_steps: int = 8, db=Depends(get_db), planner=Depends(get_planner),
            index=Depends(get_job_index), user=Depends(current_user_optional)):
    """Roadmap from the resume. Each step also says how many more jobs it opens up,
    and (when logged in) whether the student already marked it as learned."""
    check_family(family)
    resume = resume_or_404(db, resume_id, user)
    skills = {s.skill_id for s in resume.skills}
    content = planner.roadmap(skills, family, max_steps=min(max_steps, 15))
    level, _ = resume_level(resume_sections(resume))
    gains = what_if(planner, index, skills, [s["skill_id"] for s in content.get("steps", [])], family, level)
    more = {r["skill_id"]: r["more_jobs"] for r in gains["skills"]}
    done = done_skills(db, user) if user is not None and resume.user_id == user.id else set()
    for s in content.get("steps", []):
        s["more_jobs"] = more.get(s["skill_id"], 0)
        s["done"] = s["skill_id"] in done
    content["good_matches_now"] = gains["good_matches_now"]
    content["jobs_in_scope"] = gains["jobs_in_scope"]
    content["level"] = level
    db.add(Roadmap(resume_id=resume.id, family=family, content=content))
    db.commit()
    return content


@router.get("/resumes/{resume_id}/plan")
def study_plan(resume_id: int, family: str, hours: int = 6, max_steps: int = 8, db=Depends(get_db),
               planner=Depends(get_planner), index=Depends(get_job_index), user=Depends(current_user_optional)):
    """The roadmap as a week-by-week plan for `hours` hours of study a week."""
    road = roadmap(resume_id, family, max_steps=max_steps, db=db, planner=planner, index=index, user=user)
    plan = build_plan(road.get("steps", []), hours)
    return {"family": family, "family_name": road.get("family_name", family), **plan}


@router.get("/resumes/{resume_id}/interview")
def interview(resume_id: int, family: str, request: Request, db=Depends(get_db), planner=Depends(get_planner),
              user=Depends(current_user_optional)):
    """Practice questions for a role: on the skills you have and the ones you are missing."""
    check_family(family)
    resume = resume_or_404(db, resume_id, user)
    roles = planner.readiness_all(skills_of(db, resume, user, True))
    role = next((r for r in roles if r["family"] == family), None)
    if role is None:
        raise HTTPException(404, "Role not found.")
    bank = load_bank(str(request.app.state.settings.interview_path))
    out = build_set(role["covered"][:6], role["missing"][:5], bank)
    return {"family": family, "family_name": FAMILY_NAMES.get(family, family), **out}


@router.get("/resumes/{resume_id}/readiness")
def readiness(resume_id: int, include_done: bool = True, db=Depends(get_db), planner=Depends(get_planner),
              user=Depends(current_user_optional)):
    """Readiness (0-100) for every role, best fit first."""
    resume = resume_or_404(db, resume_id, user)
    from_resume = planner.readiness_all({s.skill_id for s in resume.skills})
    with_done = planner.readiness_all(skills_of(db, resume, user, include_done))
    done_score = {r["family"]: r["score"] for r in with_done}
    rows = [{**r, "score_with_progress": done_score.get(r["family"], r["score"])} for r in from_resume]
    rows.sort(key=lambda r: (-r["score_with_progress"], -r["jobs"]))
    return {"resume_id": resume.id, "best_fit": rows[0]["family"] if rows else None, "roles": rows}


@router.get("/resumes/{resume_id}/whatif")
def whatif(resume_id: int, family: str | None = None, skills: str = "", top: int = 10, db=Depends(get_db),
           planner=Depends(get_planner), index=Depends(get_job_index), user=Depends(current_user_optional)):
    """How many good-match jobs you have now, and how many each new skill would add.
    skills: comma-separated names (e.g. "Docker,Tableau"). If empty, we try the role's top missing skills."""
    check_family(family)
    resume = resume_or_404(db, resume_id, user)
    have = {s.skill_id for s in resume.skills}
    level, _ = resume_level(resume_sections(resume))
    if skills.strip():
        ids = [sid for name in skills.split(",") if (sid := planner.tax.lookup(name.strip()))]
    else:
        known = planner.known(have)
        pool = planner.learnable(family, 30) if family else [
            s for f in FAMILY_NAMES if f in planner.demand for s in planner.learnable(f, 10)]
        ids = [s for s in dict.fromkeys(pool) if s not in known]
    result = what_if(planner, index, have, ids, family, level)
    result["skills"] = result["skills"][: max(1, min(top, 30))]
    return result


@router.get("/resumes/{resume_id}/match/{job_id}")
def match_check(resume_id: int, job_id: int, db=Depends(get_db), planner=Depends(get_planner),
                index=Depends(get_job_index), user=Depends(current_user_optional)):
    """Compare a resume with one job: skill coverage, what to add, and a resume quality checklist."""
    resume = resume_or_404(db, resume_id, user)
    return match_facts(db, resume, job_id, planner, index)


def match_facts(db, resume, job_id: int, planner, index) -> dict:
    """The comparison itself (the caller has already checked access to the resume)."""
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Job not found.")
    sections = resume_sections(resume)
    have = {s.skill_id for s in resume.skills}
    known = planner.known(have)
    job_entry = index.by_id.get(job.id)
    job_skills = job_entry.skills if job_entry else frozenset()
    by_idf = lambda ids: sorted(ids, key=lambda s: -index.idf.get(s, 1.0))  # noqa: E731

    # Skills the job wants that appear in the resume, but not in the Skills section.
    not_listed = [s.label for s in resume.skills
                  if s.skill_id in job_skills and "skills" in sections and "skills" not in s.sections]

    level, years = resume_level(sections)
    gap = abs(LEVELS.index(level) - LEVELS.index(job.seniority))
    level_note = {0: "Your level matches this job.",
                  1: "This job is one level away from yours. Still worth applying."}.get(
        gap, "This job is two levels above yours. Apply only if you have strong related work.")
    if job.min_years:
        level_note += f" It asks for {job.min_years}+ years of experience."

    words = len(resume.raw_text.split())
    columns = [p["columns"] for p in (resume.parse_debug or {}).get("pages", [])]
    checks = quality_checks(sections, resume.contact or {}, columns, words)
    coverage = index.coverage(known, job_skills)
    tips = []
    missing = by_idf(job_skills - known)
    if not_listed:
        tips.append(f"Add {', '.join(not_listed[:4])} to your Skills section. They are in your resume "
                    "but only inside other sections, and ATS tools look at the Skills list.")
    if missing:
        tips.append(f"The most important missing skill for this job is {planner.label(missing[0])}. "
                    "If you have used it, mention it with a project; if not, it is a good next step.")
    tips += [c.get("tip") or c["detail"] for c in checks if c["status"] == "bad"]
    return {
        "job": {"id": job.id, "title": job.title, "company": job.company, "seniority": job.seniority,
                "family": job.family, "family_name": FAMILY_NAMES.get(job.family, job.family)},
        "skill_match": round(100 * coverage),
        "good_match": coverage >= GOOD_MATCH,
        "have": [planner.label(s) for s in by_idf(job_skills & have)],
        "implied": [planner.label(s) for s in by_idf((job_skills & known) - have)],
        "missing": [planner.label(s) for s in missing],
        "not_in_skills_section": not_listed,
        "level": {"yours": level, "years": years, "job": job.seniority, "note": level_note},
        "quality_score": quality_score(checks),
        "checks": checks,
        "tips": tips[:5],
    }


_EXPLAIN_CACHE: dict = {}


@router.get("/resumes/{resume_id}/explain/{job_id}")
def explain_match(resume_id: int, job_id: int, request: Request, db=Depends(get_db), planner=Depends(get_planner),
                  index=Depends(get_job_index), user=Depends(current_user_optional)):
    """Plain-English explanation of one match (local LLM if running, else a template)."""
    m = match_check(resume_id, job_id, db=db, planner=planner, index=index, user=user)
    return explain(_learnable(m, planner), request.app.state.settings, _EXPLAIN_CACHE, (resume_id, job_id))


def _learnable(m: dict, planner) -> dict:
    """Advice is about learnable skills: leave soft skills ("Multitask") out of "what to add"."""
    soft = {s.name for s in planner.tax.skills.values() if s.type == "soft"} if planner.tax else set()
    return {**m, "missing": [x for x in m["missing"] if x not in soft]}


# One background worker: explanations for the top jobs are written while the student
# reads the list, one at a time, so the laptop is never asked for several at once.
_WARM = ThreadPoolExecutor(max_workers=1, thread_name_prefix="explain-warm")


def warm_explanations(app, resume_id: int, job_ids: list[int]) -> None:
    """Queue explanations for these jobs (only with the real models, not in tests)."""
    if app.state.encoder is not None or not job_ids:
        return
    todo = [j for j in job_ids if (resume_id, j) not in _EXPLAIN_CACHE]
    if todo:
        _WARM.submit(_warm, app, resume_id, todo)


def _warm(app, resume_id: int, job_ids: list[int]) -> None:
    state = app.state
    if state.planner is None:
        return
    try:
        req = SimpleNamespace(app=app)
        index = get_job_index(req, state.planner.tax)
        with state.Session() as db:
            resume = db.get(Resume, resume_id)
            if resume is None:
                return
            for job_id in job_ids:
                if (resume_id, job_id) in _EXPLAIN_CACHE:
                    continue
                m = match_facts(db, resume, job_id, state.planner, index)
                explain(_learnable(m, state.planner), state.settings, _EXPLAIN_CACHE, (resume_id, job_id))
    except Exception:  # noqa: BLE001 - warming is best effort; the drawer asks again if needed
        pass


@router.get("/catalogue/stats")
def catalogue_stats(planner=Depends(get_planner)):
    return {**planner.catalogue.stats(), "prerequisite_problems": planner.graph.problems}
