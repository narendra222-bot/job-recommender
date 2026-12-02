"""Role family and seniority level of a job, from its title and text."""

import re

# Checked in this order; the first match wins. More specific families come first,
# so "Data Engineer" is not caught by the general "engineer" rule.
FAMILY_RULES: list[tuple[str, str]] = [
    ("qa_testing", r"\b(qa|quality assurance|sdet|test(ing)? engineer|tester|test automation)\b"),
    ("data_engineering", r"\b(data engineer|analytics engineer|etl developer|big data)\b"),
    ("data_science_ml", r"\b(data scientist|machine learning|ml engineer|mlops|ai engineer|ai/ml|applied scientist|"
                        r"deep learning|nlp|computer vision)\b"),
    ("data_analysis", r"\b(data analyst|business analyst|bi analyst|business intelligence|reporting analyst|"
                      r"insights analyst|product analyst|analytics analyst)\b"),
    ("devops_cloud", r"\b(devops|site reliability|sre|cloud engineer|platform engineer|infrastructure engineer|"
                     r"cloud architect)\b"),
    ("security", r"\b(security engineer|cyber ?security|security analyst|appsec|soc analyst|penetration)\b"),
    ("web_development", r"\b(front[- ]?end|full[- ]?stack|web developer|ui engineer)\b"),
    ("software_engineering", r"\b(software engineer|software developer|backend|back[- ]end|developer|programmer|swe|"
                             r"ios|android|mobile engineer)\b"),
    ("product_design", r"\b(product manager|product owner|ux|ui/ux|product designer|ux designer|ui designer)\b"),
]
_COMPILED = [(name, re.compile(p, re.I)) for name, p in FAMILY_RULES]

FAMILY_NAMES = {
    "web_development": "Web Development",
    "software_engineering": "Software Engineering",
    "data_analysis": "Data Analysis",
    "data_science_ml": "Data Science & ML",
    "data_engineering": "Data Engineering",
    "devops_cloud": "DevOps & Cloud",
    "security": "Cybersecurity",
    "qa_testing": "QA & Testing",
    "product_design": "Product & Design",
}

LEVELS = ["entry", "mid", "senior"]

_SENIOR_TITLE = re.compile(r"\b(senior|sr\.?|staff|principal|lead|head|director|manager|architect|vp|chief|iii|iv)\b", re.I)
_ENTRY_TITLE = re.compile(r"\b(intern(ship)?|junior|jr\.?|entry[- ]level|graduate|new grad|trainee|apprentice|"
                          r"fresher|associate|i)\b", re.I)
_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs?)\b[^.\n]{0,60}?\bexperience", re.I)


def family_of(title: str) -> str | None:
    for name, pattern in _COMPILED:
        if pattern.search(title or ""):
            return name
    return None


def required_years(text: str) -> int | None:
    """Biggest "N+ years ... experience" asked for (ignores silly numbers)."""
    years = [int(m.group(1)) for m in _YEARS.finditer(text or "")]
    years = [y for y in years if 0 < y <= 15]
    return max(years) if years else None


def level_from_years(years: int | None) -> str | None:
    if years is None:
        return None
    if years <= 1:
        return "entry"
    return "mid" if years <= 4 else "senior"


def job_level(title: str, text: str) -> tuple[str, int | None]:
    """Seniority from the title first (it is the clearest signal), then from years asked."""
    years = required_years(text)
    if _SENIOR_TITLE.search(title or ""):
        return "senior", years
    if _ENTRY_TITLE.search(title or ""):
        return "entry", years
    return level_from_years(years) or "mid", years
