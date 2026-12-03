"""Add Indian tech jobs from Naukri (muhammetakkurt/naukri-jobs-dataset, CC BY-NC 4.0,
non-commercial use only) next to the existing jobs, then rebuild the search indexes.

Existing jobs keep their ids. Running it again replaces only the Naukri jobs.
Download the two .jsonl files into data/raw/jobs/naukri/ first (see README).

    uv run python scripts/add_india_jobs.py [target]   # default 6000 jobs
"""

import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.db import make_session_factory  # noqa: E402
from app.jobs.ingest import load_naukri  # noqa: E402
from app.ranking.store import build_indexes, replace_source  # noqa: E402
from app.search.dense import default_encoder  # noqa: E402
from app.skills.taxonomy import load_taxonomy  # noqa: E402

RAW = ROOT / "data" / "raw" / "jobs" / "naukri"
files = sorted(RAW.glob("naukri_*.jsonl"))
if not files:
    sys.exit(f"No Naukri files in {RAW}. See README for the download links.")
target = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
tax = load_taxonomy(str(settings.taxonomy_path))
if tax is None:
    sys.exit("Skill list missing. Run: uv run python scripts/build_taxonomy.py")

records = load_naukri(files, target=target)
print(f"Naukri: {len(records)} jobs kept")
print("  by family:", dict(Counter(r.family for r in records).most_common()))
print("  by level: ", dict(Counter(r.seniority for r in records).most_common()))

Session = make_session_factory(settings.database_url)
t = time.time()
with Session() as s:
    replace_source(s, records, tax, "naukri")
print(f"Saved in {time.time() - t:.0f}s")
t = time.time()
with Session() as s:
    n = build_indexes(s, settings.index_dir, default_encoder(str(settings.model_dir)))
print(f"Built BM25 + dense indexes for {n} jobs in {time.time() - t:.0f}s -> {settings.index_dir}")
