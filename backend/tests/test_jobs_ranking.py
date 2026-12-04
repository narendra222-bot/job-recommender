import hashlib
from datetime import date

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import make_session_factory
from app.jobs.clean import clean_text
from app.jobs.families import family_of, job_level, required_years
from app.jobs.ingest import JobRecord, dedupe
from app.main import create_app
from app.ranking.recommender import seniority_match, skill_overlap
from app.ranking.store import build_indexes, save_jobs
from app.search.dense import normalize
from app.skills.tokenize import tokenize

from . import samples


class FakeEncoder:
    """Bag-of-words hashing, so tests do not need to download the real model."""

    dim = 128

    def encode(self, texts):
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for i, t in enumerate(texts):
            for tok in tokenize(t):
                out[i, int(hashlib.md5(tok.norm.encode()).hexdigest(), 16) % self.dim] += 1
        return normalize(out + 1e-6)


class FakeReranker:
    """Counts shared words between the resume and the job."""

    def score(self, query, docs):
        q = {t.norm for t in tokenize(query)}
        return [len(q & {t.norm for t in tokenize(d)}) / 10 - 1 for d in docs]


# --- job helpers ---------------------------------------------------------------

def test_family_of():
    assert family_of("Junior Data Analyst") == "data_analysis"
    assert family_of("Senior Data Engineer") == "data_engineering"
    assert family_of("QA Automation Engineer") == "qa_testing"
    assert family_of("Frontend Developer (React)") == "web_development"
    assert family_of("Backend Software Engineer") == "software_engineering"
    assert family_of("Machine Learning Engineer") == "data_science_ml"
    assert family_of("Nurse Practitioner") is None


def test_job_level():
    assert job_level("Data Analyst Intern", "")[0] == "entry"
    assert job_level("Senior Backend Engineer", "")[0] == "senior"
    assert job_level("Data Analyst", "Requires 5+ years of experience with SQL.") == ("senior", 5)
    assert job_level("Data Analyst", "2-4 years of relevant experience") == ("mid", 2)
    assert job_level("Data Analyst", "Great team.")[0] == "mid"
    assert required_years("We have been around for 30 years.") is None


def test_clean_text_drops_boilerplate():
    text = "Build dashboards in Power BI. We are an equal opportunity employer.\nRegardless of race or age, apply."
    assert clean_text(text) == "Build dashboards in Power BI."


def test_skill_overlap_and_seniority():
    idf = {"python": 1.0, "kubernetes": 3.0}
    assert skill_overlap({"python"}, {"python"}, idf) == 1.0
    # A rare shared skill counts more than a common one.
    assert skill_overlap({"kubernetes"}, {"kubernetes", "python"}, idf) > skill_overlap(
        {"python"}, {"kubernetes", "python"}, idf)
    assert seniority_match("entry", "entry") == 1.0
    assert seniority_match("entry", "mid") == 0.5
    assert seniority_match("entry", "senior") == 0.0


def test_dedupe():
    r = JobRecord("a", "1", "Data Analyst", "X", "", "US", None, "", None, "", "text " * 200, "data_analysis",
                  "mid", None)
    assert len(dedupe([r, JobRecord(**{**r.__dict__, "source": "b", "source_id": "2"})])) == 1


# --- end to end: jobs -> indexes -> recommendations ----------------------------

FILLER = " ".join(["You will work with the team on daily tasks and help customers."] * 15)

JOBS = [
    ("Junior Data Analyst", "data_analysis", "entry",
     "Build reports with SQL, Excel and Power BI. Clean data with Python and pandas."),
    ("Data Analyst Intern", "data_analysis", "entry", "Use Excel, SQL and Tableau to make dashboards."),
    ("Senior Data Analyst", "data_analysis", "senior", "Lead analytics with SQL, Python and Power BI. 7+ years of experience."),
    ("Frontend Developer", "web_development", "mid", "Build pages with React, JavaScript, HTML and CSS."),
    ("DevOps Engineer", "devops_cloud", "mid", "Run Kubernetes, Docker and AWS with Terraform and CI/CD."),
    ("QA Engineer", "qa_testing", "mid", "Write Selenium tests in Java and do manual testing."),
]


def _records():
    out = []
    for i, (title, fam, level, body) in enumerate(JOBS):
        out.append(JobRecord("test", str(i), title, "DemoCo", "Hyderabad", "IN", i % 2 == 0, "FULL_TIME",
                             date(2026, 9, 20 - i), "", f"{body}\n{FILLER}", fam, level, None))
    return out


@pytest.fixture
def client(tmp_path, taxonomy_path, tax):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 't.db'}", upload_dir=tmp_path / "up",
                        taxonomy_path=taxonomy_path, index_dir=tmp_path / "index")
    Session = make_session_factory(settings.database_url)
    with Session() as s:
        save_jobs(s, _records(), tax)
        build_indexes(s, settings.index_dir, FakeEncoder())
    with TestClient(create_app(settings, encoder=FakeEncoder(), reranker=FakeReranker())) as c:
        yield c


def test_recommendations_for_data_resume(client):
    rid = samples.remember_key(client, client.post("/api/resumes", files={"file": ("r.pdf", samples.two_column_pdf(), "application/pdf")}))["id"]
    body = client.get(f"/api/resumes/{rid}/recommendations?k=3").json()
    assert body["your_level"] == "entry"
    top = body["results"][0]
    assert top["family"] == "data_analysis"
    assert top["seniority"] == "entry"
    assert "SQL" in top["matched_skills"]
    assert set(top["parts"]) == {"semantic", "skills", "seniority", "recency", "cross_encoder"}
    plain = client.get(f"/api/resumes/{rid}/recommendations?k=3&rerank=false").json()["results"]
    assert "cross_encoder" not in plain[0]["parts"]
    scores = [r["score"] for r in body["results"]]
    assert scores == sorted(scores, reverse=True)


def test_recommendation_filters(client):
    rid = samples.remember_key(client, client.post("/api/resumes", files={"file": ("r.pdf", samples.two_column_pdf(), "application/pdf")}))["id"]
    res = client.get(f"/api/resumes/{rid}/recommendations?family=devops_cloud").json()["results"]
    assert res and all(r["family"] == "devops_cloud" for r in res)
    res = client.get(f"/api/resumes/{rid}/recommendations?remote_only=true").json()["results"]
    assert res and all(r["remote"] is True for r in res)
    assert client.get(f"/api/resumes/{rid}/recommendations?family=cooking").status_code == 400


def test_jobs_endpoints(client):
    fams = {f["id"]: f["jobs"] for f in client.get("/api/families").json()}
    assert fams["data_analysis"] == 3
    jobs = client.get("/api/jobs?family=qa_testing").json()
    assert [j["title"] for j in jobs] == ["QA Engineer"]
    detail = client.get(f"/api/jobs/{jobs[0]['id']}").json()
    # The small test skill list has no Selenium; "manual testing" maps to Software Testing.
    assert "Software Testing" in detail["skills"]


def test_recommendations_without_indexes(tmp_path, taxonomy_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 't.db'}", upload_dir=tmp_path / "up",
                        taxonomy_path=taxonomy_path, index_dir=tmp_path / "missing")
    with TestClient(create_app(settings, encoder=FakeEncoder(), reranker=None)) as c:
        rid = samples.remember_key(c, c.post("/api/resumes", files={"file": ("r.txt", samples.plain_text(), "text/plain")}))["id"]
        assert c.get(f"/api/resumes/{rid}/recommendations").status_code == 503


def test_diversify_drops_repeats_and_caps_companies():
    from datetime import date

    from app.ranking.recommender import JobMeta, diversify
    def job(i, title, company):
        return JobMeta(id=i, title=title, company=company, location="", country="", remote=None, family="web_development",
                       seniority="entry", min_years=None, posted_at=date(2026, 1, 1), url="")
    rows = [(0.9, job(1, "MERN Developer", "Acme"), {}, []), (0.89, job(2, "Developer, MERN", "acme "), {}, []),
            (0.8, job(3, "React Developer", "Acme"), {}, []), (0.7, job(4, "Node Developer", "Acme"), {}, []),
            (0.6, job(5, "Web Developer", "Beta"), {}, [])]
    out = [r[1].id for r in diversify(rows, k=3)]
    assert out[:3] == [1, 3, 5]      # repeat of job 1 dropped; Acme's 3rd job moved below the top 3
    assert 2 not in out and out[3:] == [4]


def test_freshness_moves_old_posts_down():
    from datetime import date

    from app.ranking.recommender import JobMeta, Recommender
    r = Recommender.__new__(Recommender)
    r.ref_date = date(2026, 11, 1)
    mk = lambda d: JobMeta(id=1, title="t", company="c", location="", country="", remote=None, family="f",  # noqa: E731
                           seniority="entry", min_years=None, posted_at=d, url="")
    assert r.freshness(mk(date(2026, 6, 1))) == 1.0
    assert r.freshness(mk(date(2025, 6, 1))) == 0.92
    assert r.freshness(mk(date(2023, 6, 1))) == 0.85
    assert r.freshness(mk(None)) == 1.0


def test_non_english_posts_are_spotted():
    from app.jobs.clean import looks_non_english
    fr = "Nous recherchons un développeur pour notre équipe. Vous serez en charge de la plateforme et des outils avec les équipes du produit dans une entreprise."
    en = "We are looking for a developer to join our team. You will build the platform and the tools with the product team in a growing company."
    assert looks_non_english(fr) and not looks_non_english(en)
    assert not looks_non_english("Java, SQL, Spring Boot")  # short skill lists stay


def test_recommendations_are_cached(client):
    rid = samples.remember_key(client, client.post("/api/resumes", files={"file": ("r.pdf", samples.two_column_pdf(), "application/pdf")}))["id"]
    first = client.get(f"/api/resumes/{rid}/recommendations", params={"k": 5}).json()
    again = client.get(f"/api/resumes/{rid}/recommendations", params={"k": 5}).json()
    other = client.get(f"/api/resumes/{rid}/recommendations", params={"k": 5, "remote_only": True}).json()
    assert "cached" not in first and again.get("cached") is True and "cached" not in other
    assert again["results"] == first["results"]


def test_numpy_search_matches_faiss():
    import numpy as np

    from app.search.dense import DenseIndex, faiss
    rng = np.random.default_rng(0)
    vecs = rng.normal(size=(500, 16)).astype("float32")
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    ids = np.arange(1000, 1500)
    q = vecs[7] * 0.9 + vecs[3] * 0.1
    plain = DenseIndex(None, ids, vecs).search(q, 20)
    assert plain[0][0] == 1007 and len(plain) == 20
    assert all(a[1] >= b[1] for a, b in zip(plain, plain[1:]))
    if faiss is not None:
        index = faiss.IndexFlatIP(16)
        index.add(vecs)
        with_faiss = DenseIndex(index, ids, vecs).search(q, 20)
        assert [j for j, _ in with_faiss] == [j for j, _ in plain]
