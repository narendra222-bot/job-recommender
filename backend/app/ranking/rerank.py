"""Cross-encoder reranking of the top jobs.

A cross-encoder reads the resume text and one job text TOGETHER and gives a
relevance score. It is slower than the first-stage scores, so it only rescores
the top 50. Model: ms-marco-MiniLM-L-6-v2 (ONNX via fastembed, CPU friendly).
"""

import math
from functools import lru_cache
from pathlib import Path
from typing import Protocol

MODEL_NAME = "Xenova/ms-marco-MiniLM-L-6-v2"


class Reranker(Protocol):
    def score(self, query: str, docs: list[str]) -> list[float]: ...


class MiniLMCrossEncoder:
    def __init__(self, cache_dir: Path | None = None):
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self.model = TextCrossEncoder(MODEL_NAME, cache_dir=str(cache_dir) if cache_dir else None)

    def score(self, query: str, docs: list[str]) -> list[float]:
        return [float(s) for s in self.model.rerank(query, docs, batch_size=16)]


@lru_cache(maxsize=1)
def default_reranker(cache_dir: str | None = None) -> MiniLMCrossEncoder:
    return MiniLMCrossEncoder(Path(cache_dir) if cache_dir else None)


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))
