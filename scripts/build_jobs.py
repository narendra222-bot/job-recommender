"""Load job postings into the database and build the search indexes.

Needs the two parquet files in data/raw/jobs/ (see README) and the skill list
(scripts/build_taxonomy.py). The first run downloads the MiniLM model (~90 MB).

    uv run python scripts/build_jobs.py
"""

import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.db import make_session_factory  # noqa: E402
from app.jobs.ingest import dedupe, load_ats9, load_nextgig  # noqa: E402
from app.ranking.store import build_indexes, save_jobs  # noqa: E402
from app.search.dense import default_encoder  # noqa: E402
from app.skills.taxonomy import load_taxonomy  # noqa: E402

RAW = ROOT / "data" / "raw" / "jobs"
SOURCES = [
    (RAW / "tech-job-postings-9-ats.parquet", load_ats9),
    (RAW / "nextgig_jobs_2026-06.parquet", load_nextgig),
]

tax = load_taxonomy(str(settings.taxonomy_path))
if tax is None:
    sys.exit("Skill list missing. Run: uv run python scripts/build_taxonomy.py")

records = []
for path, loader in SOURCES:
    if not path.exists():
        print(f"skip (not found): {path.name}")
        continue
    got = loader(path)
    print(f"{path.name}: {len(got)} tech postings kept")
    records += got
records = dedupe(records)
if not records:
    sys.exit("No job data found. See README for the download links.")

Session = make_session_factory(settings.database_url)

t = time.time()
with Session() as s:
    n = save_jobs(s, records, tax)
print(f"Saved {n} jobs with skills in {time.time() - t:.0f}s")
print("  by family:", dict(Counter(r.family for r in records).most_common()))
print("  by level: ", dict(Counter(r.seniority for r in records).most_common()))

t = time.time()
with Session() as s:
    n = build_indexes(s, settings.index_dir, default_encoder(str(settings.model_dir)))
print(f"Built BM25 + dense indexes for {n} jobs in {time.time() - t:.0f}s -> {settings.index_dir}")
