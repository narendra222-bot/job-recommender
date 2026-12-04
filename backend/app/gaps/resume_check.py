"""Resume quality checklist and resume-vs-job comparison.

The quality checks are simple rules that recruiters and ATS guides commonly
mention (contact info, clear sections, numbers in bullet points, action verbs,
sensible length). Each check says good / warn / bad with a short tip.
"""

import re

ACTION_VERBS = {
    "achieved", "analyzed", "analysed", "automated", "built", "collaborated", "conducted", "configured", "created",
    "debugged", "delivered", "deployed", "designed", "developed", "drove", "enhanced", "established", "evaluated",
    "implemented", "improved", "increased", "integrated", "launched", "led", "maintained", "managed", "migrated",
    "optimized", "optimised", "organized", "planned", "presented", "reduced", "refactored", "researched",
    "resolved", "scaled", "shipped", "solved", "streamlined", "tested", "trained", "wrote",
}
NUMBER = re.compile(r"\d")
BULLET = re.compile(r"^[\s•\-–—*▪●■◦➤►]+")


def _check(cid: str, title: str, status: str, detail: str) -> dict:
    return {"id": cid, "title": title, "status": status, "detail": detail}


def quality_checks(sections: dict[str, str], contact: dict, columns: list[int], words: int) -> list[dict]:
    checks = []
    has_email, has_phone = bool(contact.get("email")), bool(contact.get("phone"))
    checks.append(_check("contact", "Contact details",
                         "good" if has_email and has_phone else "bad" if not has_email else "warn",
                         "Email and phone found." if has_email and has_phone
                         else "Add " + " and ".join(x for x, ok in (("an email", has_email), ("a phone number", has_phone))
                                                   if not ok) + " at the top."))
    links = contact.get("links") or []
    checks.append(_check("links", "LinkedIn / GitHub", "good" if links else "warn",
                         f"Found: {', '.join(links)}." if links
                         else "Add a LinkedIn or GitHub link so recruiters can see your work."))

    checks.append(_check("skills_section", "Skills section", "good" if "skills" in sections else "bad",
                         "Clear Skills section found." if "skills" in sections
                         else "Add a section called \"Skills\". ATS tools look for it."))
    work = [s for s in ("experience", "internships", "projects") if s in sections]
    checks.append(_check("work", "Projects or experience", "good" if work else "bad",
                         f"Found: {', '.join(work)}." if work else "Add projects or internships to show what you built."))
    checks.append(_check("summary", "Short summary", "good" if "summary" in sections else "warn",
                         "Summary found." if "summary" in sections
                         else "A 2-3 line summary at the top helps recruiters see your goal quickly."))

    lines = [BULLET.sub("", ln).strip() for s in work for ln in sections[s].split("\n") if ln.strip()]
    with_numbers = sum(1 for ln in lines if NUMBER.search(ln))
    status = "good" if with_numbers >= 2 else "warn" if with_numbers == 1 else "bad"
    checks.append(_check("numbers", "Results with numbers", status if lines else "warn",
                         f"{with_numbers} of {len(lines)} lines show a number (users, %, time saved)." if lines
                         else "No project or experience lines to check.")
                  | ({"tip": "Example: \"Cut report time by 40%\" instead of \"Made reports faster\"."}
                     if with_numbers < 2 else {}))

    starts = sum(1 for ln in lines if ln.split()[0].lower().strip(",.:;") in ACTION_VERBS) if lines else 0
    ratio = starts / len(lines) if lines else 0
    checks.append(_check("verbs", "Lines start with action verbs",
                         "good" if ratio >= 0.5 else "warn",
                         f"{starts} of {len(lines)} lines start with a verb like Built, Designed, Improved." if lines
                         else "No project or experience lines to check."))

    if words < 250:
        status, detail = "warn", f"{words} words. That is short; add project details and results."
    elif words > 1100:
        status, detail = "warn", f"{words} words. That is long for a student resume; aim for one page."
    else:
        status, detail = "good", f"{words} words. Good length."
    checks.append(_check("length", "Length", status, detail))

    if 2 in columns:
        checks.append(_check("layout", "Layout", "warn",
                             "Two-column layout. We read it correctly, but some ATS tools mix up columns. "
                             "A single column is the safest choice."))
    else:
        checks.append(_check("layout", "Layout", "good", "Single-column layout, easy for ATS tools to read."))
    return checks


def quality_score(checks: list[dict]) -> int:
    points = {"good": 1.0, "warn": 0.5, "bad": 0.0}
    return round(100 * sum(points[c["status"]] for c in checks) / len(checks)) if checks else 0
