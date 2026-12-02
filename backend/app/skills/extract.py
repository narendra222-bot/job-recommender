"""Find skills in resume text using the skill dictionary.

Steps for each line:
1. Tokenize the line the same way skill names were tokenized.
2. Walk left to right and take the LONGEST skill name that matches at each
   position ("Machine Learning" wins over "Machine", "C++" is never "C").
3. Check case for short or common names ("R" yes, "r" no; "FAST" yes, "fast" no).
4. Context check for risky names (R, Go, C, "Designer"...): they only count
   in a Skills section, next to other skills on the same line, or near words
   like "language" or "experience with".
"""

import re
from dataclasses import asdict, dataclass

from .taxonomy import Entry, Taxonomy
from .tokenize import Token, tokenize

CONTEXT_WORDS = re.compile(
    r"\b(languages?|programming|experience (?:with|in)|proficient|proficiency|knowledge of|"
    r"skilled in|familiar with|using|written in|coded in|developed in|worked (?:with|on|in)|"
    r"tools?|technolog(?:y|ies)|frameworks?|libraries|stack)\b",
    re.I,
)

SKIP_SECTIONS = {"header", "contact"}


@dataclass
class Mention:
    skill_id: str
    label: str
    type: str
    matched: str  # text as written in the resume
    section: str
    line: int  # line number inside the resume text
    start: int  # character offsets inside that line
    end: int
    source: str = "dictionary"


def _case_ok(entry: Entry, tokens: list[Token]) -> bool:
    if not entry.case_sensitive:
        return True
    wanted = [t.text for t in tokenize(entry.phrase)]
    return [t.text for t in tokens] == wanted


def _rank(entry: Entry, tax: Taxonomy) -> tuple:
    s = tax.skills[entry.skill_id]
    # Prefer safe entries, then well-known skills.
    return (not entry.gated, s.source == "custom", s.hot, s.occupations)


def extract_from_line(text: str, section: str, line_no: int, tax: Taxonomy) -> list[Mention]:
    tokens = tokenize(text)
    found: list[tuple[int, int, list[Entry]]] = []  # (token start, token end, candidate entries)
    i = 0
    while i < len(tokens):
        for size in range(min(tax.max_len, len(tokens) - i), 0, -1):
            window = tokens[i : i + size]
            entries = tax.index.get(tuple(t.norm for t in window))
            if entries:
                ok = [e for e in entries if _case_ok(e, window)]
                if ok:
                    found.append((i, i + size, ok))
                    i += size
                    break
        else:
            i += 1

    in_skills = section == "skills"
    # Token positions of safe (not gated) matches, used as "list context" for risky ones.
    strong_at = [s for s, _, es in found if any(not e.gated and not e.skills_section_only for e in es)]

    def context_near(start: int, end: int) -> bool:
        # A helper word like "language" must be close (within 4 words), so
        # "Go to market ... programming" does not make "Go" a skill.
        a = tokens[max(0, start - 4)].start
        b = tokens[min(len(tokens) - 1, end + 3)].end
        return bool(CONTEXT_WORDS.search(text[a:b]))

    def in_a_list(start: int, end: int) -> bool:
        # Next to another skill (within 5 words) AND written like a list item:
        # followed by a comma, slash, "and"/"or", a bracket, or the end of the line.
        # So "Python, Go, Java" counts, but "Contribute to our Python code" does not.
        if not any(s != start and abs(s - start) <= 5 for s in strong_at):
            return False
        after = text[tokens[end - 1].end:].lstrip()
        return after == "" or after[0] in ",;/|)]." or after.lower().startswith(("and ", "or ", "& "))

    mentions = []
    for start, end, entries in found:
        usable = []
        for e in entries:
            if e.skills_section_only and not in_skills:
                continue
            if e.gated:
                near = e.context_words_ok and context_near(start, end)
                if not (in_skills or in_a_list(start, end) or near):
                    continue
            usable.append(e)
        if not usable:
            continue
        best = max(usable, key=lambda e: _rank(e, tax))
        skill = tax.skills[best.skill_id]
        a, b = tokens[start].start, tokens[end - 1].end
        mentions.append(Mention(skill.id, skill.label, skill.type, text[a:b], section, line_no, a, b))
    return mentions


def extract_skills(sections: list[tuple[str, list[str]]], tax: Taxonomy) -> list[Mention]:
    """sections: [(section name, [lines])] in resume order."""
    mentions: list[Mention] = []
    line_no = 0
    for name, lines in sections:
        for line in lines:
            if name not in SKIP_SECTIONS:
                mentions += extract_from_line(line, name, line_no, tax)
            line_no += 1
    return mentions


def summarize(mentions: list[Mention]) -> list[dict]:
    """One row per skill: how often it appears, where, and the evidence."""
    rows: dict[str, dict] = {}
    for m in mentions:
        row = rows.setdefault(
            m.skill_id,
            {"skill_id": m.skill_id, "label": m.label, "type": m.type, "count": 0, "sections": [], "evidence": []},
        )
        row["count"] += 1
        if m.section not in row["sections"]:
            row["sections"].append(m.section)
        row["evidence"].append(asdict(m))
    # Skills from the Skills section first, then by count.
    return sorted(rows.values(), key=lambda r: ("skills" not in r["sections"], -r["count"], r["label"].lower()))
