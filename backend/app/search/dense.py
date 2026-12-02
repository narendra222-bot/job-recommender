"""Meaning search: sentence embeddings + FAISS.

Resumes and jobs are embedded with the SAME model (all-MiniLM-L6-v2, 384 numbers
per text) so they can be compared. We run it with fastembed (ONNX), which is
fast on a normal CPU and does not need a GPU or PyTorch.
"""

from functools import lru_cache
from pathlib import Path
from typing import Protocol

import faiss
import numpy as np

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class Encoder(Protocol):
    dim: int

    def encode(self, texts: list[str]) -> np.ndarray: ...


class MiniLMEncoder:
    dim = 384

    def __init__(self, cache_dir: Path | None = None):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(MODEL_NAME, cache_dir=str(cache_dir) if cache_dir else None)

    def encode(self, texts: list[str]) -> np.ndarray:
        vecs = np.array(list(self.model.embed(texts, batch_size=64)), dtype="float32")
        return normalize(vecs)


@lru_cache(maxsize=1)
def default_encoder(cache_dir: str | None = None) -> MiniLMEncoder:
    return MiniLMEncoder(Path(cache_dir) if cache_dir else None)


def normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    return vecs / np.maximum(norms, 1e-12)


class DenseIndex:
    def __init__(self, index: faiss.Index, job_ids: np.ndarray, vectors: np.ndarray):
        self.index = index
        self.job_ids = job_ids
        self.vectors = vectors  # kept so any job can be scored, not only the top hits
        self.row_of = {int(j): i for i, j in enumerate(job_ids)}

    @classmethod
    def build(cls, job_ids: list[int], texts: list[str], encoder: Encoder) -> "DenseIndex":
        vecs = encoder.encode(texts).astype("float32")
        index = faiss.IndexFlatIP(vecs.shape[1])  # inner product = cosine for normalized vectors
        index.add(vecs)
        return cls(index, np.array(job_ids), vecs)

    def search(self, query_vec: np.ndarray, k: int = 60) -> list[tuple[int, float]]:
        k = min(k, len(self.job_ids))
        scores, rows = self.index.search(query_vec.reshape(1, -1).astype("float32"), k)
        return [(int(self.job_ids[r]), float(s)) for r, s in zip(rows[0], scores[0]) if r >= 0]

    def cosine(self, query_vec: np.ndarray, job_id: int) -> float:
        return float(self.vectors[self.row_of[job_id]] @ query_vec)

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(folder / "jobs.faiss"))
        np.save(folder / "job_ids.npy", self.job_ids)
        np.save(folder / "vectors.npy", self.vectors)

    @classmethod
    def load(cls, folder: Path) -> "DenseIndex":
        return cls(faiss.read_index(str(folder / "jobs.faiss")), np.load(folder / "job_ids.npy"),
                   np.load(folder / "vectors.npy"))
