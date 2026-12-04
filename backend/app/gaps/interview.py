"""Interview practice questions for a role: skills you have, skills you are
learning next, and common HR questions for freshers.

Questions come from a hand-written bank (data/interview/questions.yaml).
Skills that are not in the bank get general questions about that skill.
"""

import hashlib
from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=4)
def load_bank(path: str) -> dict:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    by_name = {}
    for name, entry in (data.get("skills") or {}).items():
        for key in [name, *(entry.get("aliases") or [])]:
            by_name.setdefault(key.lower(), (name, entry["questions"]))
    return {"by_name": by_name, "generic": data.get("generic") or [], "hr": data.get("hr") or []}


def _qid(*parts: str) -> str:
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


def questions_for(skill: str, bank: dict, limit: int = 3) -> list[dict]:
    hit = bank["by_name"].get(skill.lower())
    if hit:
        name, qs = hit
        return [{"id": _qid(name, q["q"]), "skill": skill, "q": q["q"], "level": q.get("level", "basic"),
                 "points": q.get("points", []), "source": "bank"} for q in qs[:limit]]
    return [{"id": _qid(skill, g["q"]), "skill": skill, "q": g["q"].format(skill=skill), "level": g.get("level", "basic"),
             "points": g.get("points", []), "source": "general"} for g in bank["generic"][:limit]]


def build_set(have: list[str], learn: list[str], bank: dict, per_skill: int = 2) -> dict:
    """Questions on skills you have (to prove them) and skills you are learning,
    then HR questions. Skills that share a bank entry (e.g. SQL and PostgreSQL)
    are asked once."""
    seen: set[str] = set()

    def section(skills):
        out = []
        for s in skills:
            for q in questions_for(s, bank, per_skill):
                if q["id"] not in seen:
                    seen.add(q["id"])
                    out.append(q)
        return out

    hr = [{"id": _qid("hr", q["q"]), "skill": "HR", "q": q["q"], "level": "basic", "points": q.get("points", []),
           "source": "bank"} for q in bank["hr"]]
    return {"sections": [
        {"kind": "have", "title": "Skills you have",
         "hint": "Interviewers will check these first. Be ready with an example from a project.",
         "questions": section(have)},
        {"kind": "learn", "title": "Skills you are learning",
         "hint": "Asked often for this role. Know the basics even before you are an expert.",
         "questions": section(learn)},
        {"kind": "hr", "title": "HR and behaviour", "hint": "Asked in almost every fresher interview.", "questions": hr},
    ]}
