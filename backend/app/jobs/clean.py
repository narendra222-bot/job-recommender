"""Remove boilerplate from job text (equal-opportunity and legal paragraphs).

These paragraphs are almost the same in every posting, so they add noise to
search and give TF-IDF/BM25 weight to words that say nothing about the job.
"""

import re

BOILERPLATE = re.compile(
    r"equal (employment )?opportunity|regardless of (race|age|sex|gender)|sexual orientation|gender identity|"
    r"protected veteran|reasonable accommodation|e-verify|pay transparency|affirmative action|"
    r"national origin|genetic information|disability status|applicants with arrest|fair chance|"
    r"privacy (notice|policy)|by applying|recruitment fraud|scam|do not accept unsolicited",
    re.I,
)


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\r", "\n").replace(" ", " ")
    kept = []
    for line in text.split("\n"):
        line = " ".join(line.split())
        if not line or line.lower() in ("nan", "none"):
            continue
        # Drop whole sentences that are boilerplate, keep the rest of the line.
        sentences = re.split(r"(?<=[.!?])\s+", line)
        good = [s for s in sentences if not BOILERPLATE.search(s)]
        if good:
            kept.append(" ".join(good))
    return "\n".join(kept)


# Common short words per language, for a quick "is this post in English?" check.
_STOP = {
    "en": set("the and to of in for with you we our is are be on as your will this that".split()),
    "fr": set("le la les des et pour une est vous nous dans sur avec du au".split()),
    "de": set("und der die das mit für wir sie ist ein eine auf im zu den von".split()),
    "es": set("el los las y para con una es del que por se su al".split()),
    "pt": set("o os as e para com uma é em do da que por seu na no".split()),
    "nl": set("het een en van voor met wij je op te dat".split()),
}
_WORD = re.compile(r"[a-zàâçéèêëîïôûùüÿñæœäöüß]+")


def looks_non_english(text: str) -> bool:
    """True only when another language clearly dominates (short or mixed texts count as English)."""
    words = _WORD.findall(text.lower())[:400]
    score = {k: sum(1 for w in words if w in v) for k, v in _STOP.items()}
    other = max((k for k in score if k != "en"), key=score.get)
    return score[other] >= 8 and score[other] > score["en"] * 1.2
