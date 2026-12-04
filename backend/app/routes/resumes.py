"""Resume upload and parsed results."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel

from ..db import EvalProfile, Resume, ResumeSection, ResumeSkill, User
from ..erase import erase_resume
from ..deps import current_user_optional, get_db, get_settings, get_taxonomy, get_taxonomy_or_none, resume_or_404
from ..parsing import file_type_of, parse_resume
from ..skills.extract import extract_skills, summarize

router = APIRouter(prefix="/api")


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
    uploaded_at: str
    owned: bool  # saved to an account
    access_key: str = ""  # keep it to open this resume again without an account
    contact: dict
    warnings: list[str]
    columns_per_page: list[int]
    sections: list[SectionOut]
    skills: list[SkillOut]


class TextIn(BaseModel):
    text: str
    section: str = "skills"


def skill_out(row: dict) -> SkillOut:
    matched = list(dict.fromkeys(e["matched"] for e in row["evidence"]))
    return SkillOut(**{k: row[k] for k in ("skill_id", "label", "type", "count", "sections")}, matched=matched)


def to_out(r: Resume) -> ResumeOut:
    return ResumeOut(
        id=r.id,
        filename=r.filename,
        file_type=r.file_type,
        uploaded_at=r.uploaded_at.isoformat(),
        owned=r.user_id is not None,
        access_key=r.access_key or "",
        contact=r.contact or {},
        warnings=r.warnings or [],
        columns_per_page=[p["columns"] for p in (r.parse_debug or {}).get("pages", [])],
        sections=[SectionOut(name=s.name, heading=s.heading, detected_by=s.detected_by, text=s.text)
                  for s in r.sections],
        skills=[skill_out({"skill_id": s.skill_id, "label": s.label, "type": s.type, "count": s.count,
                           "sections": s.sections, "evidence": s.evidence}) for s in r.skills],
    )


@router.get("/health")
def health(tax=Depends(get_taxonomy_or_none)):
    return {"status": "ok", "skills_in_taxonomy": len(tax) if tax else 0}


@router.post("/skills/extract", response_model=list[SkillOut])
def extract_from_text(body: TextIn, tax=Depends(get_taxonomy)):
    """Find skills in any text. Handy for quick testing."""
    mentions = extract_skills([(body.section, body.text.splitlines())], tax)
    return [skill_out(r) for r in summarize(mentions)]


@router.post("/resumes", response_model=ResumeOut, status_code=201)
async def upload_resume(file: UploadFile, db=Depends(get_db), settings=Depends(get_settings),
                        tax=Depends(get_taxonomy_or_none), user: User | None = Depends(current_user_optional)):
    file_type = file_type_of(file.filename or "")
    if file_type is None:
        raise HTTPException(400, "Please upload a PDF, DOCX or TXT file, or a photo of your resume (JPG or PNG).")
    data = await file.read()
    if not data:
        raise HTTPException(400, "The file is empty.")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File is bigger than {settings.max_upload_mb} MB.")

    try:
        result = parse_resume(data, file_type)
    except Exception as exc:  # broken or password-protected files
        raise HTTPException(422, f"Could not read this file: {exc}") from exc

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    stored = settings.upload_dir / f"{uuid.uuid4().hex}.{file_type}"
    stored.write_bytes(data)

    skill_rows: list[dict] = []
    if tax is None:
        result.warnings.append("Skill list is not built yet, so no skills were extracted.")
    else:
        skill_rows = summarize(extract_skills([(s.name, s.lines) for s in result.sections], tax))

    resume = Resume(
        user_id=user.id if user else None,
        filename=file.filename,
        file_type=file_type,
        stored_path=str(stored),
        raw_text=result.text,
        parse_debug=result.debug(),
        warnings=result.warnings,
        contact=result.contact,
        sections=[ResumeSection(position=i, name=s.name, heading=s.heading, detected_by=s.detected_by, text=s.text)
                  for i, s in enumerate(result.sections)],
        skills=[ResumeSkill(position=i, **{k: r[k] for k in ("skill_id", "label", "type", "count", "sections",
                                                         "evidence")})
                for i, r in enumerate(skill_rows)],
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return to_out(resume)


@router.get("/resumes/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, db=Depends(get_db), user=Depends(current_user_optional)):
    return to_out(resume_or_404(db, resume_id, user))


@router.get("/resumes/{resume_id}/debug")
def get_resume_debug(resume_id: int, db=Depends(get_db), user=Depends(current_user_optional)):
    """Every parsed line with page, column, position and font. For debugging."""
    resume = resume_or_404(db, resume_id, user)
    return {"id": resume.id, "raw_text": resume.raw_text, **(resume.parse_debug or {})}


@router.delete("/resumes/{resume_id}", status_code=204)
def delete_resume(resume_id: int, db=Depends(get_db), user: User | None = Depends(current_user_optional)):
    """Delete a resume and everything made from it (needs the account or the resume's key)."""
    resume = resume_or_404(db, resume_id, user)
    if db.get(EvalProfile, resume_id):
        raise HTTPException(409, "This resume is in the team's evaluation set. Ask the team to remove it first.")
    erase_resume(db, resume)
    db.commit()
