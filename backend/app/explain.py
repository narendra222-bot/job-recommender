"""Plain-English "why this job fits you" text.

Uses a small local model through Ollama when it is running, and a template
otherwise. The model only gets facts we computed (matched and missing
skills, level, score), and is told not to add anything else, so it rewords
our result instead of inventing one.
"""

import threading

import httpx

PROMPT = """You help a student understand one job match. Use ONLY the facts below.
Do not add skills, companies or numbers that are not listed. Write 3 short sentences
in simple English, speaking to the student as "you":
1) why this job fits (or does not fit) them, 2) the most useful skill to add,
3) one concrete thing to do this week.

Facts:
- Job: {title} at {company} ({seniority} level, {family})
- Skill match: {score}% of the job's skills
- Skills you have that the job asks for: {have}
- Skills you probably have (from related skills): {implied}
- Skills the job asks for that you are missing, most important first: {missing}
- Level: {level}
"""


def _list(xs, n=6):
    return ", ".join(xs[:n]) if xs else "none"


def _distinct(names: list[str]) -> list[str]:
    """Drop names that repeat a longer one ("SAP" after "SAP Business Intelligence")."""
    out: list[str] = []
    for n in names:
        low = n.lower()
        if not any(low in o.lower() or o.lower() in low for o in out):
            out.append(n)
    return out


def template_text(m: dict) -> str:
    """Explanation built from the match result without any model."""
    j = m["job"]
    have, missing = _distinct(m["have"] + m["implied"]), _distinct(m["missing"])
    if m["good_match"]:
        first = f"This {j['title']} role is a good match: you already have {m['skill_match']}% of the skills it asks for"
    else:
        first = f"This {j['title']} role is a partial match: you have {m['skill_match']}% of the skills it asks for"
    first += f", including {_list(have, 3)}." if have else "."
    if missing:
        second = f"The most useful skill to add is {missing[0]}"
        second += f", followed by {_list(missing[1:], 2)}." if len(missing) > 1 else "."
        third = f"This week, try a small project that uses {missing[0]} and add it to your resume."
    else:
        second = "You are not missing any of the skills we found in this job post."
        third = "This week, tailor your resume summary to this role and apply."
    return " ".join([first, second, m["level"]["note"], third])


def llm_text(m: dict, url: str, model: str, timeout: float) -> str | None:
    """Ask the local model; return None when it is not available (or switched off)."""
    if not url or not url.startswith("http"):  # "", "off": no model
        return None
    j = m["job"]
    prompt = PROMPT.format(title=j["title"], company=j["company"] or "a company", seniority=j["seniority"],
                           family=j["family_name"], score=m["skill_match"], have=_list(m["have"]),
                           implied=_list(m["implied"]), missing=_list(m["missing"]), level=m["level"]["note"])
    try:
        res = httpx.post(f"{url.rstrip('/')}/api/generate", timeout=timeout, json={
            "model": model, "prompt": prompt, "stream": False,
            "options": {"temperature": 0.3, "num_predict": 220},
        })
        res.raise_for_status()
        text = (res.json().get("response") or "").strip()
        return text or None
    except (httpx.HTTPError, ValueError):
        return None


# One model call at a time: a laptop CPU gets slower for everyone when several run together,
# and a request for an explanation that is being written waits for it instead of starting again.
_LLM_LOCK = threading.Lock()


def explain(m: dict, settings, cache: dict, key) -> dict:
    if key in cache:
        return cache[key]
    with _LLM_LOCK:
        if key in cache:
            return cache[key]
        return _explain(m, settings, cache, key)


def _explain(m: dict, settings, cache: dict, key) -> dict:
    text = llm_text(m, settings.llm_url, settings.llm_model, settings.llm_timeout)
    out = ({"text": text, "source": "llm", "model": settings.llm_model} if text
           else {"text": template_text(m), "source": "template", "model": None})
    if text:  # only cache model answers; the template is cheap and lets us retry the model
        cache[key] = out
    return out
