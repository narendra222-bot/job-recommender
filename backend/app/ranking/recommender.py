"""Job ranking (paper equations 1 and 2).

    score = 0.45 * meaning similarity      (cosine of sentence embeddings)
          + 0.35 * skill overlap           (IDF-weighted, rare skills count more)
          + 0.15 * seniority match         (entry / mid / senior)
          + 0.05 * recency                 (posted in the last 7 days)

Candidates come from two searches joined together: BM25 top 60 + meaning top 60.
BM25 is only used to find candidates; it is not part of the score.
"""

import math
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from ..jobs.clean import looks_non_english
from ..jobs.families import LEVELS
from ..search.bm25 import BM25Index
from ..search.dense import DenseIndex, Encoder
from .profile import Profile, first_words
from .rerank import Reranker, sigmoid

DEFAULT_WEIGHTS = {"semantic": 0.45, "skills": 0.35, "seniority": 0.15, "recency": 0.05}


@dataclass
class JobMeta:
    id: int
    title: str
    company: str
    location: str
    country: str
    remote: bool | None
    family: str
    seniority: str
    min_years: int | None
    posted_at: date | None
    url: str
    skills: dict[str, str] = field(default_factory=dict)  # skill_id -> label
    salary: str = ""


def compute_idf(jobs: list[JobMeta]) -> dict[str, float]:
    n = len(jobs)
    df: dict[str, int] = {}
    for j in jobs:
        for sid in j.skills:
            df[sid] = df.get(sid, 0) + 1
    return {sid: math.log((n + 1) / (c + 1)) + 1.0 for sid, c in df.items()}


def skill_overlap(resume: set[str], job: set[str], idf: dict[str, float]) -> float:
    """Equation 2: sum of idf over shared skills / sum of idf over all skills of both."""
    union = resume | job
    if not union:
        return 0.0
    w = lambda s: idf.get(s, 1.0)  # noqa: E731
    return sum(w(s) for s in resume & job) / sum(w(s) for s in union)


def seniority_match(candidate: str, job: str) -> float:
    gap = abs(LEVELS.index(candidate) - LEVELS.index(job))
    return {0: 1.0, 1: 0.5}.get(gap, 0.0)


_WORDS = re.compile(r"[a-z0-9+#.]+")


def _same_job_key(job: JobMeta) -> tuple[str, str]:
    """Same title words (any order, ignoring punctuation and case) at the same company."""
    return (" ".join(sorted(_WORDS.findall(job.title.lower()))), job.company.strip().lower())


def diversify(results: list, k: int, per_company: int = 2) -> list:
    """Keep the order, but skip repeats of the same job and push a company's third and
    later jobs below the first k results, so one employer cannot fill the list."""
    seen, count, top, later = set(), {}, [], []
    for r in results:
        key = _same_job_key(r[1])
        if key in seen:
            continue
        seen.add(key)
        company = key[1]
        if company and count.get(company, 0) >= per_company and len(top) < k:
            later.append(r)
            continue
        count[company] = count.get(company, 0) + 1
        (top if len(top) < k else later).append(r)
    return top + later


class Recommender:
    def __init__(self, jobs: list[JobMeta], bm25: BM25Index, dense: DenseIndex, encoder: Encoder,
                 weights: dict[str, float] | None = None, texts: dict[int, str] | None = None,
                 reranker: Reranker | None = None):
        self.jobs = {j.id: j for j in jobs}
        self.bm25 = bm25
        self.dense = dense
        self.encoder = encoder
        self.weights = dict(weights or DEFAULT_WEIGHTS)
        # Short job texts for the cross-encoder (title + first words).
        self.texts = {jid: f"{self.jobs[jid].title}. " + first_words(t, 200)
                      for jid, t in (texts or {}).items() if jid in self.jobs}
        self.reranker = reranker
        # Posts written in another language (a few French, German, Portuguese ones) are not
        # useful to our students, so they are left out of recommendations.
        self.non_english = {jid for jid, t in (texts or {}).items()
                            if jid in self.jobs and looks_non_english(self.jobs[jid].title + "\n" + t)}
        self.idf = compute_idf(jobs)
        dates = [j.posted_at for j in jobs if j.posted_at]
        # The data is a snapshot, so "recent" means close to the newest posting.
        self.ref_date = max(dates) if dates else None

    def freshness(self, job: JobMeta) -> float:
        """Score multiplier for old posts: they may be closed, so they move down a little
        (not removed). 1.0 up to a year old or with no date, 0.92 at 1-2 years, 0.85 older."""
        if not (self.ref_date and job.posted_at):
            return 1.0
        age = (self.ref_date - job.posted_at).days
        return 1.0 if age <= 365 else 0.92 if age <= 730 else 0.85

    def is_old(self, job: JobMeta) -> bool:
        """Posted more than a year before the newest post in the data (unknown dates are not old)."""
        return bool(self.ref_date and job.posted_at and self.ref_date - job.posted_at > timedelta(days=365))

    def is_recent(self, job: JobMeta) -> bool:
        return bool(self.ref_date and job.posted_at and self.ref_date - job.posted_at <= timedelta(days=7))

    def candidates(self, profile: Profile, query_vec, pool: int) -> dict[int, set[str]]:
        found: dict[int, set[str]] = {}
        for jid, _ in self.bm25.search(profile.search_text, pool):
            found.setdefault(jid, set()).add("bm25")
        for jid, _ in self.dense.search(query_vec, pool):
            found.setdefault(jid, set()).add("meaning")
        return found

    def recommend(self, profile: Profile, k: int = 10, family: str | None = None, remote_only: bool = False,
                  country: str | None = None, pool: int = 60, weights: dict[str, float] | None = None,
                  rerank: bool = True, rerank_top: int = 50, ce_weight: float = 0.5,
                  hide_old: bool = False, age_decay: bool = True, diverse: bool = True,
                  english_only: bool = True) -> list[dict]:
        """hide_old: leave out posts more than a year older than the newest post.
        age_decay: move old posts down a little (see freshness).
        diverse: drop repeats of the same job and keep at most 2 jobs per company near the top.
        rerank: rescore the top `rerank_top` jobs with the cross-encoder (if one is loaded).
        Final score = (1 - ce_weight) * first-stage score + ce_weight * cross-encoder score."""
        w = dict(weights or self.weights)
        query_vec = self.encoder.encode([profile.embed_text])[0]
        filtered = bool(family or remote_only or country or hide_old)
        # With filters, look deeper so enough jobs survive the filter.
        cands = self.candidates(profile, query_vec, pool * 6 if filtered else pool)

        resume_skills = set(profile.skills)
        results = []
        for jid, found_by in cands.items():
            job = self.jobs.get(jid)
            if job is None:
                continue
            if family and job.family != family:
                continue
            if remote_only and job.remote is not True:
                continue
            if country and job.country.upper() != country.upper() and job.remote is not True:
                continue
            if hide_old and self.is_old(job):
                continue
            if english_only and jid in self.non_english:
                continue
            parts = {
                "semantic": max(0.0, self.dense.cosine(query_vec, jid)),
                "skills": skill_overlap(resume_skills, set(job.skills), self.idf),
                "seniority": seniority_match(profile.level, job.seniority),
                "recency": 1.0 if self.is_recent(job) else 0.0,
            }
            total = sum(w[name] * value for name, value in parts.items())
            results.append((total, job, parts, sorted(found_by)))

        results.sort(key=lambda r: (-r[0], r[1].id))

        if rerank and self.reranker is not None and results:
            head, tail = results[:rerank_top], results[rerank_top:]
            docs = [self.texts.get(job.id, job.title) for _, job, _, _ in head]
            ce = [sigmoid(s) for s in self.reranker.score(profile.embed_text, docs)]
            head = [((1 - ce_weight) * total + ce_weight * c, job, {**parts, "cross_encoder": c}, found_by)
                    for (total, job, parts, found_by), c in zip(head, ce)]
            head.sort(key=lambda r: (-r[0], r[1].id))
            results = head + tail

        if age_decay:
            results = [(total * self.freshness(job), job, parts, found_by) for total, job, parts, found_by in results]
            results.sort(key=lambda r: (-r[0], r[1].id))
        if diverse:
            results = diversify(results, k)
        return [self.explain(rank + 1, total, job, parts, found_by, profile)
                for rank, (total, job, parts, found_by) in enumerate(results[:k])]

    def explain(self, rank: int, total: float, job: JobMeta, parts: dict, found_by: list[str],
                profile: Profile) -> dict:
        resume = set(profile.skills)
        by_idf = lambda ids: sorted(ids, key=lambda s: (-self.idf.get(s, 1.0), job.skills.get(s, "")))  # noqa: E731
        matched = by_idf(resume & set(job.skills))
        missing = by_idf(set(job.skills) - resume)
        years = f" (asks for {job.min_years}+ years)" if job.min_years else ""
        level_note = (f"Job level is {job.seniority}{years}; your level looks {profile.level}."
                      + (" Good fit." if job.seniority == profile.level else ""))
        return {
            "rank": rank,
            "job_id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "remote": job.remote,
            "family": job.family,
            "seniority": job.seniority,
            "posted_at": job.posted_at.isoformat() if job.posted_at else None,
            "url": job.url,
            "salary": job.salary,
            "old": self.is_old(job),
            "score": round(total, 4),
            "parts": {name: round(v, 4) for name, v in parts.items()},
            "found_by": found_by,
            "matched_skills": [job.skills[s] for s in matched[:10]],
            "missing_skills": [job.skills[s] for s in missing[:15]],
            "seniority_note": level_note,
        }
