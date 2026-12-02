"""Skill gaps and learning roadmap for a target role family.

1. Demand: for each family, what share of its jobs ask for each skill.
2. Gaps: in-demand skills the resume does not have. Each gap gets a weight:
   demand share x (1 + bonus for basic skills that many other skills build on).
3. Order: prerequisites first (data/taxonomy/prerequisites.yaml), then by weight.
   If a gap needs a skill the student is also missing, that skill is added first.
4. Resources: ONLY from the checked catalogue, and only links that passed the check.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import Job, JobSkill
from ..jobs.families import FAMILY_NAMES
from ..skills.taxonomy import Taxonomy
from .catalogue import Catalogue

# Too broad to be one learning step ("learn Computer Science").
TOO_BROAD = {"Artificial Intelligence", "Computer Science", "Data Science", "Software Testing", "Web Development",
             "Cloud Computing", "DevOps"}


@dataclass
class FamilyDemand:
    jobs: int
    counts: dict[str, int]  # skill_id -> number of jobs asking for it
    labels: dict[str, str]
    types: dict[str, str]

    def share(self, sid: str) -> float:
        return self.counts.get(sid, 0) / self.jobs if self.jobs else 0.0


def load_demand(session: Session, tax: Taxonomy | None = None) -> dict[str, FamilyDemand]:
    totals = dict(session.execute(select(Job.family, func.count()).group_by(Job.family)).all())
    rows = session.execute(
        select(Job.family, JobSkill.skill_id, JobSkill.label, func.count(func.distinct(Job.id)))
        .join(JobSkill, JobSkill.job_id == Job.id)
        .group_by(Job.family, JobSkill.skill_id, JobSkill.label)
    ).all()
    out = {f: FamilyDemand(n, {}, {}, {}) for f, n in totals.items()}
    for fam, sid, label, n in rows:
        d = out[fam]
        d.counts[sid] = d.counts.get(sid, 0) + n
        d.labels[sid] = label
        d.types[sid] = tax.skills[sid].type if tax and sid in tax.skills else "tool"
    return out


class PrereqGraph:
    def __init__(self, before: dict[str, set[str]], problems: list[str]):
        self.before = before  # skill -> skills to learn first
        self.after: dict[str, set[str]] = defaultdict(set)  # skill -> skills that build on it
        for sid, pres in before.items():
            for p in pres:
                self.after[p].add(sid)
        self.problems = problems

    @classmethod
    def load(cls, path: Path, tax: Taxonomy) -> "PrereqGraph":
        data = yaml.safe_load(path.read_text()) if path.exists() else {}
        before: dict[str, set[str]] = defaultdict(set)
        problems = []
        for base, nexts in (data or {}).items():
            b = tax.lookup(str(base))
            if b is None:
                problems.append(f"unknown skill: {base}")
                continue
            for n in nexts or []:
                sid = tax.lookup(str(n))
                if sid is None:
                    problems.append(f"unknown skill: {n}")
                else:
                    before[sid].add(b)
        return cls(dict(before), problems)

    def all_before(self, sid: str) -> set[str]:
        seen, stack = set(), list(self.before.get(sid, ()))
        while stack:
            s = stack.pop()
            if s not in seen:
                seen.add(s)
                stack += list(self.before.get(s, ()))
        return seen

    def all_after(self, sid: str) -> set[str]:
        """Skills that (directly or not) need this one first."""
        seen, stack = set(), list(self.after.get(sid, ()))
        while stack:
            s = stack.pop()
            if s not in seen:
                seen.add(s)
                stack += list(self.after.get(s, ()))
        return seen


@dataclass
class Gap:
    skill_id: str
    label: str
    type: str
    share: float
    weight: float
    added_as_prerequisite_for: list[str] = field(default_factory=list)


class Planner:
    def __init__(self, demand: dict[str, FamilyDemand], graph: PrereqGraph, catalogue: Catalogue, tax: Taxonomy):
        self.demand = demand
        self.graph = graph
        self.catalogue = catalogue
        self.tax = tax

    def known(self, resume: set[str]) -> set[str]:
        """Skills the student has, plus basics implied by them (React -> JavaScript)."""
        out = set(resume)
        for sid in resume:
            out |= self.graph.all_before(sid)
        return out

    def label(self, sid: str) -> str:
        return self.tax.skills[sid].name if sid in self.tax.skills else sid

    def gaps(self, resume: set[str], family: str, top: int = 8, min_share: float = 0.05) -> dict:
        d = self.demand.get(family)
        if d is None or d.jobs == 0:
            return {"family": family, "jobs": 0, "have": [], "gaps": [], "soft_skills": []}
        known = self.known(resume)
        ranked = sorted(d.counts, key=lambda s: -d.counts[s])
        have, soft, missing = [], [], []
        for sid in ranked:
            share = d.share(sid)
            if share < min_share:
                break
            if d.labels[sid] in TOO_BROAD:
                continue
            if sid in known:
                have.append({"skill": d.labels[sid], "share": round(share, 3), "implied": sid not in resume})
            elif d.types[sid] == "soft":
                soft.append({"skill": d.labels[sid], "share": round(share, 3)})
            else:
                missing.append(sid)
        # Bonus for basic skills, counting only the in-demand skills this student
        # is also missing (e.g. Docker gets a bonus when Kubernetes is a gap too).
        missing_set = set(missing)
        gaps = []
        for sid in missing:
            builds = len(self.graph.all_after(sid) & missing_set)
            bonus = 0.5 * min(builds, 4) / 4
            gaps.append(Gap(sid, d.labels[sid], d.types[sid], d.share(sid), d.share(sid) * (1 + bonus)))
        gaps.sort(key=lambda g: -g.weight)
        return {"family": family, "jobs": d.jobs, "have": have, "gaps": gaps[:top], "soft_skills": soft[:5]}

    def learnable(self, family: str, top_n: int = 20) -> list[str]:
        """The family's most asked-for skills that make sense to learn (no soft skills, no broad terms)."""
        d = self.demand.get(family)
        if d is None:
            return []
        ranked = sorted(d.counts, key=lambda s: -d.counts[s])
        return [s for s in ranked if d.types[s] != "soft" and d.labels[s] not in TOO_BROAD][:top_n]

    def readiness(self, resume: set[str], family: str, top_n: int = 20) -> dict:
        """How ready the student is for a role: share-weighted coverage of its top skills (0-100)."""
        d = self.demand.get(family)
        top = self.learnable(family, top_n)
        if not d or not top:
            return {"family": family, "name": FAMILY_NAMES.get(family, family), "score": 0, "jobs": 0,
                    "covered": [], "missing": []}
        known = self.known(resume)
        total = sum(d.share(s) for s in top)
        got = sum(d.share(s) for s in top if s in known)
        return {
            "family": family,
            "name": FAMILY_NAMES.get(family, family),
            "score": round(100 * got / total) if total else 0,
            "jobs": d.jobs,
            "covered": [d.labels[s] for s in top if s in known],
            "missing": [d.labels[s] for s in top if s not in known][:5],
        }

    def readiness_all(self, resume: set[str]) -> list[dict]:
        rows = [self.readiness(resume, f) for f in FAMILY_NAMES if f in self.demand]
        return sorted(rows, key=lambda r: (-r["score"], -r["jobs"]))

    def missing_prerequisites(self, sid: str, known: set[str]) -> set[str]:
        return {p for p in self.graph.all_before(sid) if p not in known and self.label(p) not in TOO_BROAD}

    def order(self, gaps: list[Gap], known: set[str], family: str) -> list[Gap]:
        """Prerequisites first. Missing prerequisites of a gap are added as extra steps."""
        d = self.demand[family]
        by_id = {g.skill_id: g for g in gaps}
        original = set(by_id)
        for g in gaps:
            for pre in self.missing_prerequisites(g.skill_id, known):
                if pre in original:
                    continue
                if pre not in by_id:
                    stype = self.tax.skills[pre].type if pre in self.tax.skills else ""
                    by_id[pre] = Gap(pre, self.label(pre), stype, d.share(pre), 0.0)
                added = by_id[pre]
                added.added_as_prerequisite_for.append(g.label)
                # An added step is as important as the skill that needs it.
                added.weight = max(added.weight, g.weight)

        # Repeatedly take the most important step whose prerequisites are all placed.
        placed: list[Gap] = []
        remaining = dict(by_id)
        while remaining:
            ready = [g for g in remaining.values() if not (self.graph.all_before(g.skill_id) & set(remaining))]
            if not ready:  # a loop in the prerequisite file; just take the best one
                ready = list(remaining.values())
            nxt = max(ready, key=lambda g: (g.weight, g.share, g.label))
            placed.append(nxt)
            del remaining[nxt.skill_id]
        return placed

    def roadmap(self, resume: set[str], family: str, max_steps: int = 8) -> dict:
        result = self.gaps(resume, family, top=20)
        if not result["gaps"]:
            return {**result, "gaps": [], "steps": []}
        known = self.known(resume)
        # Take the most important gaps, counting the extra prerequisite steps each
        # one brings, so the roadmap never has more than max_steps steps.
        selected, chosen = [], set()
        for g in result["gaps"]:
            new = ({g.skill_id} | self.missing_prerequisites(g.skill_id, known)) - chosen
            if len(chosen) + len(new) <= max_steps:
                selected.append(g)
                chosen |= new
        ordered = self.order(selected, known, family)
        family_name = FAMILY_NAMES.get(family, family)
        steps = []
        for i, g in enumerate(ordered, 1):
            unlocks = [x.label for x in ordered[i:] if g.skill_id in self.graph.all_before(x.skill_id)]
            parts = []
            if g.share >= 0.01:
                parts.append(f"Asked in {g.share:.0%} of {family_name} jobs in our data.")
            if g.added_as_prerequisite_for:
                parts.append(f"Basic skill needed before {', '.join(dict.fromkeys(g.added_as_prerequisite_for))}.")
            elif unlocks:
                parts.append(f"Learn it before {', '.join(unlocks[:3])}.")
            why = " ".join(parts)
            res = self.catalogue.for_skill(g.skill_id)
            steps.append({
                "step": i,
                "skill": g.label,
                "skill_id": g.skill_id,
                "share": round(g.share, 3),
                "why": why,
                "resource": ({"title": res[0].title, "provider": res[0].provider, "type": res[0].type,
                              "url": res[0].url} if res else None),
                "resource_note": None if res else "No checked resource for this skill yet.",
            })
        return {
            "family": family,
            "family_name": family_name,
            "jobs": result["jobs"],
            "have": result["have"],
            "gaps": [{"skill": g.label, "share": round(g.share, 3), "weight": round(g.weight, 3)}
                     for g in result["gaps"][:max_steps]],
            "soft_skills": result["soft_skills"],
            "steps": steps,
        }
