"""Shared test fixtures.

Tests build a small skill list from fake O*NET rows plus the real aliases.yaml,
so they run without downloading the full O*NET database.
"""

from pathlib import Path

import pytest
import yaml

from app.config import PROJECT_ROOT
from app.skills.build import build_taxonomy

ALIASES = PROJECT_ROOT / "data" / "taxonomy" / "aliases.yaml"

# (name, hot technology?)
FAKE_TOOLS = [
    ("Python", True), ("Microsoft Excel", True), ("Structured query language SQL", True), ("R", True),
    ("C", True), ("C++", True), ("Go", True), ("Oracle Designer", False),
    ("Flow Analysis Software Toolkit FAST", False), ("Amazon Web Services AWS software", True),
    ("Amazon Web Services AWS SageMaker", True), ("Kubernetes", True), ("Microsoft Power BI", True),
    ("Database software", False), ("Budgeting software", False), ("Jupyter software", False),
    ("Computerized numerical control CNC machine software", False), ("Apache Spark", True),
    ("GitHub", True), ("Git", True), ("Docker", True), ("pandas", True), ("NumPy", True), ("Tableau", True),
    ("SAP software", True), ("LinkedIn", False), ("Microsoft Azure software", True),
]

FAKE_GENERAL = ["Critical Thinking", "Writing", "Science", "Complex Problem Solving",
                "Judgment and Decision Making"]


def _write_fake_onet(folder: Path) -> None:
    custom = yaml.safe_load(ALIASES.read_text())
    custom_labels = {c["label"].lower() for c in custom.get("custom_skills", [])}
    tools = dict(FAKE_TOOLS)
    general_names = set(FAKE_GENERAL)
    # Every alias target in aliases.yaml must exist, so add the missing ones.
    for target in custom.get("aliases", {}).values():
        if target.lower() in custom_labels or target in tools or target in general_names:
            continue
        if target in ("Complex Problem Solving", "Judgment and Decision Making", "Critical Thinking"):
            continue
        tools[target] = True

    rows = ["O*NET-SOC Code\tWorkplace Example\tElement ID\tElement Name\tHot Technology\tIn Demand"]
    for name, hot in tools.items():
        rows.append(f"15-1252.00\t{name}\t2.E.0\tFake category\t{'Y' if hot else 'N'}\tN")
    (folder / "Software Skills.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")

    header = "O*NET-SOC Code\tElement ID\tElement Name\tScale ID\tData Value"
    lines = [header] + [f"15-1252.00\t2.A.0\t{n}\tIM\t4.0" for n in FAKE_GENERAL]
    (folder / "Essential Skills.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.fixture(scope="session")
def taxonomy_path(tmp_path_factory) -> Path:
    folder = tmp_path_factory.mktemp("onet")
    _write_fake_onet(folder)
    tax = build_taxonomy(folder, ALIASES)
    path = folder / "skills.json"
    tax.save(path)
    return path


@pytest.fixture(scope="session")
def tax(taxonomy_path):
    from app.skills.taxonomy import Taxonomy

    return Taxonomy.load(taxonomy_path)
