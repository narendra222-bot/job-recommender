"""Split resume lines into sections (Skills, Education, ...).

Two ways to spot a heading:
1. Dictionary: the line matches one of 12 common section names. Works even
   with numbering ("2. Skills"), colons, bullets or ALL CAPS.
2. Formatting: for unusual headings, a short line in a clearly bigger font,
   or in ALL CAPS and bold/bigger. Only used after the first real heading,
   so the big name at the top of the resume is not taken as a heading.
"""

import re
import statistics

from .types import Line, Section

SECTION_NAMES: dict[str, list[str]] = {
    "summary": ["summary", "profile", "professional summary", "career objective", "objective",
                "about me", "profile summary", "career summary"],
    "experience": ["experience", "work experience", "professional experience", "employment history",
                   "work history", "employment"],
    "education": ["education", "academic background", "academics", "educational qualification",
                  "educational qualifications", "academic qualifications", "education details"],
    "skills": ["skills", "technical skills", "key skills", "core competencies", "skills and tools",
               "technologies", "tech stack", "skill set", "skillset", "technical proficiency"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "project work",
                 "project"],
    "certifications": ["certifications", "certificates", "courses", "licenses and certifications",
                       "training", "certification", "online courses"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments",
                     "awards and achievements"],
    "internships": ["internships", "internship", "internship experience"],
    "publications": ["publications", "research", "research papers"],
    "languages": ["languages", "languages known"],
    "interests": ["interests", "hobbies", "extracurricular activities", "extra curricular activities",
                  "activities", "hobbies and interests", "extra-curricular activities"],
    "contact": ["contact", "contact information", "personal details", "personal information",
                "contact details"],
}

_LOOKUP = {alias: name for name, aliases in SECTION_NAMES.items() for alias in aliases}

_PREFIX = re.compile(r"^\s*(?:(?:\d+|[ivxIVX]+)[.)]|[•\-–—*#▪●■◦➤►])\s*")


def normalize_heading(text: str) -> str:
    t = _PREFIX.sub("", text).strip().rstrip(":").strip()
    tokens = t.split()
    # Letter-spaced headings like "S K I L L S"
    if len(tokens) >= 3 and all(len(tok) == 1 for tok in tokens):
        t = "".join(tokens)
    t = t.lower().replace("&", " and ")
    return " ".join(t.split())


def dictionary_match(text: str) -> str | None:
    if len(text) > 45:
        return None
    return _LOOKUP.get(normalize_heading(text))


def _looks_like_heading(line: Line, body_size: float) -> bool:
    words = line.text.split()
    if not 1 <= len(words) <= 4 or len(line.text) > 40 or line.text.endswith((".", ",")):
        return False
    letters = [ch for ch in line.text if ch.isalpha()]
    if len(letters) < 3:
        return False
    if line.style_heading:
        return True
    bigger = line.size and body_size and line.size >= body_size + 1.5
    caps = all(ch.isupper() for ch in letters)
    slightly_bigger = line.size and body_size and line.size >= body_size + 0.5
    return bool(bigger or (caps and (line.bold or slightly_bigger)))


def split_sections(lines: list[Line]) -> list[Section]:
    sizes = [ln.size for ln in lines if ln.size]
    body_size = statistics.median(sizes) if sizes else 0.0

    sections = [Section(name="header", heading="", detected_by="start")]
    seen_real_heading = False
    for line in lines:
        name = dictionary_match(line.text)
        if name:
            sections.append(Section(name=name, heading=line.text, detected_by="dictionary"))
            seen_real_heading = True
            continue
        if seen_real_heading and _looks_like_heading(line, body_size):
            sections.append(Section(name="other", heading=line.text, detected_by="formatting"))
            continue
        sections[-1].lines.append(line.text)
    return [s for s in sections if s.lines or s.detected_by != "start"]
