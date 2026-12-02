"""Job coverage and "what-if" numbers.

A job counts as a GOOD MATCH when the student already has at least half of the
job's learnable skills, weighted by IDF (rare skills count more), and the job's
level is at most one step away from the student's (entry <-> mid is fine,
entry <-> senior is not).

What-if: add one skill (plus the basics it implies) and count again.
"""

import math
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import Job
from ..jobs.families import LEVELS
from ..skills.taxonomy import Taxonomy
from .planner import TOO_BROAD, Planner

GOOD_MATCH = 0.5


@dataclass
class JobSkills:
    id: int
    family: str
    seniority: str
    skills: frozenset[str]


class JobSkillIndex:
    def __init__(self, jobs: list[JobSkills]):
        self.jobs = jobs
        self.by_id = {j.id: j for j in jobs}
        n = len(jobs)
        df: dict[str, int] = {}
        for j in jobs:
            for s in j.skills:
                df[s] = df.get(s, 0) + 1
        self.idf = {s: math.log((n + 1) / (c + 1)) + 1.0 for s, c in df.items()}

    @classmethod
    def load(cls, session: Session, tax: Taxonomy) -> "JobSkillIndex":
        def learnable(sid: str, label: str) -> bool:
            s = tax.skills.get(sid)
            return (s is None or s.type != "soft") and label not in TOO_BROAD

        jobs = session.scalars(select(Job).options(selectinload(Job.skills))).all()
        return cls([JobSkills(j.id, j.family, j.seniority,
                              frozenset(s.skill_id for s in j.skills if learnable(s.skill_id, s.label)))
                    for j in jobs])

    def coverage(self, known: set[str], job_skills: frozenset[str]) -> float:
        if not job_skills:
            return 0.0
        w = lambda s: self.idf.get(s, 1.0)  # noqa: E731
        return sum(w(s) for s in job_skills if s in known) / sum(w(s) for s in job_skills)

    def _level_ok(self, level: str | None, job_level: str) -> bool:
        return level is None or abs(LEVELS.index(level) - LEVELS.index(job_level)) <= 1

    def good_matches(self, known: set[str], family: str | None = None, level: str | None = None) -> int:
        return sum(
            1 for j in self.jobs
            if (family is None or j.family == family) and self._level_ok(level, j.seniority)
            and self.coverage(known, j.skills) >= GOOD_MATCH
        )


def what_if(planner: Planner, index: JobSkillIndex, resume: set[str], skills: list[str],
            family: str | None, level: str | None) -> dict:
    """Good-match count now, and with each extra skill learned."""
    known = planner.known(resume)
    base = index.good_matches(known, family, level)
    rows = []
    for sid in skills:
        if sid in known:
            continue
        after = index.good_matches(known | planner.known({sid}), family, level)
        rows.append({"skill_id": sid, "skill": planner.label(sid), "jobs_after": after, "more_jobs": after - base})
    rows.sort(key=lambda r: (-r["more_jobs"], r["skill"]))
    # All the given skills learned together (they often open more jobs than each alone).
    together_known = set(known)
    for sid in skills:
        together_known |= planner.known({sid})
    together = index.good_matches(together_known, family, level)
    scope = sum(1 for j in index.jobs if (family is None or j.family == family) and index._level_ok(level, j.seniority))
    return {"family": family, "level": level, "good_match_rule": f"you have {int(GOOD_MATCH * 100)}%+ of the job's skills",
            "jobs_in_scope": scope, "good_matches_now": base, "together_after": together, "skills": rows}
