"""Turn a parsed resume into what the ranker needs: skills, texts and a level."""

import re
from dataclasses import dataclass, field

from ..jobs.families import level_from_years

# Sections that describe what the student can do. Used for search text.
CONTENT_SECTIONS = ("summary", "skills", "experience", "internships", "projects", "certifications", "other")

_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b[^.\n]{0,40}?\bexperience", re.I)


@dataclass
class Profile:
    skills: dict[str, str]  # skill_id -> label
    search_text: str  # for BM25
    embed_text: str  # for the sentence encoder
    level: str  # entry / mid / senior
    years: int | None = None
    notes: list[str] = field(default_factory=list)


def first_words(text: str, n: int) -> str:
    return " ".join(text.split()[:n])


def resume_level(sections: dict[str, str]) -> tuple[str, int | None]:
    """Students are entry level unless the resume clearly says "N years of experience"."""
    text = "\n".join(sections.get(s, "") for s in ("summary", "experience", "header"))
    years = [int(m.group(1)) for m in _YEARS.finditer(text) if 0 < int(m.group(1)) <= 40]
    y = max(years) if years else None
    return (level_from_years(y) or "entry"), y


def build_profile(sections: list[tuple[str, str]], skills: dict[str, str]) -> Profile:
    by_name: dict[str, str] = {}
    for name, text in sections:
        by_name[name] = (by_name.get(name, "") + "\n" + text).strip()
    content = "\n".join(by_name[s] for s in CONTENT_SECTIONS if s in by_name)
    if not content:  # no headings found: use everything
        content = "\n".join(t for _, t in sections)

    labels = list(skills.values())
    level, years = resume_level(by_name)
    search_text = " ".join(labels) + "\n" + content
    embed_text = f"Skills: {', '.join(labels[:30])}. " + first_words(content, 200)
    notes = [] if skills else ["No skills were found in the resume, so matching uses only the text."]
    return Profile(skills=skills, search_text=search_text, embed_text=embed_text, level=level, years=years,
                   notes=notes)


def job_embed_text(title: str, skill_labels: list[str], text: str) -> str:
    return f"{title}. Skills: {', '.join(skill_labels[:25])}. " + first_words(text, 180)
