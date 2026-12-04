"""Load job postings from the public datasets into one simple format.

Datasets (from Hugging Face):
- makenomistakesllc/tech-job-postings-9-ats  (CC BY 4.0; Sep 2026, full descriptions, posted dates)
- NextGig-Rocks/global-job-postings-multi-ats (CC BY 4.0; Jun 2026, short descriptions + lists of
  responsibilities, qualifications and skills, which we join into one text)
- muhammetakkurt/naukri-jobs-dataset (CC BY-NC 4.0, non-commercial use only; Indian jobs
  from Naukri.com, 2024, short descriptions plus skill tags and an experience range)
"""

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path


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
    salary: str = ""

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
    import pandas as pd  # only needed when loading datasets, not in the web app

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


_CUR = {"USD": "$", "INR": "₹", "GBP": "£", "EUR": "€", "CAD": "CA$", "AUD": "A$"}
_PER = {"year": "year", "yearly": "year", "annual": "year", "month": "month", "monthly": "month",
        "hour": "hour", "hourly": "hour", "week": "week", "day": "day"}


def _num(v) -> float | None:
    try:
        x = float(_s(v))
    except ValueError:
        return None
    return x if x > 0 and not math.isnan(x) else None


def salary_text(lo, hi, currency, period) -> str:
    """ "$150k–300k / year", "$16–21 / hour". Empty when there is no number."""
    lo, hi = _num(lo), _num(hi)
    if lo is None and hi is None:
        return ""
    cur = _CUR.get(_s(currency).upper(), (_s(currency).upper() + " ") if _s(currency) else "$")
    per = _PER.get(_s(period).lower(), "")

    def fmt(x: float) -> str:
        return f"{x / 1000:.0f}k" if x >= 10000 else (f"{x:.0f}" if x >= 100 else f"{x:.2f}".rstrip("0").rstrip("."))

    body = fmt(lo) if hi is None or lo == hi else fmt(hi) if lo is None else f"{fmt(lo)}–{fmt(hi)}"
    return f"{cur}{body}" + (f" / {per}" if per else "")


_LPA = re.compile(r"^\s*([\d.]+)\s*-\s*([\d.]+)\s*Lacs?\s*PA", re.I)


def naukri_salary(v) -> str:
    """ "10-20 Lacs PA" -> "₹10–20 LPA"; "Unpaid" stays; "Not disclosed" -> ""."""
    raw = _s(v)
    m = _LPA.match(raw)
    if m:
        return f"₹{m.group(1)}–{m.group(2)} LPA"
    return "Unpaid" if raw.lower() == "unpaid" else ""


def _record(source, source_id, title, company, location, country, remote, emp, posted, url, text,
            min_words=MIN_WORDS, years_range=None):
    title = _s(title)
    family = family_of(title)
    if family is None:
        return None
    text = clean_text(text)
    if len(text.split()) < min_words:
        return None
    level, years = job_level(title, text)
    if years_range is not None:  # the board's own experience range beats guessing from text
        years = years_range[0]
        if level == "mid" or not _SENIOR_WORD.search(title):
            level = "entry" if years <= 1 else "mid" if years <= 4 else "senior"
    return JobRecord(source, _s(source_id), title, _s(company), _s(location), _country(country), remote,
                     _s(emp), posted, _s(url), text, family, level, years)


def load_ats9(path: Path) -> list[JobRecord]:
    import pandas as pd

    df = pd.read_parquet(path)
    out = []
    for r in df.to_dict("records"):
        rec = _record("ats9", r["job_id"], r["title"], r["company"], r["location_raw"], r["country"],
                      _bool(r["is_remote"]), r["employment_type"], _date(r["posted_at"]), r["apply_url"],
                      _s(r["description_text"]))
        if rec:
            rec.salary = salary_text(r.get("salary_min"), r.get("salary_max"), r.get("salary_currency"),
                                     r.get("salary_period"))
            out.append(rec)
    return out


def load_nextgig(path: Path) -> list[JobRecord]:
    import pandas as pd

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
            rec.salary = salary_text(r.get("salary_min"), r.get("salary_max"), r.get("salary_currency"),
                                     r.get("salary_rate_unit"))
            out.append(rec)
    return out


_EXP = re.compile(r"(\d{1,2})\s*-\s*(\d{1,2})\s*Yrs", re.I)
_SENIOR_WORD = re.compile(r"\b(senior|sr\.?|lead|principal|staff|head|manager|architect)\b", re.I)
NAUKRI_MIN_WORDS = 40  # Naukri gives a short summary; the skill tags carry most of the signal


def load_naukri(paths: list[Path], target: int = 6000, seed: int = 7) -> list[JobRecord]:
    """Indian tech jobs. All entry-level posts that pass the filters are kept, then
    mid and senior posts are sampled (same seed = same sample) up to `target`."""
    import random

    rows, seen = [], set()
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("jobId") in seen:
                    continue
                seen.add(r.get("jobId"))
                rows.append(r)
    out = []
    for r in rows:
        m = _EXP.search(_s(r.get("experience")))
        if not m:
            continue
        lo, hi = int(m.group(1)), int(m.group(2))
        tags = [t.strip() for t in _s(r.get("tagsAndSkills")).split(",") if t.strip()]
        desc = re.sub(r"<[^>]+>", "\n", _s(r.get("jobDescription")))
        parts = [desc, f"Experience: {lo} to {hi} years."]
        if tags:
            parts.append("Skills: " + ", ".join(tags))
        location = _s(r.get("location"))
        posted = _date(r.get("createdDate"))
        if posted and posted.year < 2000:
            posted = None
        rec = _record("naukri", r.get("jobId"), r.get("title"), r.get("companyName"), location, "IN",
                      True if "remote" in location.lower() else None, "", posted, r.get("jdURL"), "\n".join(parts),
                      min_words=NAUKRI_MIN_WORDS, years_range=(lo, hi))
        if rec:
            rec.salary = naukri_salary(r.get("salary"))
            out.append(rec)
    out = dedupe(out)
    rng = random.Random(seed)
    entry = [r for r in out if r.seniority == "entry"]
    rest = [r for r in out if r.seniority != "entry"]
    rng.shuffle(entry)
    rng.shuffle(rest)
    keep = entry[: int(target * 0.6)]
    return keep + rest[: max(0, target - len(keep))]


def dedupe(records: list[JobRecord]) -> list[JobRecord]:
    """Same title + company + start of text = same posting (often listed on two boards)."""
    seen, out = set(), []
    for r in records:
        key = (r.title.lower(), r.company.lower(), r.text[:300].lower())
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out
