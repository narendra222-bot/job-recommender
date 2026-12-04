"""Assemble a small deploy folder for Vercel: the built web app (served as static files)
plus a Python function with the API, the search model and the data it reads.

    cd frontend && pnpm build && cd ..
    uv run python scripts/build_vercel.py          # writes .vercel-build/
    cd .vercel-build && npx vercel deploy --prod

The function must stay under Vercel's Python size limit (500 MB unzipped), so it leaves
out what the hosted version does not use: FAISS (numpy search gives the same results),
the cross-encoder (no "AI rerank"), uvicorn, and the dataset-building packages.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".vercel-build"
MODEL = "models--Qdrant--all-MiniLM-L6-v2-onnx"
SKIP_PACKAGES = ("faiss-cpu", "uvicorn", "uvloop", "httptools", "watchfiles", "websockets", "python-dotenv")

dist = ROOT / "frontend" / "dist"
if not (dist / "index.html").exists():
    sys.exit("Build the web app first: cd frontend && pnpm build")
for need in ["data/index/bm25", "data/index/dense/vectors.npy", "data/taxonomy/skills.json",
             "data/taxonomy/word_zipf.json", f"data/models/{MODEL}"]:
    if not (ROOT / need).exists():
        sys.exit(f"Missing {need}: build the data first (see README).")

if OUT.exists():
    keep = OUT / ".vercel"  # project link made by `vercel link`, kept between builds
    saved = None
    if keep.exists():
        saved = ROOT / ".vercel-link-tmp"
        shutil.rmtree(saved, ignore_errors=True)
        shutil.move(str(keep), saved)
    shutil.rmtree(OUT)
    OUT.mkdir()
    if saved:
        shutil.move(str(saved), OUT / ".vercel")
else:
    OUT.mkdir()

ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "tests")
shutil.copytree(dist, OUT / "public")
shutil.copytree(ROOT / "backend" / "app", OUT / "backend" / "app", ignore=ignore)
for rel in ["data/taxonomy/skills.json", "data/taxonomy/word_zipf.json", "data/taxonomy/prerequisites.yaml",
            "data/taxonomy/aliases.yaml", "data/catalogue/resources.yaml", "data/catalogue/link_checks.json",
            "data/interview/questions.yaml", "data/index/dense/job_ids.npy", "data/index/dense/vectors.npy"]:
    (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / rel, OUT / rel)
shutil.copytree(ROOT / "data" / "index" / "bm25", OUT / "data" / "index" / "bm25")
# The model folder uses symlinks into blobs/; copy real files (snapshots + refs only).
src_model = ROOT / "data" / "models" / MODEL
dst_model = OUT / "data" / "models" / MODEL
shutil.copytree(src_model / "snapshots", dst_model / "snapshots", symlinks=False)
shutil.copytree(src_model / "refs", dst_model / "refs")
for extra in ("files_metadata.json",):
    if (src_model / extra).exists():
        shutil.copy2(src_model / extra, dst_model / extra)

(OUT / "api").mkdir()
(OUT / "api" / "index.py").write_text('''"""Vercel entry point: the FastAPI app (settings from JR_* environment variables)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.main import create_app  # noqa: E402

app = create_app()
''')

cmd = ["uv", "export", "--no-dev", "--no-group", "data", "--no-hashes", "--no-emit-project", "--format", "requirements-txt"]
req = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout
lines = []
for line in req.splitlines():
    line = line.split(" ;")[0].strip()
    if not line or line.startswith("#") or line.split("==")[0].split("[")[0] in SKIP_PACKAGES:
        continue
    lines.append(line.replace("uvicorn[standard]", "uvicorn"))
(OUT / "requirements.txt").write_text("\n".join(lines) + "\n")
(OUT / ".python-version").write_text("3.12\n")
(OUT / "vercel.json").write_text(json.dumps({
    "$schema": "https://openapi.vercel.sh/vercel.json",
    "regions": ["sin1"],
    "functions": {"api/index.py": {"maxDuration": 60, "excludeFiles": "{public/**,.vercel/**}"}},
    "rewrites": [{"source": "/api/(.*)", "destination": "/api/index"}],
    "headers": [{"source": "/assets/(.*)",
                 "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]}],
}, indent=2))
(OUT / ".vercelignore").write_text("__pycache__\n*.pyc\n.env*\n")

size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file() and ".vercel/" not in str(f)) / 1e6
print(f"Wrote {OUT} ({size:.0f} MB of files, plus the Python packages Vercel installs from requirements.txt)")
print("requirements:", len(lines), "packages")
