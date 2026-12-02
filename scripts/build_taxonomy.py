"""Build data/taxonomy/skills.json from O*NET (+ ESCO if present) and aliases.yaml.

O*NET files go in data/raw/onet/ ("Software Skills.txt", "Essential Skills.txt",
"Transferable Skills.txt") from https://www.onetcenter.org/database.html (text format).
ESCO is optional: put skills_en.csv in data/raw/esco/ (download from
https://esco.ec.europa.eu/en/use-esco/download, CSV, English).
"""

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.skills.build import build_taxonomy  # noqa: E402

onet_dir = ROOT / "data" / "raw" / "onet"
esco_csv = ROOT / "data" / "raw" / "esco" / "skills_en.csv"
out = ROOT / "data" / "taxonomy" / "skills.json"

if not (onet_dir / "Software Skills.txt").exists():
    sys.exit(f"Missing {onet_dir / 'Software Skills.txt'}. See the note at the top of this script.")

tax = build_taxonomy(onet_dir, ROOT / "data" / "taxonomy" / "aliases.yaml", esco_csv)
tax.save(out)

by_source = Counter(s.source for s in tax.skills.values())
n_alias = sum(len(s.aliases) for s in tax.skills.values())
print(f"Saved {len(tax)} skills to {out}")
print("  by source:", dict(by_source))
print(f"  aliases: {n_alias}, phrases in index: {len(tax.index)}")
print("  ESCO:", "included" if esco_csv.exists() else "not found (optional)")
