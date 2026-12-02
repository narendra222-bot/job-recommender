import json

import pytest

from app.gaps.catalogue import Catalogue, site
from app.gaps.planner import FamilyDemand, Planner, PrereqGraph
from app.skills.build import display_name


def sid(tax, name):
    s = tax.lookup(name)
    assert s, name
    return s


def test_display_names():
    assert display_name("Structured query language SQL") == "SQL"
    assert display_name("Amazon Web Services AWS software") == "AWS"
    assert display_name("Oracle Java") == "Java"
    assert display_name("Google Cloud software") == "Google Cloud"
    assert display_name("Microsoft Excel") == "Microsoft Excel"


def test_site():
    assert site("docs.python.org") == "python.org"
    assert site("labex.io") != site("linuxjourney.com")


@pytest.fixture
def planner(tmp_path, tax):
    prereq = tmp_path / "pre.yaml"
    prereq.write_text("Docker: [Kubernetes]\nGit: [CI/CD]\nStatistics: [Machine Learning]\n")
    resources = tmp_path / "res.yaml"
    resources.write_text(
        "resources:\n"
        "  - {skill: Docker, title: Docker docs, provider: Docker, type: docs, url: 'https://docs.docker.com/x'}\n"
        "  - {skill: Kubernetes, title: K8s basics, provider: k8s, type: docs, url: 'https://kubernetes.io/x'}\n"
        "  - {skill: Git, title: Fake broken link, provider: x, type: docs, url: 'https://broken.example/x'}\n"
        "  - {skill: Not A Real Skill, title: x, provider: x, type: docs, url: 'https://x.example'}\n"
    )
    checks = tmp_path / "checks.json"
    checks.write_text(json.dumps({"https://docs.docker.com/x": {"ok": True}, "https://kubernetes.io/x": {"ok": True},
                                  "https://broken.example/x": {"ok": False}}))
    names = ["Kubernetes", "Docker", "CI/CD", "Git", "Python", "Communication", "Artificial Intelligence"]
    counts = [60, 5, 40, 10, 80, 70, 90]
    ids = [sid(tax, n) for n in names]
    demand = {"devops_cloud": FamilyDemand(
        jobs=100,
        counts=dict(zip(ids, counts)),
        labels={i: tax.skills[i].name for i in ids},
        types={i: tax.skills[i].type for i in ids},
    )}
    return Planner(demand, PrereqGraph.load(prereq, tax), Catalogue.load(resources, checks, tax), tax)


def test_catalogue_only_shows_checked_links(planner, tax):
    cat = planner.catalogue
    assert [r.title for r in cat.for_skill(sid(tax, "Docker"))] == ["Docker docs"]
    assert cat.for_skill(sid(tax, "Git")) == []  # link failed the check
    assert cat.problems == ["unknown skill in catalogue: Not A Real Skill"]


def test_gaps(planner, tax):
    g = planner.gaps({sid(tax, "Python")}, "devops_cloud")
    names = [x.label for x in g["gaps"]]
    assert names[0] == "Kubernetes"
    assert "Python" in [h["skill"] for h in g["have"]]
    assert "Communication" in [s["skill"] for s in g["soft_skills"]]
    assert "Artificial Intelligence" not in names  # too broad to be a learning step


def test_roadmap_puts_prerequisites_first(planner, tax):
    r = planner.roadmap({sid(tax, "Python")}, "devops_cloud", max_steps=4)
    order = [s["skill"] for s in r["steps"]]
    assert len(order) <= 4
    assert order.index("Docker") < order.index("Kubernetes")
    assert order.index("Git") < order.index("CI/CD")
    k8s = next(s for s in r["steps"] if s["skill"] == "Kubernetes")
    assert k8s["resource"]["url"] == "https://kubernetes.io/x"
    git = next(s for s in r["steps"] if s["skill"] == "Git")
    assert git["resource"] is None and "No checked resource" in git["resource_note"]


def test_known_skills_imply_basics(planner, tax):
    # Someone who knows Kubernetes surely knows Docker.
    r = planner.roadmap({sid(tax, "Kubernetes")}, "devops_cloud", max_steps=5)
    assert "Docker" not in [s["skill"] for s in r["steps"]]
    assert any(h["skill"] == "Docker" and h["implied"] for h in r["have"])


def test_step_limit_counts_added_prerequisites(planner, tax):
    r = planner.roadmap({sid(tax, "Python")}, "devops_cloud", max_steps=2)
    order = [s["skill"] for s in r["steps"]]
    # Kubernetes is the top gap and needs Docker, so those two fill the 2 steps.
    assert order == ["Docker", "Kubernetes"]
