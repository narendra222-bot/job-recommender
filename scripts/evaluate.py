"""Compute the evaluation numbers for the paper.

Reads grades (Grader mode) and skill labels from the database, runs every
ranking setup on each evaluation profile, and writes:
    data/eval/report.md    tables ready for the paper
    data/eval/report.json  all numbers

    uv run python scripts/evaluate.py             # all setups (rerank loads the cross-encoder)
    uv run python scripts/evaluate.py --no-rerank # faster, skips the cross-encoder setup
"""

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.db import make_session_factory  # noqa: E402
from app.evaluation.rankers import CONFIGS  # noqa: E402
from app.evaluation.report import ranking_report, skill_report, to_markdown  # noqa: E402
from app.gaps.catalogue import Catalogue  # noqa: E402
from app.ranking.rerank import default_reranker  # noqa: E402
from app.ranking.store import load_recommender  # noqa: E402
from app.search.dense import default_encoder  # noqa: E402
from app.skills.taxonomy import load_taxonomy  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--no-rerank", action="store_true", help="skip the cross-encoder setup")
parser.add_argument("--out", default=str(ROOT / "data" / "eval"))
args = parser.parse_args()

configs = [c for c in CONFIGS if not (args.no_rerank and c in ("rerank", "final"))]
Session = make_session_factory(settings.database_url)
t = time.time()
with Session() as s:
    rec = load_recommender(s, settings.index_dir, default_encoder(str(settings.model_dir)),
                           None if args.no_rerank else default_reranker(str(settings.model_dir)))
    if rec is None:
        sys.exit("Indexes or jobs missing. Run scripts/build_jobs.py first.")
    ranking = ranking_report(s, rec, configs)
    skills = skill_report(s)

tax = load_taxonomy(str(settings.taxonomy_path))
catalogue = Catalogue.load(settings.catalogue_path, settings.link_checks_path, tax).stats() if tax else None

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
(out / "report.json").write_text(json.dumps({"ranking": ranking, "skills": skills, "catalogue": catalogue}, indent=1))
md = to_markdown(ranking, skills, catalogue)
(out / "report.md").write_text(md)
print(md)
print(f"Done in {time.time() - t:.0f}s. Saved {out / 'report.md'} and report.json")
if ranking["profiles"] == 0:
    print("No graded profiles yet. Add evaluation resumes and grade them in Grader mode first.")
