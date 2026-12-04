"""How common a word is in normal English (Zipf scale: 3 = 1 per million words, 6 = very common).

Uses the wordfreq package when it is installed. Small deployments (Vercel) leave it out
to save ~60 MB and use data/taxonomy/word_zipf.json instead: the values for every word
the skill list can ask about, saved when the skill list is built.
"""

import json
from functools import lru_cache
from pathlib import Path

try:
    from wordfreq import zipf_frequency
except ImportError:  # pragma: no cover - only in slim deployments
    zipf_frequency = None

TABLE = Path(__file__).resolve().parents[3] / "data" / "taxonomy" / "word_zipf.json"


@lru_cache(maxsize=1)
def _table() -> dict[str, float]:
    return json.loads(TABLE.read_text()) if TABLE.exists() else {}


@lru_cache(maxsize=100_000)
def zipf(word: str) -> float:
    if zipf_frequency is not None:
        return zipf_frequency(word.lower(), "en")
    return _table().get(word.lower(), 0.0)


def is_common_word(word: str, threshold: float = 3.5) -> bool:
    return zipf(word) >= threshold


def save_table(words, path: Path = TABLE) -> int:
    """Store zipf values for these words (needs wordfreq). Returns how many were saved."""
    table = {w: round(zipf_frequency(w, "en"), 2) for w in sorted({w.lower() for w in words if w})}
    path.write_text(json.dumps({k: v for k, v in table.items() if v > 0}, separators=(",", ":")))
    return len(table)
