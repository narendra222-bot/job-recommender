"""How common a word is in normal English (Zipf scale: 3 = 1 per million words, 6 = very common)."""

from functools import lru_cache

from wordfreq import zipf_frequency


@lru_cache(maxsize=100_000)
def zipf(word: str) -> float:
    return zipf_frequency(word.lower(), "en")


def is_common_word(word: str, threshold: float = 3.5) -> bool:
    return zipf(word) >= threshold
