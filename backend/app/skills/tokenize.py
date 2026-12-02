"""One tokenizer for both skill names and resume text.

Using the same tokenizer on both sides is what makes matching reliable:
"C++", "C#", ".NET", "Node.js", "scikit-learn" stay one token, and
"CI/CD" becomes ["CI", "/", "CD"] in both the skill list and the resume,
so "Python/SQL" in a resume still splits into Python and SQL.
"""

import re
from dataclasses import dataclass

TOKEN = re.compile(r"\.?[A-Za-z0-9](?:[A-Za-z0-9+#.\-']*[A-Za-z0-9+#])?|/|&")

# Emails and links are removed before matching, so "github.com/ravi"
# does not count as the skill GitHub.
_URL_OR_EMAIL = re.compile(r"\S+@\S+|(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|in|io|org|dev|me|net)/\S*", re.I)


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int

    @property
    def norm(self) -> str:
        return self.text.lower()


def tokenize(text: str) -> list[Token]:
    cleaned = _URL_OR_EMAIL.sub(lambda m: " " * len(m.group(0)), text)
    return [Token(m.group(0), m.start(), m.end()) for m in TOKEN.finditer(cleaned)]


def key_of(phrase: str) -> tuple[str, ...]:
    """Lowercase token tuple used as a dictionary key."""
    return tuple(t.norm for t in tokenize(phrase))
