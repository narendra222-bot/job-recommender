"""Load job postings from the public datasets into one simple format.

Datasets (both CC BY 4.0, from Hugging Face):
- makenomistakesllc/tech-job-postings-9-ats  (Sep 2026, full descriptions, posted dates)
- NextGig-Rocks/global-job-postings-multi-ats (Jun 2026, short descriptions + lists of
  responsibilities, qualifications and skills, which we join into one text)
"""

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from .clean import clean_text
from .families import family_of, job_level

MIN_WORDS = 120  # shorter postings do not say enough about the job

COUNTRY = {
    "us": "US", "usa": "US", "united states": "US", "united states of america": "US",
    "uk": "GB", "gb": "GB", "united kingdom": "GB", "england": "GB",
    "in": "IN", "india": "IN", "ca": "CA", "canada": "CA", "de": "DE", "germany": "DE",
}


@dataclass
class JobRecord:
    source: str
    source_id: str
    title: str
    company: str
    location: str
    country: str
    remote: bool | None
    employment_type: str
    posted_at: date | None
    url: str
    text: str
    family: str
    seniority: str
    min_years: int | None

    @property
    def words(self) -> int:
        return len(self.text.split())


def _s(v) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    return str(v).strip()


def _country(v) -> str:
    raw = _s(v)
    return COUNTRY.get(raw.lower(), raw.upper() if len(raw) == 2 else raw)


def _date(v) -> date | None:
    s = _s(v)
    if not s:
        return None
    d = pd.to_datetime(s, errors="coerce", format="mixed")
    return None if pd.isna(d) else d.date()


def _list(v) -> list[str]:
    raw = v
    if isinstance(v, str):
        try:
            raw = json.loads(v)
        except ValueError:
            return [v]
    if raw is None or isinstance(raw, float):
        return []
    if isinstance(raw, (list, tuple)) or hasattr(raw, "tolist"):
        return [_s(x) for x in list(raw) if _s(x)]
    return [_s(raw)]


def _bool(v) -> bool | None:
    s = _s(v).lower()
    return True if s in ("true", "1", "yes") else False if s in ("false", "0", "no") else None


def _record(source, source_id, title, company, location, country, remote, emp, posted, url, text):
    title = _s(title)
    family = family_of(title)
    if family is None:
        return None
    text = clean_text(text)
    if len(text.split()) < MIN_WORDS:
        return None
    level, years = job_level(title, text)
    return JobRecord(source, _s(source_id), title, _s(company), _s(location), _country(country), remote,
                     _s(emp), posted, _s(url), text, family, level, years)


def load_ats9(path: Path) -> list[JobRecord]:
    df = pd.read_parquet(path)
    out = []
    for r in df.to_dict("records"):
        rec = _record("ats9", r["job_id"], r["title"], r["company"], r["location_raw"], r["country"],
                      _bool(r["is_remote"]), r["employment_type"], _date(r["posted_at"]), r["apply_url"],
                      _s(r["description_text"]))
        if rec:
            out.append(rec)
    return out


def load_nextgig(path: Path) -> list[JobRecord]:
    df = pd.read_parquet(path)
    out = []
    for i, r in enumerate(df.to_dict("records")):
        parts = [_s(r["job_description"])]
        for col in ("responsibilities", "minimum_qualifications", "preferred_qualifications"):
            parts += _list(r[col])
        skills = _list(r["skills_required"])
        if skills:
            parts.append("Skills: " + ", ".join(skills))
        remote = True if _s(r["work_model"]).lower() == "remote" else None
        location = _s(r["location_resolved"]) or _s(r["city"])
        source_id = hashlib.md5(f"{r['title']}|{r['company_name']}|{i}".encode()).hexdigest()[:16]
        rec = _record("nextgig", source_id, r["title"], r["company_name"], location, r["country"], remote,
                      r["employment_type"], _date(r["date_posted"]), "", "\n".join(parts))
        if rec:
            out.append(rec)
    return out


def dedupe(records: list[JobRecord]) -> list[JobRecord]:
    """Same title + company + start of text = same posting (often listed on two boards)."""
    seen, out = set(), []
    for r in records:
        key = (r.title.lower(), r.company.lower(), r.text[:300].lower())
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out
