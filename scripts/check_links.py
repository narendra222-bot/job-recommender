"""Check every link in data/catalogue/resources.yaml and save the results.

    uv run python scripts/check_links.py

Writes data/catalogue/link_checks.json. Only links marked ok there are shown in roadmaps.
Run it again whenever you add links, and once a month (links break over time).
"""

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.gaps.catalogue import check_links  # noqa: E402

resources_file = ROOT / "data" / "catalogue" / "resources.yaml"
out = ROOT / "data" / "catalogue" / "link_checks.json"

urls = [r["url"] for r in (yaml.safe_load(resources_file.read_text()) or {}).get("resources", [])]
print(f"Checking {len(set(urls))} links...")
results = check_links(urls)
out.write_text(json.dumps(results, indent=1))

bad = [r for r in results.values() if not r["ok"]]
print(f"OK: {len(results) - len(bad)}   FAILED: {len(bad)}")
for r in bad:
    print(f"  FAIL {r['url']}  -> {r['reason']}")
print(f"Saved {out}")
