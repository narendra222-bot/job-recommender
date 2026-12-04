"""Which skills are asked for more (or less) over time.

Only about half of our job posts have a date, and most dated posts are
from mid-2026, so month-by-month numbers would be noise. Instead the dated
posts are split, in date order, into a few periods with the same number of
posts, and skill shares are compared between them. Each period reports its
post count so the reader can judge how solid a change is.
"""

from collections import Counter, defaultdict

from sqlalchemy import select

from ..db import Job, JobSkill

MIN_PER_PERIOD = 60


def skill_trends(db, label, kind, family: str | None = None, periods: int = 3, top: int = 25) -> dict:
    stmt = select(Job.id, Job.posted_at).where(Job.posted_at.is_not(None))
    if family:
        stmt = stmt.where(Job.family == family)
    dated = sorted(db.execute(stmt).all(), key=lambda r: (r.posted_at, r.id))
    while periods > 1 and len(dated) < periods * MIN_PER_PERIOD:
        periods -= 1
    if periods < 2:
        return {"family": family, "dated_jobs": len(dated), "periods": [], "skills": [],
                "note": "Not enough dated job posts to show a trend here."}

    skills_of: dict[int, set[str]] = defaultdict(set)
    ids = [r.id for r in dated]
    for chunk in range(0, len(ids), 900):
        part = ids[chunk:chunk + 900]
        for job_id, sid in db.execute(select(JobSkill.job_id, JobSkill.skill_id).where(JobSkill.job_id.in_(part))):
            skills_of[job_id].add(sid)

    size = len(dated) / periods
    buckets = [dated[round(i * size):round((i + 1) * size)] for i in range(periods)]
    counts = [Counter(s for r in b for s in skills_of[r.id]) for b in buckets]
    overall = Counter()
    for c in counts:
        overall.update(c)
    keep = [s for s, _ in overall.most_common(top * 2) if kind(s) != "soft"][:top]

    def period_label(b) -> str:
        first, last = f"{b[0].posted_at:%b %Y}", f"{b[-1].posted_at:%b %Y}"
        return first if first == last else f"{first} – {last}"

    out_periods = [{"label": period_label(b), "from": b[0].posted_at.isoformat(), "to": b[-1].posted_at.isoformat(),
                    "jobs": len(b)} for b in buckets]
    rows = []
    for s in keep:
        shares = [round(c[s] / len(b), 3) for c, b in zip(counts, buckets)]
        rows.append({"skill": label(s), "skill_id": s, "type": kind(s), "shares": shares,
                     "change": round(shares[-1] - shares[0], 3)})
    rows.sort(key=lambda r: -r["change"])
    return {"family": family, "dated_jobs": len(dated), "periods": out_periods, "skills": rows, "note": None}
