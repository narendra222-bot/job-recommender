"""The ranking setups we compare in the evaluation (paper Table "Ranking").

keywords      count of shared skills (no weights)
bm25          BM25 keyword search only
minilm        meaning search only (MiniLM embeddings)
hybrid        joined candidate list, score without the skill-overlap term
hybrid_skills full first-stage score (meaning + skill overlap + level + recency)
rerank        hybrid_skills + cross-encoder on the top 50
final         what the app shows: rerank + old posts moved down + no repeated jobs / max 2 per company
              + English posts only

hybrid, hybrid_skills and rerank switch the last two steps off, so each row adds one idea.
"""

import random

from ..ranking.profile import Profile
from ..ranking.recommender import Recommender

CONFIGS = ["keywords", "bm25", "minilm", "hybrid", "hybrid_skills", "rerank", "final"]
LABELS = {
    "keywords": "Keyword overlap", "bm25": "BM25", "minilm": "MiniLM (dense)", "hybrid": "Hybrid",
    "hybrid_skills": "Hybrid + skills", "rerank": "Hybrid + skills + rerank",
    "final": "Final (+ freshness, variety)",
}


PLAIN = {"age_decay": False, "diverse": False, "english_only": False}


def rank(rec: Recommender, profile: Profile, config: str, k: int = 10) -> list[int]:
    if config == "keywords":
        have = set(profile.skills)
        scored = [(len(have & set(j.skills)), j.id) for j in rec.jobs.values()]
        scored = [s for s in scored if s[0] > 0]
        scored.sort(key=lambda s: (-s[0], s[1]))
        return [jid for _, jid in scored[:k]]
    if config == "bm25":
        return [jid for jid, _ in rec.bm25.search(profile.search_text, k)]
    if config == "minilm":
        vec = rec.encoder.encode([profile.embed_text])[0]
        return [jid for jid, _ in rec.dense.search(vec, k)]
    if config == "hybrid":
        weights = {**rec.weights, "skills": 0.0}
        return [r["job_id"] for r in rec.recommend(profile, k=k, weights=weights, rerank=False, **PLAIN)]
    if config == "hybrid_skills":
        return [r["job_id"] for r in rec.recommend(profile, k=k, rerank=False, **PLAIN)]
    if config == "rerank":
        return [r["job_id"] for r in rec.recommend(profile, k=k, rerank=True, **PLAIN)]
    if config == "final":
        return [r["job_id"] for r in rec.recommend(profile, k=k, rerank=True)]
    raise ValueError(f"unknown config: {config}")


def build_pool(rec: Recommender, profile: Profile, family: str, seed: int, per_source: int = 20) -> list[tuple[int, str]]:
    """Jobs to grade: BM25 top 20 + meaning-search top 20 + 20 random jobs of the
    profile's role family. Shuffled, so graders cannot guess the system's order."""
    pool: dict[int, str] = {}
    for jid in rank(rec, profile, "bm25", per_source):
        pool.setdefault(jid, "bm25")
    for jid in rank(rec, profile, "minilm", per_source):
        pool.setdefault(jid, "dense")
    rng = random.Random(seed)
    same_family = sorted(j.id for j in rec.jobs.values() if j.family == family and j.id not in pool)
    for jid in rng.sample(same_family, min(per_source, len(same_family))):
        pool[jid] = "random"
    items = list(pool.items())
    rng.shuffle(items)
    return items
