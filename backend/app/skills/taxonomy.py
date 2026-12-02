"""The skill list (taxonomy) and the phrase index used for matching."""

import json
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

from .common import is_common_word
from .tokenize import key_of

# Short or common-word skill names. These only count when the text uses the
# same capital letters AND the context says it is a skill (see extract.py).
GATED = {"r", "c", "d", "go", "rust", "dart", "julia", "pig", "hive", "chef", "puppet", "ant",
         "make", "spring", "swift", "flask", "access", "word", "project", "salt", "elm", "crystal"}


@dataclass
class Skill:
    id: str  # e.g. "onet:python", "custom:machine-learning", "esco:<uuid>"
    label: str
    type: str  # tool / concept / soft
    source: str  # onet / custom / esco
    aliases: list[str] = field(default_factory=list)
    hot: bool = False  # O*NET "Hot Technology" flag
    occupations: int = 0  # how many O*NET occupations use it
    category: str = ""
    esco_uri: str = ""
    skills_section_only: bool = False  # single generic words like "Writing"
    display: str = ""  # short name for students, e.g. "SQL" for "Structured query language SQL"

    @property
    def name(self) -> str:
        return self.display or self.label


@dataclass(frozen=True)
class Entry:
    """One phrase that points to a skill."""

    skill_id: str
    phrase: str  # as written in the skill list
    case_sensitive: bool  # text must use the same capital letters ("R", "FAST", "Go")
    gated: bool  # only counts in a skill context (Skills section, or next to other skills)
    skills_section_only: bool
    context_words_ok: bool = False  # "experience with R" also counts as skill context


def entry_rules(phrase: str, key: tuple[str, ...], skill: Skill) -> tuple[bool, bool, bool]:
    """Decide (case_sensitive, gated, context_words_ok) for one phrase."""
    if len(key) != 1:
        return False, False, False
    word = key[0]
    letters = "".join(ch for ch in word if ch.isalpha())
    # Common English words like "World", "Designer" or "Arrow" are risky, unless the
    # skill is well known (O*NET "hot", like Excel or Python) or hand-added by us.
    risky_word = bool(letters) and is_common_word(letters) and not skill.hot and skill.source != "custom"
    language_like = word in GATED or len(letters) == 1  # R, C, Go, Rust ...
    case_sensitive = (
        language_like
        or len(word) <= 2
        or risky_word
        # Acronyms that are also normal words: "FAST", "EPIC", "CASE"
        or (phrase.isupper() and is_common_word(letters, 3.0))
    )
    gated = language_like or risky_word
    return case_sensitive, gated, language_like


class Taxonomy:
    def __init__(self, skills: list[Skill]):
        self.skills = {s.id: s for s in skills}
        self.index: dict[tuple[str, ...], list[Entry]] = {}
        self.max_len = 1
        for s in skills:
            for phrase in [s.label, *s.aliases]:
                key = key_of(phrase)
                if not key:
                    continue
                case_sensitive, gated, context_ok = entry_rules(phrase, key, s)
                entry = Entry(s.id, phrase, case_sensitive, gated, s.skills_section_only, context_ok)
                self._add(self.index.setdefault(key, []), entry)
                self.max_len = max(self.max_len, len(key))

    @staticmethod
    def _add(bucket: list[Entry], entry: Entry) -> None:
        """Keep one entry per skill for a key. A case-insensitive entry covers all
        spellings, so it wins; several case-sensitive spellings ("OOPS", "OOPs") can coexist."""
        same = [e for e in bucket if e.skill_id == entry.skill_id]
        if any(not e.case_sensitive for e in same):
            return
        if not entry.case_sensitive:
            bucket[:] = [e for e in bucket if e.skill_id != entry.skill_id]
            bucket.append(entry)
        elif all(e.phrase != entry.phrase for e in same):
            bucket.append(entry)

    def lookup(self, name: str) -> str | None:
        """Skill id for a label or alias, e.g. "K8s" -> Kubernetes. Exact label wins."""
        entries = self.index.get(key_of(name), [])
        if not entries:
            return None
        for e in entries:
            if self.skills[e.skill_id].label.lower() == name.lower():
                return e.skill_id
        best = max(entries, key=lambda e: (self.skills[e.skill_id].source == "custom", self.skills[e.skill_id].hot,
                                           self.skills[e.skill_id].occupations))
        return best.skill_id

    def __len__(self) -> int:
        return len(self.skills)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {"version": 1, "skills": [asdict(s) for s in self.skills.values()]}
        path.write_text(json.dumps(data, ensure_ascii=False, indent=0))

    @classmethod
    def load(cls, path: Path) -> "Taxonomy":
        data = json.loads(path.read_text())
        return cls([Skill(**s) for s in data["skills"]])


@lru_cache(maxsize=4)
def load_taxonomy(path: str) -> Taxonomy | None:
    p = Path(path)
    return Taxonomy.load(p) if p.exists() else None
