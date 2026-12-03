"""Turn a roadmap into a week-by-week study plan.

Hours per skill are rough estimates for a student starting from the basics
(enough to use the skill in a small project, not to master it). They are
here so a plan can be spread over weeks; the student picks how many hours a
week they have.
"""

from datetime import date, timedelta

# Rough hours to reach "can use it in a small project".
HEAVY = 24  # big languages, frameworks, cloud platforms, maths
LIGHT = 6   # small tools and ways of working
DEFAULT = 12
EFFORT = {
    **{k: HEAVY for k in ["Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Kotlin", "React", "Angular",
                          "Google Angular", "Node.js", "Spring Boot", "Django", "Machine Learning", "Deep Learning",
                          "Statistics", "Data Structures", "Algorithms", "AWS", "Microsoft Azure", "Google Cloud",
                          "Kubernetes", "Apache Spark", "PyTorch", "TensorFlow", "System Design", "Computer Science"]},
    **{k: LIGHT for k in ["Git", "GitHub", "JIRA", "Agile", "Scrum", "Microsoft Excel", "Postman", "JSON", "Bash",
                          "Linux", "Confluence", "Communication", "Teamwork", "REST", "RESTful API", "Figma", "HTML",
                          "CSS", "A/B Testing", "Jupyter"]},
}


def hours_for(skill: str) -> int:
    return EFFORT.get(skill, DEFAULT)


def tasks_for(step: dict) -> list[str]:
    skill, res = step["skill"], step.get("resource")
    out = []
    if res:
        verb = {"course": "Work through", "docs": "Read the getting-started part of", "tutorial": "Follow",
                "practice": "Do the exercises in"}.get(res.get("type"), "Go through")
        out.append(f"{verb} \"{res['title']}\" ({res['provider']})")
    else:
        out.append(f"Find one free beginner guide for {skill} and follow it")
    out.append(f"Build a small project that uses {skill}, and put it on GitHub")
    out.append(f"Add {skill} to your resume with one line about that project")
    return out


def build_plan(steps: list[dict], hours_per_week: int, start: date | None = None) -> dict:
    """Split the not-yet-done steps into weeks of `hours_per_week` hours.
    A big skill can run over several weeks; a week can hold several small skills."""
    hours_per_week = max(1, min(int(hours_per_week), 60))
    start = start or date.today()
    start = start - timedelta(days=start.weekday())  # Monday of this week
    todo = [s for s in steps if not s.get("done")]
    weeks: list[dict] = []
    week, room = [], hours_per_week
    for s in todo:
        need, part, total = hours_for(s["skill"]), 1, -(-hours_for(s["skill"]) // hours_per_week)
        while need > 0:
            take = min(need, room)
            week.append({"skill": s["skill"], "skill_id": s["skill_id"], "hours": take, "part": part,
                         "parts": max(total, part), "more_jobs": s.get("more_jobs", 0),
                         "resource": s.get("resource"), "tasks": tasks_for(s), "finishes": take == need})
            need -= take
            room -= take
            part += 1
            if room == 0:
                weeks.append(week)
                week, room = [], hours_per_week
    if week:
        weeks.append(week)
    # fix "part x of y" now that we know how many parts each skill really took
    count: dict[str, int] = {}
    for w in weeks:
        for item in w:
            count[item["skill"]] = max(count.get(item["skill"], 0), item["part"])
    out = []
    for i, w in enumerate(weeks):
        for item in w:
            item["parts"] = count[item["skill"]]
        begin = start + timedelta(weeks=i)
        out.append({"week": i + 1, "starts": begin.isoformat(), "ends": (begin + timedelta(days=6)).isoformat(),
                    "hours": sum(x["hours"] for x in w), "items": w})
    total_hours = sum(hours_for(s["skill"]) for s in todo)
    return {"hours_per_week": hours_per_week, "total_hours": total_hours, "weeks": out,
            "skills": len(todo), "done_skills": len(steps) - len(todo),
            "finish": out[-1]["ends"] if out else None,
            "more_jobs": sum(s.get("more_jobs", 0) for s in todo)}
