import math

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import make_session_factory
from app.evaluation import metrics as M
from app.evaluation.report import ranking_report, skill_report, to_markdown
from app.main import create_app
from app.ranking.store import build_indexes, load_recommender, save_jobs

from . import samples
from .test_jobs_ranking import FakeEncoder, FakeReranker, _records


# --- metrics -----------------------------------------------------------------------

def test_ranking_metrics():
    grades = {1: 3, 2: 0, 3: 2, 4: 1}
    ranked = [2, 1, 3]
    assert M.precision_at(ranked, grades, 5) == 2 / 5
    assert M.recall_at(ranked, grades, 10) == 1.0
    assert M.mrr(ranked, grades) == 0.5
    ideal = M.dcg([3, 2, 1])
    got = (0) + (2**3 - 1) / math.log2(3) + (2**2 - 1) / math.log2(4)
    assert M.ndcg_at(ranked, grades, 10) == pytest.approx(got / ideal)
    assert M.ndcg_at([1, 3, 4], grades, 10) == pytest.approx(1.0)
    assert M.ndcg_at([5], {5: 0}, 10) is None
    assert M.top1_hit([1], grades) and not M.top1_hit([2], grades)


def test_mcnemar_matches_paper_example():
    # 8 profiles fixed, 1 broken -> exact two-sided p = 20/512 = 0.039
    a = [False] * 8 + [True] + [True] * 5
    b = [True] * 8 + [False] + [True] * 5
    r = M.mcnemar_exact(a, b)
    assert (r["fixes"], r["breaks"]) == (8, 1)
    assert r["p"] == pytest.approx(20 / 512)


def test_bootstrap_and_kappa_and_grades():
    better = M.paired_bootstrap([0.5] * 20, [0.6] * 20, n=2000)
    assert better["delta"] == pytest.approx(0.1) and better["p"] < 0.01
    same = M.paired_bootstrap([0.5, 0.6, 0.4, 0.5], [0.6, 0.5, 0.5, 0.4], n=2000)
    assert same["p"] > 0.3
    assert M.cohen_kappa([1, 2, 3, 0], [1, 2, 3, 0]) == 1.0
    assert M.cohen_kappa([1, 1, 0, 0], [0, 0, 1, 1]) < 0
    assert M.combine_grades([3, 2]) == 2 and M.combine_grades([0, 3, 2]) == 2
    assert M.prf(8, 2, 2)["f1"] == pytest.approx(0.8)
    lo, hi = M.wilson(36, 45)
    assert lo < 0.8 < hi


# --- tools end to end ---------------------------------------------------------------

@pytest.fixture
def env(tmp_path, taxonomy_path, tax):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 't.db'}", upload_dir=tmp_path / "up",
                        taxonomy_path=taxonomy_path, index_dir=tmp_path / "index", secret_file=tmp_path / "s")
    Session = make_session_factory(settings.database_url)
    with Session() as s:
        save_jobs(s, _records(), tax)
        build_indexes(s, settings.index_dir, FakeEncoder())
    with TestClient(create_app(settings, encoder=FakeEncoder(), reranker=FakeReranker())) as c:
        yield c, Session, settings


def test_eval_flow(env):
    client, Session, settings = env
    rid = samples.remember_key(client, client.post("/api/resumes", files={"file": ("r.pdf", samples.two_column_pdf(), "application/pdf")}))["id"]
    res = client.post(f"/api/eval/profiles/{rid}")
    assert res.status_code == 201, res.text
    assert res.json()["family"] == "data_analysis"
    assert client.post(f"/api/eval/profiles/{rid}").status_code == 409

    pool = client.get(f"/api/eval/profiles/{rid}/pool?grader=Devang").json()
    assert 1 <= len(pool["jobs"]) <= 60
    assert "score" not in pool["jobs"][0] and pool["jobs"][0]["grade"] is None

    # Two graders grade every job; data jobs are relevant.
    for job in pool["jobs"]:
        g = 3 if "Data" in job["title"] else 0
        for grader in ("Devang", "Rajveer"):
            client.post("/api/feedback", json={"resume_id": rid, "job_id": job["job_id"], "kind": "grade",
                                               "value": g, "grader": grader})
    listing = client.get("/api/eval/profiles?grader=Devang").json()
    assert listing[0]["graded"] == len(pool["jobs"])

    # Skill labels.
    skills = client.get(f"/api/eval/profiles/{rid}/skills?annotator=Devang").json()
    first, second = skills["extracted"][0], skills["extracted"][1]
    assert client.put("/api/eval/skill-labels", json={"resume_id": rid, "annotator": "Devang", "skill": first["skill_id"],
                                                      "verdict": "correct"}).is_success
    assert client.put("/api/eval/skill-labels", json={"resume_id": rid, "annotator": "Devang", "skill": second["skill_id"],
                                                      "verdict": "wrong"}).is_success
    assert client.put("/api/eval/skill-labels", json={"resume_id": rid, "annotator": "Devang", "skill": "Docker",
                                                      "verdict": "missed"}).is_success
    assert client.put("/api/eval/skill-labels", json={"resume_id": rid, "annotator": "Devang", "skill": "Docker",
                                                      "verdict": "correct"}).status_code == 400
    assert client.put("/api/eval/skill-labels", json={"resume_id": rid, "annotator": "Devang", "skill": "Klingon",
                                                      "verdict": "missed"}).status_code == 400
    after = client.get(f"/api/eval/profiles/{rid}/skills?annotator=Devang").json()
    assert [m["label"] for m in after["missed"]] == ["Docker"]

    assert [s["name"] for s in client.get("/api/skills/search?q=kube").json()][:1] == ["Kubernetes"]

    # Report.
    with Session() as s:
        rec = load_recommender(s, settings.index_dir, FakeEncoder(), FakeReranker())
        r = ranking_report(s, rec)
        sk = skill_report(s)
    assert r["profiles"] == 1
    assert {row["config"] for row in r["table"]} == {"keywords", "bm25", "minilm", "hybrid", "hybrid_skills", "rerank", "final"}
    assert r["grades"]["agreement"][0]["kappa"] == 1.0
    assert all(0 <= row["ndcg10"] <= 1 for row in r["table"])
    assert sk["overall"]["tp"] == 1 and sk["overall"]["fp"] == 1 and sk["overall"]["fn"] == 1
    md = to_markdown(r, sk, {"verified_links": 67, "unique_links": 68})
    assert "| Hybrid + skills |" in md and "F1" in md


def test_owned_resume_cannot_be_eval_profile(env):
    client, _, _ = env
    token = client.post("/api/auth/register", json={"email": "a@b.co", "name": "A", "password": "longpass1"}).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    rid = client.post("/api/resumes", files={"file": ("r.pdf", samples.two_column_pdf(), "application/pdf")}, headers=h).json()["id"]
    assert client.post(f"/api/eval/profiles/{rid}").status_code == 404  # private: not even visible
