"""Keyword search with BM25.

We use our own skill tokenizer (so "C++" and "Node.js" stay whole) and drop
common English words before indexing.
"""

from pathlib import Path

import bm25s
import numpy as np

from ..skills.tokenize import tokenize

STOPWORDS = set(
    """a about above after again all also am an and any are as at be because been before being below between
    both but by can could did do does doing down during each etc few for from further had has have having he her
    here hers how i if in into is it its itself just me more most my no nor not now of off on once only or other
    our ours out over own per same she should so some such than that the their theirs them then there these they
    this those through to too under until up us very was we were what when where which while who whom why will
    with within without would you your yours able across along among around based ensure including like make new
    must one strong team teams use using work working well will""".split()
)


def to_terms(text: str) -> list[str]:
    return [t.norm for t in tokenize(text) if t.norm not in STOPWORDS and t.norm not in {"/", "&"}]


class BM25Index:
    def __init__(self, retriever: bm25s.BM25, job_ids: np.ndarray):
        self.retriever = retriever
        self.job_ids = job_ids

    @classmethod
    def build(cls, job_ids: list[int], texts: list[str]) -> "BM25Index":
        retriever = bm25s.BM25()
        retriever.index([to_terms(t) for t in texts], show_progress=False)
        return cls(retriever, np.array(job_ids))

    def search(self, query: str, k: int = 60) -> list[tuple[int, float]]:
        terms = list(dict.fromkeys(to_terms(query)))  # each word once, so long resumes stay fair
        if not terms:
            return []
        k = min(k, len(self.job_ids))
        docs, scores = self.retriever.retrieve([terms], k=k, show_progress=False)
        return [(int(self.job_ids[d]), float(s)) for d, s in zip(docs[0], scores[0]) if s > 0]

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self.retriever.save(str(folder))
        np.save(folder / "job_ids.npy", self.job_ids)

    @classmethod
    def load(cls, folder: Path) -> "BM25Index":
        return cls(bm25s.BM25.load(str(folder)), np.load(folder / "job_ids.npy"))
