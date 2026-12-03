import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

from . import samples


@pytest.fixture
def client(tmp_path, taxonomy_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        upload_dir=tmp_path / "uploads",
        taxonomy_path=taxonomy_path,
    )
    with TestClient(create_app(settings)) as c:
        yield c


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["skills_in_taxonomy"] > 50


def test_extract_endpoint(client):
    res = client.post("/api/skills/extract", json={"text": "Python, R, K8s\nMachine Learning"})
    assert res.status_code == 200
    found = {s["label"]: s for s in res.json()}
    assert {"Python", "R", "Kubernetes", "Machine Learning"} <= set(found)
    assert found["Kubernetes"]["matched"] == ["K8s"]


def test_upload_and_fetch_resume(client):
    files = {"file": ("ravi.pdf", samples.two_column_pdf(), "application/pdf")}
    res = client.post("/api/resumes", files=files)
    assert res.status_code == 201, res.text
    body = samples.remember_key(client, res)
    assert body["columns_per_page"] == [2]
    names = [s["name"] for s in body["sections"]]
    assert {"skills", "education", "experience", "projects"} <= set(names)
    skills = {s["label"] for s in body["skills"]}
    assert {"Python", "SQL", "pandas", "Microsoft Excel", "Microsoft Power BI"} <= skills
    # Email/GitHub link in the header is not counted as the GitHub skill.
    assert "GitHub" not in skills

    again = client.get(f"/api/resumes/{body['id']}").json()
    assert again == body

    debug = client.get(f"/api/resumes/{body['id']}/debug").json()
    assert debug["pages"][0]["columns"] == 2
    assert all("bbox" in line for line in debug["lines"])


def test_rejects_unsupported_file(client):
    res = client.post("/api/resumes", files={"file": ("anim.gif", b"GIF89a", "image/gif")})
    assert res.status_code == 400
    # a "photo" that is not really an image cannot be read
    res = client.post("/api/resumes", files={"file": ("photo.png", b"123", "image/png")})
    assert res.status_code == 422


def test_rejects_broken_pdf(client):
    res = client.post("/api/resumes", files={"file": ("bad.pdf", b"not a pdf", "application/pdf")})
    assert res.status_code == 422


def test_missing_resume_is_404(client):
    assert client.get("/api/resumes/999").status_code == 404
