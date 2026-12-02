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
