"""Build the skill taxonomy from O*NET (+ optional ESCO) and our hand-written list.

Sources:
- O*NET "Software Skills.txt": tool names like "Microsoft Excel", "Python".
- O*NET "Essential Skills.txt" / "Transferable Skills.txt": general skills like
  "Critical Thinking".
- ESCO skills CSV (optional, if downloaded): extra names, linked to the same
  skill when a name already exists (a simple crosswalk).
- data/taxonomy/aliases.yaml: our own skills, short forms and blocked names.
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

import yaml

from .common import is_common_word
from .taxonomy import Skill, Taxonomy
from .tokenize import key_of

VENDORS = sorted(
    [
        "Microsoft", "Oracle", "Amazon", "Amazon Web Services AWS", "Google", "Adobe", "IBM", "Apple",
        "Autodesk", "The MathWorks", "Intuit", "ESRI", "SAP", "Atlassian", "Apache", "Corel",
        "National Instruments", "Cisco", "VMware", "Red Hat", "Meta", "Salesforce", "JetBrains",
        "Microsoft Azure", "Google Cloud", "Bentley", "Dassault Systemes", "Siemens", "Unity Technologies",
    ],
    key=len,
    reverse=True,
)

# Words that are too common to be used as a skill name on their own after
# removing the vendor (e.g. "Microsoft Project" -> "Project" is not allowed).
COMMON_WORDS = {
    "access", "word", "project", "teams", "outlook", "notes", "publisher", "dynamics", "edge", "forms",
    "docs", "drive", "keep", "meet", "sites", "office", "analytics", "ads", "maps", "sheets", "slides",
    "calendar", "mail", "photos", "chat", "search", "translate", "groups", "classroom", "stream",
    "planner", "lists", "bookings", "store", "cloud", "data", "studio", "visual", "express", "basic",
    "center", "server", "network", "security", "works", "page", "pages", "numbers", "keynote",
    "preview", "messages", "contacts", "reminders", "health", "home", "connect", "link", "one",
    "software", "suite", "online", "mobile", "desktop", "enterprise", "professional", "pro", "plus",
    "manager", "management", "system", "systems", "tools", "tool", "app", "apps", "platform",
    "services", "service", "database", "web", "media", "design", "photo", "video", "sound", "music",
    "books", "news", "play", "pay", "wallet", "fit", "earth", "sketch", "paint", "draw", "write",
    "money", "time", "travel", "shopping", "assistant", "voice", "directory", "exchange", "lens",
    "bridge", "fusion", "inventor", "revit", "alias", "maya", "vault", "dreamweaver", "animate",
}

_ACRONYM = re.compile(r"^[A-Z][A-Z0-9]{1,6}$")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9+#]+", "-", text.lower()).strip("-")


GENERIC_FIRST_WORDS = COMMON_WORDS | {
    "email", "scheduling", "accounting", "spreadsheet", "presentation", "inventory", "billing",
    "payroll", "medical", "graphics", "imaging", "mapping", "simulation", "statistical", "analysis",
    "messaging", "communication", "collaboration", "compliance", "configuration", "backup",
    "antivirus", "encryption", "firewall", "ticketing", "survey", "translation", "transcription",
    "navigation", "dictation", "diagramming", "presentation", "procurement", "point", "word",
}


def is_generic(label: str) -> bool:
    """Category names like "Database software" or "Web browser software" are not skills.

    Real products that end in "software" are kept: "SAP software",
    "Salesforce software", "Geographic information system GIS software".
    """
    words = label.split()
    if len(words) < 2 or words[-1] != "software":
        return False
    middle = words[1:-1]
    if any(not w.islower() for w in middle):
        return False  # has a name or acronym inside, e.g. "... GIS software"
    if middle:
        return True  # "Web browser software", "Document management software"
    first = words[0]
    if first.isupper():
        return False  # "SAP software"
    # "Database software", "Budgeting software", "Debugging software"
    # vs "Jupyter software", "Ansible software"
    return first.lower() in GENERIC_FIRST_WORDS or is_common_word(first, 3.0) or first.lower().endswith("ing")


def _ok_alias(alias: str, label: str) -> bool:
    alias = alias.strip()
    if not alias or alias.lower() == label.lower():
        return False
    k = key_of(alias)
    if not k or (len(k) == 1 and (k[0] in COMMON_WORDS or len(k[0]) < 2)):
        return False
    return True


def auto_aliases(label: str) -> list[str]:
    out: list[str] = []
    base = label
    if base.endswith(" software") and len(base.split()) > 1:
        base = base[: -len(" software")]
        out.append(base)
    for v in VENDORS:
        if base.startswith(v + " "):
            rest = base[len(v) + 1 :]
            # "Microsoft Excel" -> "Excel". Common-word results like "Oracle Designer"
            # -> "Designer" are kept, but only match in a skill context (see taxonomy.py).
            if not rest.islower():
                out.append(rest)
            break
    words = base.split()
    for i, w in enumerate(words):
        if not _ACRONYM.match(w) or i == 0:
            continue
        letters = "".join(ch for ch in w if ch.isalpha()).lower()
        long_form = _long_form(words[:i], letters)
        rest = words[i + 1 :]
        # O*NET writes "<long name> <ACRONYM>", e.g. "Hypertext markup language HTML".
        # An acronym at the end after a lowercase description is a safe short name,
        # but not after a company name ("Extensity MPC" -> not "MPC").
        described = i >= 2 and all(x.islower() for x in words[1:i])
        if (not rest and described) or long_form:
            out.append(w)
        if long_form:
            out.append(long_form)
            # "AWS SageMaker" -> "SageMaker", but not "CNC machine" -> "machine"
            # or "DOM Scripting" -> "Scripting" (normal words).
            if rest and all(not x.islower() and not is_common_word(x, 2.5) for x in rest):
                out += [" ".join(rest), f"{w} {' '.join(rest)}"]
    return [a for a in dict.fromkeys(out) if _ok_alias(a, label)]


# Vendor names students usually leave out ("Oracle Java" -> "Java").
SHORT_VENDORS = ("Oracle ", "Atlassian ", "Google ", "IBM ", "The MathWorks ", "OpenAI ")


def display_name(label: str) -> str:
    """Short, familiar name for a skill.

    "Structured query language SQL" -> "SQL", "Amazon Web Services AWS software" -> "AWS",
    "Oracle Java" -> "Java", "Microsoft Excel" stays as it is.
    """
    base = label[: -len(" software")] if label.endswith(" software") and len(label.split()) > 1 else label
    words = base.split()
    last = words[-1] if words else ""
    if len(words) >= 3 and _ACRONYM.match(last) and _long_form(words[:-1], last.lower()):
        return last
    if len(words) >= 3 and _ACRONYM.match(words[-2]) and _long_form(words[:-2], words[-2].lower()):
        return f"{words[-2]} {last}"  # "Amazon Web Services AWS SageMaker" -> "AWS SageMaker"
    for v in SHORT_VENDORS:
        rest = base[len(v):]
        # "Google Cloud" and "Oracle Database" keep the vendor: "Cloud" alone means nothing.
        if base.startswith(v) and rest and not is_common_word(rest, 4.2):
            return rest
    return base


def _is_subsequence(small: str, big: str) -> bool:
    it = iter(big)
    return all(ch in it for ch in small)


def _long_form(before: list[str], letters: str) -> str | None:
    """Find the words an acronym stands for, e.g. "Structured query language" for SQL.

    Initials must be in the acronym in order and start with its first letter,
    which allows "Hypertext markup language" (h, m, l) for HTML. It must cover most
    letters, so "Information System" is not taken as the long form of ILWIS.
    """
    for k in range(min(len(letters), len(before)), max(2, len(letters) - 1) - 1, -1):
        chunk = before[-k:]
        initials = "".join(x[0] for x in chunk).lower()
        if initials[0] == letters[0] and _is_subsequence(initials, letters):
            return " ".join(chunk)
    return None


def load_onet(onet_dir: Path) -> list[Skill]:
    tools: dict[str, dict] = {}
    with open(onet_dir / "Software Skills.txt", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            name = row["Workplace Example"].strip()
            t = tools.setdefault(name, {"occ": set(), "hot": False, "cat": row["Element Name"]})
            t["occ"].add(row["O*NET-SOC Code"])
            t["hot"] |= row.get("Hot Technology") == "Y"

    skills = []
    for name, t in tools.items():
        if is_generic(name):
            continue
        skills.append(
            Skill(
                id=f"onet:{slug(name)}", label=name, type="tool", source="onet", aliases=auto_aliases(name),
                hot=t["hot"], occupations=len(t["occ"]), category=t["cat"],
            )
        )

    general: dict[str, set] = defaultdict(set)
    for fname in ("Essential Skills.txt", "Transferable Skills.txt"):
        path = onet_dir / fname
        if not path.exists():
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                general[row["Element Name"]].add(row["O*NET-SOC Code"])
    for name, occ in general.items():
        skills.append(
            Skill(
                id=f"onet:{slug(name)}", label=name, type="soft", source="onet", occupations=len(occ),
                # "Writing" or "Science" alone appear in normal sentences
                # ("Computer Science"), so single words only count in a Skills section.
                skills_section_only=len(name.split()) == 1,
            )
        )
    return skills


def load_esco(csv_path: Path) -> list[Skill]:
    """ESCO skills CSV (skills_en.csv from the ESCO download page)."""
    skills = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            label = (row.get("preferredLabel") or "").strip()
            uri = (row.get("conceptUri") or "").strip()
            if not label or not uri or row.get("status", "released") != "released":
                continue
            alts = [a.strip() for a in (row.get("altLabels") or "").splitlines() if a.strip()]
            # "Python (computer programming)" -> also "Python"
            m = re.match(r"^(.*?)\s*\((.*)\)$", label)
            if m:
                alts.append(m.group(1))
            skill_type = "concept" if row.get("skillType") == "knowledge" else "soft"
            skills.append(
                Skill(
                    id=f"esco:{uri.rsplit('/', 1)[-1]}", label=label, type=skill_type, source="esco",
                    aliases=[a for a in dict.fromkeys(alts) if _ok_alias(a, label)], esco_uri=uri,
                )
            )
    return skills


def apply_custom(skills: list[Skill], custom: dict) -> list[Skill]:
    by_label = {s.label.lower(): s for s in skills}
    blocked = {b.lower() for b in custom.get("blocked_labels", [])}
    skills = [s for s in skills if s.label.lower() not in blocked]

    for item in custom.get("custom_skills", []):
        label = item["label"]
        existing = by_label.get(label.lower())
        if existing:
            existing.aliases += [a for a in item.get("aliases", []) if a not in existing.aliases]
            continue
        s = Skill(id=f"custom:{slug(label)}", label=label, type=item.get("type", "concept"), source="custom",
                  aliases=list(item.get("aliases", [])))
        skills.append(s)
        by_label[label.lower()] = s

    missing = []
    for alias, target in (custom.get("aliases") or {}).items():
        s = by_label.get(str(target).lower())
        if s is None:
            missing.append(f"{alias} -> {target}")
        elif alias not in s.aliases:
            s.aliases.append(alias)
    if missing:
        raise ValueError("aliases.yaml points to skills that do not exist: " + "; ".join(missing))
    return skills


def merge_esco(skills: list[Skill], esco: list[Skill]) -> list[Skill]:
    """If an ESCO name already exists, link it to that skill instead of adding a duplicate."""
    owner = {}
    for s in skills:
        for p in [s.label, *s.aliases]:
            owner.setdefault(key_of(p), s)
    for e in esco:
        match = next((owner[key_of(p)] for p in [e.label, *e.aliases] if key_of(p) in owner), None)
        if match:
            match.esco_uri = match.esco_uri or e.esco_uri
            continue
        skills.append(e)
        for p in [e.label, *e.aliases]:
            owner.setdefault(key_of(p), e)
    return skills


def build_taxonomy(onet_dir: Path, aliases_file: Path, esco_csv: Path | None = None) -> Taxonomy:
    skills = load_onet(onet_dir)
    custom = yaml.safe_load(aliases_file.read_text()) or {}
    skills = apply_custom(skills, custom)
    if esco_csv and esco_csv.exists():
        skills = merge_esco(skills, load_esco(esco_csv))
    # Duplicate ids can happen when two names slug the same way; keep the first.
    unique = {}
    for s in skills:
        unique.setdefault(s.id, s)
    final = list(unique.values())
    labels = {s.label.lower() for s in final}
    banned = {a.lower() for a in custom.get("blocked_aliases", [])}
    for s in final:
        short = display_name(s.label) if s.source == "onet" else s.label
        # Do not use a short name that is another skill's real name, or a banned one.
        ok = short == s.label or (short.lower() not in labels and short.lower() not in banned)
        s.display = short if ok else s.label
        s.aliases = [a for a in s.aliases if a.lower() not in banned]
    return Taxonomy(final)
