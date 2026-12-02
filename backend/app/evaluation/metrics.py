"""Ranking and labelling metrics used in the paper.

Grades are 0-3 (0 unrelated, 1 nearby field, 2 possible match, 3 strong match).
A job is "relevant" when its grade is 2 or more. Jobs nobody graded count as 0.
"""

import math
import random
from collections import Counter

RELEVANT = 2


def precision_at(ranked: list[int], grades: dict[int, int], k: int) -> float:
    return sum(1 for j in ranked[:k] if grades.get(j, 0) >= RELEVANT) / k


def recall_at(ranked: list[int], grades: dict[int, int], k: int) -> float | None:
    total = sum(1 for g in grades.values() if g >= RELEVANT)
    if total == 0:
        return None  # undefined when nothing is relevant; skipped in averages
    return sum(1 for j in ranked[:k] if grades.get(j, 0) >= RELEVANT) / total


def mrr(ranked: list[int], grades: dict[int, int]) -> float:
    for i, j in enumerate(ranked, 1):
        if grades.get(j, 0) >= RELEVANT:
            return 1 / i
    return 0.0


def dcg(gains: list[int]) -> float:
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains))


def ndcg_at(ranked: list[int], grades: dict[int, int], k: int) -> float | None:
    ideal = dcg(sorted(grades.values(), reverse=True)[:k])
    if ideal == 0:
        return None
    return dcg([grades.get(j, 0) for j in ranked[:k]]) / ideal


def top1_hit(ranked: list[int], grades: dict[int, int]) -> bool:
    return bool(ranked) and grades.get(ranked[0], 0) >= RELEVANT


def mean(values: list[float | None]) -> float | None:
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


def paired_bootstrap(a: list[float], b: list[float], n: int = 10_000, seed: int = 0) -> dict:
    """Mean of (b - a) over profiles, a 95% interval, and a two-sided p-value."""
    diffs = [y - x for x, y in zip(a, b)]
    if not diffs:
        return {"delta": None, "ci": [None, None], "p": None}
    rng = random.Random(seed)
    m = len(diffs)
    means = sorted(sum(diffs[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    delta = sum(diffs) / m
    lo, hi = means[int(0.025 * n)], means[int(0.975 * n) - 1]
    # Share of resamples on the other side of zero, doubled.
    below = sum(1 for x in means if x <= 0) / n
    above = sum(1 for x in means if x >= 0) / n
    p = min(1.0, 2 * min(below, above))
    return {"delta": delta, "ci": [lo, hi], "p": p}


def mcnemar_exact(a_hits: list[bool], b_hits: list[bool]) -> dict:
    """Exact McNemar test on top-1 hits: b fixes vs b breaks compared to a."""
    fixes = sum(1 for x, y in zip(a_hits, b_hits) if not x and y)
    breaks = sum(1 for x, y in zip(a_hits, b_hits) if x and not y)
    n = fixes + breaks
    if n == 0:
        return {"fixes": 0, "breaks": 0, "p": 1.0}
    k = min(fixes, breaks)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    return {"fixes": fixes, "breaks": breaks, "p": p}


def cohen_kappa(a: list, b: list) -> float | None:
    """Agreement between two raters on the same items, corrected for chance."""
    if not a or len(a) != len(b):
        return None
    n = len(a)
    observed = sum(1 for x, y in zip(a, b) if x == y) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / (n * n)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def combine_grades(values: list[int]) -> int:
    """Final grade when several graders graded the same pair: the median
    (for two graders, the lower of the two, so we never overstate relevance)."""
    s = sorted(values)
    return s[(len(s) - 1) // 2]


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r, "f1": f}


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    """95% Wilson interval for a proportion k/n."""
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]
