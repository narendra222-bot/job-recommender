"""Readiness, what-if, resume-vs-job checker, feedback, accounts and progress."""

import pytest
from fastapi.testclient import TestClient

from app.auth import hash_password, make_token, read_token, verify_password
from app.config import Settings
from app.db import make_session_factory
from app.gaps.resume_check import quality_checks, quality_score
from app.main import create_app
from app.ranking.store import build_indexes, save_jobs

from . import samples
from .test_jobs_ranking import FakeEncoder, _records


@pytest.fixture
def client(tmp_path, taxonomy_path, tax):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 't.db'}", upload_dir=tmp_path / "up",
                        taxonomy_path=taxonomy_path, index_dir=tmp_path / "index",
                        secret_file=tmp_path / "secret")
    Session = make_session_factory(settings.database_url)
    with Session() as s:
        save_jobs(s, _records(), tax)
        build_indexes(s, settings.index_dir, FakeEncoder())
    with TestClient(create_app(settings, encoder=FakeEncoder(), reranker=None)) as c:
        yield c


def upload(client, headers=None):
    files = {"file": ("ravi.pdf", samples.two_column_pdf(), "application/pdf")}
    res = client.post("/api/resumes", files=files, headers=headers or {})
    assert res.status_code == 201, res.text
    return samples.remember_key(client, res)["id"]


def register(client, email="ravi@example.com"):
    res = client.post("/api/auth/register", json={"email": email, "name": "Ravi", "password": "secret-pass-1"})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['token']}"}


# --- unit ----------------------------------------------------------------------

def test_password_and_token():
    h = hash_password("hello-world-1")
    assert verify_password("hello-world-1", h) and not verify_password("wrong", h)
    tok = make_token(7, b"k", now=1000)
    assert read_token(tok, b"k", now=1000) == 7
    assert read_token(tok, b"other", now=1000) is None  # wrong signature
    assert read_token(tok, b"k", now=1000 + 31 * 86400) is None  # expired


def test_quality_checks():
    good = quality_checks(
        {"skills": "Python", "projects": "Built a dashboard used by 200 students\nReduced load time by 30%",
         "summary": "Data student"},
        {"email": "a@b.co", "phone": "123", "links": ["github.com/a"]}, [1], 400)
    assert quality_score(good) == 100
    bad = quality_checks({}, {}, [2], 100)
    statuses = {c["id"]: c["status"] for c in bad}
    assert statuses["contact"] == "bad" and statuses["skills_section"] == "bad" and statuses["layout"] == "warn"


# --- readiness and what-if -------------------------------------------------------

def test_readiness(client):
    rid = upload(client)
    body = client.get(f"/api/resumes/{rid}/readiness").json()
    roles = {r["family"]: r for r in body["roles"]}
    assert body["best_fit"] == "data_analysis"
    assert roles["data_analysis"]["score"] > roles["devops_cloud"]["score"]
    assert 0 <= roles["data_analysis"]["score"] <= 100


def test_whatif(client):
    rid = upload(client)
    body = client.get(f"/api/resumes/{rid}/whatif?family=devops_cloud&skills=Kubernetes,Docker,AWS").json()
    assert body["good_matches_now"] == 0
    gains = {r["skill"]: r["more_jobs"] for r in body["skills"]}
    assert set(gains) == {"Kubernetes", "Docker", "AWS"}
    assert all(v >= 0 for v in gains.values())
    auto = client.get(f"/api/resumes/{rid}/whatif?family=data_analysis").json()
    assert auto["skills"], "should suggest skills when none are given"


def test_roadmap_steps_have_gain(client):
    rid = upload(client)
    body = client.get(f"/api/resumes/{rid}/roadmap?family=devops_cloud").json()
    assert body["steps"]
    assert all("more_jobs" in s and s["done"] is False for s in body["steps"])


# --- resume vs job ---------------------------------------------------------------

def test_match_check(client):
    rid = upload(client)
    jobs = client.get("/api/jobs?family=data_analysis").json()
    junior = next(j for j in jobs if j["title"] == "Junior Data Analyst")
    body = client.get(f"/api/resumes/{rid}/match/{junior['id']}").json()
    assert body["skill_match"] >= 50 and body["good_match"]
    assert "SQL" in body["have"]
    assert body["level"]["yours"] == "entry"
    assert {c["id"] for c in body["checks"]} >= {"contact", "skills_section", "numbers", "verbs", "length", "layout"}
    assert 0 <= body["quality_score"] <= 100
    assert client.get(f"/api/resumes/{rid}/match/99999").status_code == 404


# --- feedback --------------------------------------------------------------------

def test_feedback_thumbs_and_grades(client):
    rid = upload(client)
    job_id = client.get("/api/jobs").json()[0]["id"]
    assert client.post("/api/feedback", json={"resume_id": rid, "job_id": job_id, "kind": "thumb", "value": 1}).is_success
    # Changing the vote updates the same row.
    client.post("/api/feedback", json={"resume_id": rid, "job_id": job_id, "kind": "thumb", "value": -1})
    assert client.post("/api/feedback", json={"resume_id": rid, "job_id": job_id, "kind": "grade",
                                              "value": 2, "grader": "Devang"}).is_success
    fb = client.get(f"/api/resumes/{rid}/feedback?grader=Devang").json()
    assert fb[str(job_id)] == {"thumb": -1, "grade": 2}
    assert client.post("/api/feedback", json={"resume_id": rid, "job_id": job_id, "kind": "grade",
                                              "value": 2}).status_code == 400  # grader name needed
    assert client.post("/api/feedback", json={"resume_id": rid, "job_id": job_id, "kind": "grade",
                                              "value": 5, "grader": "X"}).status_code == 400
    export = client.get("/api/feedback/export?kind=grade").json()
    assert export == [{**export[0], "resume_id": rid, "job_id": job_id, "value": 2, "grader": "Devang"}]


# --- accounts and progress ---------------------------------------------------------

def test_register_login_and_errors(client):
    register(client)
    assert client.post("/api/auth/register", json={"email": "RAVI@example.com", "name": "R",
                                                   "password": "another-pass"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "ravi@example.com", "password": "nope"}).status_code == 401
    ok = client.post("/api/auth/login", json={"email": "Ravi@Example.com", "password": "secret-pass-1"})
    assert ok.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {ok.json()['token']}"}).json()
    assert me["email"] == "ravi@example.com"
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_private_resumes(client):
    alice = register(client, "alice@example.com")
    bob = register(client, "bob@example.com")
    rid = upload(client, alice)
    assert client.get(f"/api/resumes/{rid}", headers=alice).status_code == 200
    assert client.get(f"/api/resumes/{rid}", headers=bob).status_code == 404
    assert client.get(f"/api/resumes/{rid}").status_code == 404
    assert [r["id"] for r in client.get("/api/me/resumes", headers=alice).json()] == [rid]
    # An anonymous upload can be claimed later.
    anon = upload(client)
    assert client.post(f"/api/me/resumes/{anon}/claim", headers=bob).is_success
    assert client.post(f"/api/me/resumes/{anon}/claim", headers=alice).status_code == 404


def test_progress_raises_readiness(client):
    h = register(client)
    rid = upload(client, h)
    before = client.get("/api/me/timeline?family=devops_cloud", headers=h).json()
    for skill in ("Docker", "Kubernetes", "AWS"):
        assert client.put("/api/me/progress", json={"skill": skill, "done": True, "family": "devops_cloud"},
                          headers=h).is_success
    after = client.get("/api/me/timeline?family=devops_cloud", headers=h).json()
    assert after["learned"] == 3 and after["now"] > before["now"]
    roles = {r["family"]: r for r in client.get(f"/api/resumes/{rid}/readiness", headers=h).json()["roles"]}
    assert roles["devops_cloud"]["score_with_progress"] > roles["devops_cloud"]["score"]
    steps = client.get(f"/api/resumes/{rid}/roadmap?family=devops_cloud", headers=h).json()["steps"]
    assert any(s["done"] for s in steps)
    # Un-mark one.
    client.put("/api/me/progress", json={"skill": "Docker", "done": False}, headers=h)
    assert len(client.get("/api/me/progress", headers=h).json()) == 2
    assert client.put("/api/me/progress", json={"skill": "Not a skill", "done": True}, headers=h).status_code == 400


def test_application_tracker(client):
    h = register(client)
    job_id = client.get("/api/jobs", params={"limit": 1}).json()[0]["id"]
    assert client.get("/api/me/applications").status_code == 401  # login needed
    assert client.get("/api/me/applications", headers=h).json()["items"] == []

    res = client.put(f"/api/me/applications/{job_id}", json={}, headers=h)
    assert res.status_code == 200 and res.json()["status"] == "saved"
    res = client.put(f"/api/me/applications/{job_id}", json={"status": "interview", "note": " HR call Monday "}, headers=h)
    assert res.json()["status"] == "interview" and res.json()["note"] == "HR call Monday"
    # status change keeps the note; one row per job
    res = client.put(f"/api/me/applications/{job_id}", json={"status": "offer"}, headers=h)
    assert res.json()["note"] == "HR call Monday"
    items = client.get("/api/me/applications", headers=h).json()["items"]
    assert len(items) == 1 and items[0]["job"]["id"] == job_id

    assert client.put(f"/api/me/applications/{job_id}", json={"status": "dreaming"}, headers=h).status_code == 400
    assert client.put("/api/me/applications/999999", json={}, headers=h).status_code == 404
    # another student cannot see it
    other = register(client, "bob@example.com")
    assert client.get("/api/me/applications", headers=other).json()["items"] == []
    assert client.delete(f"/api/me/applications/{job_id}", headers=other).status_code == 404
    assert client.delete(f"/api/me/applications/{job_id}", headers=h).status_code == 204
    assert client.get("/api/me/applications", headers=h).json()["items"] == []


def test_explain_falls_back_and_uses_llm(client, monkeypatch):
    from app import explain as ex
    from app.routes import insights
    rid = upload(client)
    job_id = client.get("/api/jobs", params={"limit": 1}).json()[0]["id"]
    insights._EXPLAIN_CACHE.clear()

    monkeypatch.setattr(ex, "llm_text", lambda *a, **k: None)  # model not running
    out = client.get(f"/api/resumes/{rid}/explain/{job_id}").json()
    assert out["source"] == "template" and "skills it asks for" in out["text"]

    seen = {}
    def fake_llm(m, url, model, timeout):
        seen["facts"] = m
        return "You fit this job."
    monkeypatch.setattr(ex, "llm_text", fake_llm)
    out = client.get(f"/api/resumes/{rid}/explain/{job_id}").json()
    assert out == {"text": "You fit this job.", "source": "llm", "model": "qwen2.5:3b"}
    assert seen["facts"]["job"]["id"] == job_id
    assert client.get(f"/api/resumes/{rid}/explain/999999").status_code == 404


def test_llm_text_returns_none_when_ollama_is_down():
    from app.explain import llm_text
    m = {"job": {"title": "t", "company": "c", "seniority": "entry", "family_name": "f"}, "skill_match": 50,
         "have": [], "implied": [], "missing": [], "level": {"note": "ok"}}
    assert llm_text(m, "http://127.0.0.1:9", "x", 0.5) is None


def test_study_plan_splits_into_weeks():
    from datetime import date

    from app.gaps.study_plan import build_plan, hours_for
    steps = [{"skill": "Python", "skill_id": "a", "more_jobs": 5, "resource": {"title": "T", "provider": "P", "type": "course"}},
             {"skill": "Git", "skill_id": "b", "more_jobs": 1, "done": True},
             {"skill": "Tableau", "skill_id": "c", "more_jobs": 3}]
    assert hours_for("Python") == 24 and hours_for("Git") == 6 and hours_for("Tableau") == 12
    plan = build_plan(steps, 10, start=date(2026, 12, 3))  # a Thursday
    assert plan["weeks"][0]["starts"] == "2026-11-30"      # plans start on Monday
    assert plan["skills"] == 2 and plan["done_skills"] == 1 and plan["total_hours"] == 36
    assert [w["hours"] for w in plan["weeks"]] == [10, 10, 10, 6]
    py = [i for w in plan["weeks"] for i in w["items"] if i["skill"] == "Python"]
    assert [i["part"] for i in py] == [1, 2, 3] and all(i["parts"] == 3 for i in py) and py[-1]["finishes"]
    assert "Work through" in py[0]["tasks"][0]
    assert all(i["skill"] != "Git" for w in plan["weeks"] for i in w["items"])  # done skills are skipped
    assert build_plan([], 6)["weeks"] == []


def test_plan_endpoint(client):
    rid = upload(client)
    fam = client.get(f"/api/resumes/{rid}/readiness").json()["roles"][0]["family"]
    out = client.get(f"/api/resumes/{rid}/plan", params={"family": fam, "hours": 8}).json()
    assert out["hours_per_week"] == 8 and out["family"] == fam
    assert all(w["hours"] <= 8 for w in out["weeks"])


def test_interview_bank_and_sets():
    from app.config import Settings
    from app.gaps.interview import build_set, load_bank, questions_for
    bank = load_bank(str(Settings().interview_path))
    sql = questions_for("SQL", bank)
    assert sql[0]["source"] == "bank" and "JOIN" in sql[0]["q"] and len(sql[0]["points"]) >= 2
    # aliases share the SQL questions; unknown skills get general questions
    assert questions_for("PostgreSQL", bank)[0]["q"] == sql[0]["q"]
    gen = questions_for("Snowflake", bank)
    assert gen[0]["source"] == "general" and "Snowflake" in gen[0]["q"]
    out = build_set(["SQL", "Python"], ["PostgreSQL", "Tableau"], bank)
    have, learn, hr = out["sections"]
    assert len(have["questions"]) == 4 and hr["kind"] == "hr" and len(hr["questions"]) >= 3
    assert all(q["skill"] != "PostgreSQL" for q in learn["questions"])  # same questions as SQL: asked once
    ids = [q["id"] for s in out["sections"] for q in s["questions"]]
    assert len(ids) == len(set(ids))


def test_interview_endpoint(client):
    rid = upload(client)
    fam = client.get(f"/api/resumes/{rid}/readiness").json()["roles"][0]["family"]
    out = client.get(f"/api/resumes/{rid}/interview", params={"family": fam}).json()
    assert [s["kind"] for s in out["sections"]] == ["have", "learn", "hr"]
    assert client.get(f"/api/resumes/{rid}/interview", params={"family": "nope"}).status_code in (400, 404, 422)


def test_skill_trends_equal_periods(tmp_path):
    from datetime import date, timedelta

    from app.db import Job, JobSkill
    from app.jobs.trends import skill_trends
    Session = make_session_factory(f"sqlite:///{tmp_path / 'tr.db'}")
    with Session() as s:
        for i in range(180):
            j = Job(source="t", source_id=str(i), title="Dev", family="web_development", seniority="entry",
                    text="x", posted_at=date(2026, 1, 1) + timedelta(days=i))
            s.add(j)
            s.flush()
            s.add(JobSkill(job_id=j.id, skill_id="react", label="React", count=1))
            if i >= 90:  # TypeScript only in the newer half
                s.add(JobSkill(job_id=j.id, skill_id="ts", label="TypeScript", count=1))
            if i % 2 == 0:
                s.add(JobSkill(job_id=j.id, skill_id="talk", label="Communication", count=1))
        s.add(Job(source="t", source_id="nodate", title="Dev", family="web_development", seniority="entry", text="x"))
        s.commit()
        out = skill_trends(s, lambda x: {"react": "React", "ts": "TypeScript"}.get(x, x),
                           lambda x: "soft" if x == "talk" else "tool")
        assert out["dated_jobs"] == 180 and [p["jobs"] for p in out["periods"]] == [60, 60, 60]
        rows = {r["skill"]: r for r in out["skills"]}
        assert "talk" not in rows  # soft skills are left out
        assert rows["TypeScript"]["shares"] == [0.0, 0.5, 1.0] and rows["TypeScript"]["change"] == 1.0
        assert rows["React"]["change"] == 0.0 and out["skills"][0]["skill"] == "TypeScript"
        few = skill_trends(s, str, lambda x: "tool", family="security")
        assert few["periods"] == [] and few["note"]


def test_trends_endpoint(client):
    out = client.get("/api/market/trends").json()
    assert "periods" in out and "skills" in out


def test_naukri_loader_and_replace_source(tmp_path, tax):
    import json as _json

    from sqlalchemy import select as _select

    from app.db import Job
    from app.jobs.ingest import load_naukri
    from app.ranking.store import replace_source
    desc = "Build and test web applications with our team. " * 8
    rows = [{"jobId": "1", "title": "Java Developer", "companyName": "Acme", "location": "Pune", "experience": "0-2 Yrs",
             "tagsAndSkills": "Java,SQL,Spring Boot", "jobDescription": desc + "<br>Good communication.", "createdDate": "2024-12-01 10:00:00",
             "jdURL": "https://example.com/1"},
            {"jobId": "1", "title": "Java Developer", "companyName": "Acme", "location": "Pune", "experience": "0-2 Yrs",
             "tagsAndSkills": "Java", "jobDescription": desc, "createdDate": "2024-12-01", "jdURL": ""},  # same id again
            {"jobId": "2", "title": "Senior Data Engineer", "companyName": "B", "location": "Remote", "experience": "6-10 Yrs",
             "tagsAndSkills": "Spark", "jobDescription": desc, "createdDate": "1970-01-01", "jdURL": ""},
            {"jobId": "3", "title": "Chef", "companyName": "C", "location": "Goa", "experience": "0-1 Yrs",
             "tagsAndSkills": "", "jobDescription": desc, "createdDate": "2024-01-01", "jdURL": ""}]
    f = tmp_path / "naukri_x.jsonl"
    f.write_text("\n".join(_json.dumps(r) for r in rows), encoding="utf-8")
    recs = load_naukri([f], target=10)
    by_id = {r.source_id: r for r in recs}
    assert set(by_id) == {"1", "2"}  # duplicate id and non-tech title dropped
    assert by_id["1"].seniority == "entry" and by_id["1"].min_years == 0 and by_id["1"].country == "IN"
    assert "Skills: Java, SQL, Spring Boot" in by_id["1"].text and "<br>" not in by_id["1"].text
    assert by_id["2"].seniority == "senior" and by_id["2"].posted_at is None and by_id["2"].remote is True

    Session = make_session_factory(f"sqlite:///{tmp_path / 'n.db'}")
    with Session() as s:
        s.add(Job(source="ats9", source_id="keep", title="Dev", family="software_engineering", seniority="mid", text="x"))
        s.commit()
        keep_id = s.scalar(_select(Job.id).where(Job.source_id == "keep"))
        replace_source(s, recs, tax, "naukri")
        replace_source(s, recs, tax, "naukri")  # running twice does not double the jobs
        assert s.scalar(_select(Job.id).where(Job.source_id == "keep")) == keep_id
        assert len(s.scalars(_select(Job).where(Job.source == "naukri")).all()) == 2


def test_anonymous_resume_needs_its_key(client):
    files = {"file": ("ravi.pdf", samples.two_column_pdf(), "application/pdf")}
    out = client.post("/api/resumes", files=files).json()
    rid, key = out["id"], out["access_key"]
    assert len(key) >= 24
    client.headers.pop("X-Resume-Key", None)
    assert client.get(f"/api/resumes/{rid}").status_code == 404           # guessing the id is not enough
    assert client.get(f"/api/resumes/{rid}/readiness").status_code == 404
    bad = {"X-Resume-Key": "x" * 32}
    assert client.get(f"/api/resumes/{rid}", headers=bad).status_code == 404
    good = {"X-Resume-Key": key}
    assert client.get(f"/api/resumes/{rid}", headers=good).status_code == 200
    assert client.get(f"/api/resumes/{rid}/readiness", headers=good).status_code == 200


def test_claim_needs_the_key(client):
    out = client.post("/api/resumes", files={"file": ("r.pdf", samples.two_column_pdf(), "application/pdf")}).json()
    client.headers.pop("X-Resume-Key", None)
    h = register(client, "claimer@example.com")
    assert client.post(f"/api/me/resumes/{out['id']}/claim", headers=h).status_code == 404
    ok = client.post(f"/api/me/resumes/{out['id']}/claim", headers={**h, "X-Resume-Key": out["access_key"]})
    assert ok.status_code == 200
    assert client.get(f"/api/resumes/{out['id']}", headers=h).json()["owned"] is True


def test_explanation_skips_repeated_skill_names():
    from app.explain import template_text
    m = {"job": {"title": "Analyst", "company": "", "seniority": "entry", "family_name": "Data"}, "skill_match": 40,
         "good_match": False, "have": ["SQL"], "implied": [], "missing": ["SAP Business Intelligence", "Tableau", "SAP"],
         "level": {"note": "Your level matches this job."}}
    t = template_text(m)
    assert "followed by Tableau." in t and ", SAP." not in t


def test_explain_leaves_soft_skills_out(client, monkeypatch):
    from app import explain as ex
    from app.routes import insights
    rid = upload(client)
    job_id = client.get("/api/jobs", params={"limit": 1}).json()[0]["id"]
    insights._EXPLAIN_CACHE.clear()
    seen = {}
    monkeypatch.setattr(ex, "llm_text", lambda m, *a: seen.setdefault("m", m) and None)
    client.get(f"/api/resumes/{rid}/explain/{job_id}")
    planner = client.app.state.planner
    soft = {s.name for s in planner.tax.skills.values() if s.type == "soft"}
    assert not soft & set(seen["m"]["missing"])


def test_team_password_protects_team_tools(tmp_path, taxonomy_path, tax):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 't.db'}", upload_dir=tmp_path / "up",
                        taxonomy_path=taxonomy_path, index_dir=tmp_path / "index",
                        secret_file=tmp_path / "secret", team_password="team-secret-1")
    Session = make_session_factory(settings.database_url)
    with Session() as s:
        save_jobs(s, _records(), tax)
        build_indexes(s, settings.index_dir, FakeEncoder())
    with TestClient(create_app(settings, encoder=FakeEncoder(), reranker=None)) as c:
        assert c.get("/api/eval/check").status_code == 401
        assert c.get("/api/eval/profiles").status_code == 401
        assert c.get("/api/feedback/export").status_code == 401
        team = {"X-Team-Key": "team-secret-1"}
        assert c.get("/api/eval/check", headers=team).json() == {"ok": True, "protected": True}
        assert c.get("/api/eval/check", headers={"X-Team-Key": "wrong"}).status_code == 401
        rid = upload(c)
        job_id = c.get("/api/jobs", params={"limit": 1}).json()[0]["id"]
        assert c.post(f"/api/eval/profiles/{rid}", headers=team).status_code == 201
        c.headers.pop("X-Resume-Key", None)  # another grader: no resume key, only the team password
        grade = {"resume_id": rid, "job_id": job_id, "kind": "grade", "value": 2, "grader": "Asha"}
        assert c.post("/api/feedback", json=grade).status_code == 401
        assert c.post("/api/feedback", json=grade, headers=team).status_code == 200
        assert c.get(f"/api/resumes/{rid}/feedback", params={"grader": "Asha"}, headers=team).json()[str(job_id)]["grade"] == 2
        assert c.get(f"/api/eval/profiles/{rid}/pool", params={"grader": "Asha"}, headers=team).status_code == 200
        assert c.get("/api/feedback/export", headers=team).status_code == 200
        # thumbs from students do not need the team password
        assert c.get(f"/api/resumes/{rid}").status_code == 404  # but the resume itself stays private


def test_salary_text_formats():
    from app.jobs.ingest import naukri_salary, salary_text
    assert salary_text(150000, 300000, "USD", "YEAR") == "$150k–300k / year"
    assert salary_text(15.9, 20.55, "USD", "hour") == "$15.9–20.55 / hour"
    assert salary_text(None, None, "USD", "year") == "" and salary_text("", "nan", "", "") == ""
    assert salary_text(90000, None, "CAD", "year") == "CA$90k / year"
    assert naukri_salary("10-20 Lacs PA") == "₹10–20 LPA"
    assert naukri_salary("Unpaid") == "Unpaid" and naukri_salary("Not disclosed") == ""


def test_old_posts_flag_and_filter(client):
    rid = upload(client)
    out = client.get(f"/api/resumes/{rid}/recommendations", params={"k": 50, "rerank": False}).json()["results"]
    assert all("salary" in r and "old" in r for r in out)
    kept = client.get(f"/api/resumes/{rid}/recommendations", params={"k": 50, "rerank": False, "hide_old": True}).json()["results"]
    assert not any(r["old"] for r in kept)


def test_rate_limits():
    from types import SimpleNamespace

    from app.ratelimit import RateLimiter, client_ip, group_of
    rl = RateLimiter()
    assert all(rl.check("1.1.1.1", "POST", "/api/auth/login") is None for _ in range(10))
    wait = rl.check("1.1.1.1", "POST", "/api/auth/login")
    assert wait is not None and wait > 0                      # 11th login in a minute is refused
    assert rl.check("2.2.2.2", "POST", "/api/auth/login") is None  # another person is fine
    assert group_of("GET", "/api/resumes/5/explain/9")[0] == "explain"
    assert group_of("GET", "/api/resumes/5/readiness")[0] == "api"
    assert group_of("GET", "/") is None                       # the web app itself is not limited
    assert RateLimiter(enabled=False).check("x", "POST", "/api/auth/login") is None
    assert all(rl.check("127.0.0.1", "POST", "/api/auth/login") is None for _ in range(50))  # on this laptop
    # the tunnel's header is trusted only from this machine
    req = lambda host, h: SimpleNamespace(client=SimpleNamespace(host=host), headers=h)  # noqa: E731
    assert client_ip(req("127.0.0.1", {"cf-connecting-ip": "9.9.9.9"})) == "9.9.9.9"
    assert client_ip(req("5.5.5.5", {"cf-connecting-ip": "9.9.9.9"})) == "5.5.5.5"


def test_rate_limit_returns_429(client):
    for _ in range(10):
        client.post("/api/auth/login", json={"email": "x@example.com", "password": "nope"})
    res = client.post("/api/auth/login", json={"email": "x@example.com", "password": "nope"})
    assert res.status_code == 429 and int(res.headers["Retry-After"]) > 0


def test_delete_resume_and_account(client):
    from pathlib import Path
    h = register(client, "del@example.com")
    rid = upload(client, h)
    job_id = client.get("/api/jobs", params={"limit": 1}).json()[0]["id"]
    client.put(f"/api/me/applications/{job_id}", json={}, headers=h)
    client.put("/api/me/progress", json={"skill": "SQL", "done": True, "family": "data_analysis"}, headers=h)
    assert client.delete(f"/api/resumes/{rid}").status_code == 404              # not the owner
    assert client.request("DELETE", "/api/auth/me", headers=h, json={"password": "wrong"}).status_code == 401
    rid2 = upload(client, h)
    stored = Path(client.app.state.settings.upload_dir)
    files_before = len(list(stored.glob("*")))
    assert client.delete(f"/api/resumes/{rid}", headers=h).status_code == 204
    assert client.get(f"/api/resumes/{rid}", headers=h).status_code == 404
    assert len(list(stored.glob("*"))) == files_before - 1                     # the file is gone too
    out = client.request("DELETE", "/api/auth/me", headers=h, json={"password": "secret-pass-1"}).json()
    assert out == {"ok": True, "resumes_deleted": 1}
    assert client.get("/api/auth/me", headers=h).status_code == 401
    assert client.post("/api/auth/login", json={"email": "del@example.com", "password": "secret-pass-1"}).status_code == 401
    assert client.get(f"/api/resumes/{rid2}", headers=h).status_code == 404


def test_anonymous_resume_deleted_with_key(client):
    rid = upload(client)  # helper keeps the key on the client
    assert client.delete(f"/api/resumes/{rid}").status_code == 204
    assert client.get(f"/api/resumes/{rid}").status_code == 404
