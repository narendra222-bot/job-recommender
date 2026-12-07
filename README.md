# AI-Powered Job Recommendation and Career Intelligence Platform

[![CI](https://github.com/narendra222-bot/job-recommender/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/narendra222-bot/job-recommender/actions/workflows/ci.yml)

Course project. A student uploads a resume, and the platform:

1. reads the resume (handles two-column layouts),
2. finds the skills in it (O*NET 31.0 skill list + our aliases),
3. recommends matching jobs with a reason for each one,
4. shows the missing skills for a target role,
5. gives a learning roadmap with checked links only,
6. shows monthly skill trends.

Everything runs on a normal laptop. No model is trained.

## Team
Guvvala Venkata Narendra, Pramod Kashyap, Amminigari Harsha Vardhan, Devang Singh, Rajveer Jain

## Status
| Phase | Module | Status |
|---|---|---|
| 0 | Setup: FastAPI, database, tests | ✅ Done |
| 1 | Resume parsing (PDF two-column fix, DOCX, TXT, scans and photos with OCR, sections, contact) | ✅ Done |
| 2 | Skill extraction: dictionary + aliases + context checks | ✅ Done (NER pass and ESCO pending) |
| 3 | Job data (11,116 tech jobs incl. 6,000 Indian posts), BM25 + MiniLM/FAISS search, hybrid ranking with explanations | ✅ Done |
| 4 | Cross-encoder rerank, skill gaps, ordered roadmap, link-checked catalogue | ✅ Done (local LLM "why this job" via Ollama, template fallback) |
| 5 | Frontend: React + Vite + Tailwind (upload, jobs, roadmap, market) | ✅ Done |
| 5b | Dashboard, readiness score, what-if simulator, resume-vs-job checker, feedback + grader mode, accounts + progress tracking | ✅ Done |
| 6 | Evaluation tools: grading pools, skill labelling, metrics script | ✅ Tools done (grading by the team pending) |

## Setup
Needs [uv](https://docs.astral.sh/uv/). Python 3.12 is picked automatically.

```bash
uv sync                        # install packages
uv run pytest                  # run tests (works without O*NET data)
```

Build the skill list (needed for skill extraction):
1. Download the O*NET database (text format) from https://www.onetcenter.org/database.html
2. Copy `Software Skills.txt`, `Essential Skills.txt` and `Transferable Skills.txt` into `data/raw/onet/`
3. Run `uv run python scripts/build_taxonomy.py` (writes `data/taxonomy/skills.json`)

Optional: ESCO skills CSV (`skills_en.csv`) in `data/raw/esco/` is merged in automatically.

After changing `data/taxonomy/aliases.yaml` (new aliases, blocked names), rebuild the skill list and run
`uv run python scripts/reextract_skills.py` to update the skills of stored jobs and resumes (ids unchanged)
and rebuild the indexes (~7 minutes).

Optional system tools (the app works without them):
- **OCR** for scanned PDFs and photos (JPG/PNG): install Tesseract, e.g. `sudo pacman -S tesseract tesseract-data-eng`
  or `sudo apt install tesseract-ocr`. Two-column scans are split into columns before reading.
- **Local AI explanations** ("Why this job"): install [Ollama](https://ollama.com), run it, and
  `ollama pull qwen2.5:3b`. Settings: `JR_LLM_URL` (default `http://localhost:11434`), `JR_LLM_MODEL`.
  The model only gets facts the system computed (skills you have, missing skills, level, score). Without
  Ollama a template explanation is shown. On a laptop CPU the first answer takes ~10–15 s, then it is cached.

Load jobs and build the search indexes (needs the skill list first):
1. Download both job datasets (CC BY 4.0) into `data/raw/jobs/`:
   - https://huggingface.co/datasets/makenomistakesllc/tech-job-postings-9-ats (parquet) → `tech-job-postings-9-ats.parquet`
   - https://huggingface.co/datasets/NextGig-Rocks/global-job-postings-multi-ats → `nextgig_jobs_2026-06.parquet`
2. Run `uv run python scripts/build_jobs.py` (about 4 minutes on a laptop CPU; downloads the MiniLM model once)
3. Optional, Indian jobs: download `naukri_data_scientist.jsonl` and `naukri_software_engineer.jsonl` from
   https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset into `data/raw/jobs/naukri/`, then run
   `uv run python scripts/add_india_jobs.py` (adds 6,000 jobs: all-level sample with 60% entry level; keeps the
   ids of existing jobs; re-running replaces only the Naukri jobs). This dataset is CC BY-NC 4.0:
   **non-commercial use only** (fine for this student project; remove it before any commercial use).

Check the learning links (only links that pass are shown in roadmaps):
```bash
uv run python scripts/check_links.py     # writes data/catalogue/link_checks.json
```

Start the API:
```bash
uv run uvicorn app.main:app --reload --app-dir backend   # start API on :8000
```

Open http://localhost:8000/docs to try the API in the browser.

Start the website (needs Node.js and pnpm), in a second terminal:
```bash
cd frontend
pnpm install      # first time only
pnpm dev          # http://localhost:5173 (calls the API on :8000)
```
Pages: Upload resume → Matching jobs → Skill roadmap → Market.
A link like `http://localhost:5173/?resume=12#/jobs` opens a saved resume directly.

Make sample resumes to upload: `uv run python scripts/make_samples.py` (files go to `data/samples/`).

## API so far
| Method | Path | What it does |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/resumes` | Upload a PDF/DOCX/TXT resume, returns sections, skills + warnings |
| POST | `/api/skills/extract` | Find skills in any text: `{"text": "Python, R, K8s"}` |
| GET | `/api/resumes/{id}` | Get a parsed resume |
| GET | `/api/resumes/{id}/debug` | Every parsed line with page, column, position and font |
| GET | `/api/resumes/{id}/recommendations` | Ranked jobs with reasons. Options: `k`, `family`, `remote_only`, `country`, `rerank` |
| GET | `/api/resumes/{id}/gaps?family=...` | In-demand skills you have / are missing for a role family |
| GET | `/api/resumes/{id}/roadmap?family=...` | Ordered learning steps with checked resources (`max_steps`) |
| GET | `/api/catalogue/stats` | How many catalogue links are verified |
| GET | `/api/market` | Top skills per role family (`family` for one family) |
| GET | `/api/resumes/{id}/readiness` | Readiness 0-100 for every role, best fit first |
| GET | `/api/resumes/{id}/whatif?family=&skills=` | Good-match jobs now, and with each new skill (and all together) |
| GET | `/api/resumes/{id}/match/{job_id}` | Resume vs one job: skill match, missing skills, resume checklist, tips |
| POST | `/api/feedback` | Thumbs up/down (students) or grade 0-3 (graders) for a job |
| GET | `/api/feedback/export` | All feedback rows for evaluation |
| POST | `/api/auth/register`, `/api/auth/login` | Accounts (email + password) |
| GET/PUT | `/api/me/progress` | Skills you marked as learned |
| GET | `/api/me/timeline?family=` | Readiness across your resumes + learned skills |
| GET | `/api/me/resumes`, POST `/api/me/resumes/{id}/claim` | Your saved resumes / save an anonymous one |
| GET | `/api/families` | Role families and job counts |
| GET | `/api/jobs`, `/api/jobs/{id}` | Browse jobs (`family`, `q` filters) / one job with its skills |

## Database
SQLite (`data/app.db`) by default for local work. To use PostgreSQL, set
`JR_DATABASE_URL` in `.env` (see `.env.example`) and install a driver (`uv add "psycopg[binary]"`).

## Folder layout
```
backend/app/
  main.py          creates the FastAPI app
  routes/          API routes: resumes, jobs, insights, feedback, account
  deps.py          shared dependencies (db session, models, current user)
  auth.py          password hashing and login tokens
  config.py        settings (env prefix JR_)
  db.py            tables: users, resumes, resume_sections, resume_skills, jobs, job_skills, ranking_runs, roadmaps, feedback, progress, eval_profiles, eval_pool, skill_labels
  parsing/
    pdf.py         PDF text + two-column fix
    docx_txt.py    DOCX (incl. layout tables) and TXT
    sections.py    12 heading names + formatting cue
    pipeline.py    parse_resume(): ties it together, warnings, contact info
  skills/
    tokenize.py    one tokenizer for skill names and resume text (C++, Node.js, CI/CD)
    build.py       builds the skill list from O*NET + aliases.yaml (+ ESCO)
    taxonomy.py    skill list + phrase index, case/context rules
    extract.py     longest-match skill finder with context checks
  jobs/
    ingest.py      loads the two job datasets into one format
    families.py    role family + seniority from title and "N years" text
    clean.py       removes equal-opportunity / legal boilerplate
  search/
    bm25.py        keyword search (bm25s)
    dense.py       meaning search (MiniLM via fastembed + FAISS)
  ranking/
    profile.py     resume -> skills, search text, level
    recommender.py score = 0.45 meaning + 0.35 skill overlap + 0.15 level + 0.05 recency
    rerank.py      cross-encoder (ms-marco-MiniLM-L-6-v2) for the top 50
    store.py       save jobs, build/load indexes
  gaps/
    planner.py     skill demand per family, gaps, prerequisite order, roadmap
    catalogue.py   learning resources + link checker
    insights.py    good-match counting and what-if
    resume_check.py resume quality checklist
  evaluation/
    rankers.py     the 6 ranking setups + grading pool builder
    metrics.py     P@K, recall, MRR, NDCG, bootstrap, McNemar, kappa, Wilson
    report.py      builds the report from grades and skill labels
data/taxonomy/prerequisites.yaml   which skill comes before which (edit this!)
data/catalogue/resources.yaml      free learning resources (edit this!)
data/taxonomy/aliases.yaml   hand-written skills, short forms, blocked names (edit this!)
backend/tests/     pytest tests + fake sample resumes
frontend/src/       React app (App.jsx = sidebar + pages, api.js = backend calls)
scripts/           helper scripts
data/              database, uploads, samples (not committed)
```

## How skill matching works
- Longest match wins: "Machine Learning" beats "Machine", "C++" is never "C".
- Short or risky names (R, C, Go, and common words like "World") must have the right
  capital letters and appear in a Skills section, next to other skills, or (for
  languages) near words like "language" or "experience with".
- One-word general skills ("Writing") only count in a Skills section.
- Every match is saved with the exact text, section and line (evidence).

To add a skill or short form, edit `data/taxonomy/aliases.yaml` and rebuild.

## How ranking works
1. Candidates: BM25 top 60 + meaning-search top 60, joined.
2. Filters: family, remote only, country (remote jobs pass the country filter).
3. Score each job: 0.45 × cosine similarity + 0.35 × IDF-weighted skill overlap
   + 0.15 × seniority match (same level 1, one apart 0.5) + 0.05 × posted in the last 7 days.
4. Each result shows matched skills, missing skills (rarest first) and a seniority note.
   Every request is saved in `ranking_runs` with all score parts.
5. Rerank (on by default): the cross-encoder rescores the top 50.
   Final score = 0.5 × first-stage score + 0.5 × cross-encoder score (sigmoid).
   We blend instead of replacing, so the seniority and skill checks still count.

## Features in the website
- **Dashboard:** best-fit role with a readiness ring, readiness for all 9 roles, top jobs, next steps, resume health.
- **Readiness score:** share-weighted coverage of a role's top 20 learnable skills.
- **What-if simulator:** a job is a *good match* when you have 50%+ of its skills (IDF-weighted) and its
  level is at most one step from yours. We count good matches now and after learning each skill.
- **Check my fit:** compares your resume with one job (skill match, missing skills, level) plus a
  resume checklist (contact, links, sections, numbers in bullets, action verbs, length, layout).
- **Feedback:** thumbs up/down on jobs. **Grader mode** (top bar) lets evaluators grade jobs 0-3 for a
  resume; `/api/feedback/export` gives the data for NDCG.
- **Accounts and progress:** email + password (scrypt hash, signed tokens). Resumes uploaded while logged
  in are private to that account. Mark roadmap skills as learned and see readiness over time.

## Evaluation (for the paper)
The paper's numbers must come from this process. Nobody should type numbers into the paper by hand.

**1. Collect resumes.** About 45 real student resumes (with permission). Remove phone numbers if
people prefer; names are fine. Cover all role families if possible.

**2. Add them to the evaluation set.** In the website, stay **logged out** (logged-in uploads are
private), upload a resume, then open *Team tools → Evaluation* and click **Add current resume**.
This builds a pool of up to 60 jobs: BM25 top 20 + meaning-search top 20 + 20 random jobs of the
resume's best-fit role. The pool is shuffled and shows no system scores, so graders are not biased.

**3. Grade.** Each grader clicks **Grader mode** in the top bar and enters their name. For every
resume, grade every job 0-3 (0 unrelated, 1 nearby field, 2 possible match, 3 strong match).
At least two people should grade the same resumes (for agreement / Cohen's κ).

**4. Label skills.** In the *Label skills* tab, mark each extracted skill Correct or Wrong, and add
skills the system missed. Again, two people on some resumes.

**5. Compute.**
```bash
uv run python scripts/evaluate.py      # writes data/eval/report.md and report.json
```
The report has the ranking table (Keyword, BM25, MiniLM, Hybrid, Hybrid + skills, + rerank:
P@5, R@10, MRR, NDCG@10, Top-1), paired bootstrap and McNemar tests, grader agreement, skill
extraction precision / recall / F1, and the catalogue link-check result.

Rules used: relevant = grade ≥ 2; jobs nobody graded count as 0; with several graders the final
grade is the median (for two, the lower one). Skill F1 is skill-level per resume (not span-level).

## How the roadmap works
1. Demand: share of jobs in the chosen family that ask for each skill.
2. Gaps: in-demand skills you do not have. Skills implied by what you know count as known
   (knowing React means you know JavaScript). Very broad terms ("Artificial Intelligence") are skipped.
3. Weight = demand share × (1 + bonus if other missing skills build on it).
4. Order: prerequisites first. A missing prerequisite is added as its own step.
5. Each step gets a resource ONLY from `data/catalogue/resources.yaml`, and only if its link
   passed `scripts/check_links.py`. Otherwise the step says "No checked resource yet".
   The checker already caught a link that now redirects to another site, a 404 page, and
   sites that block automatic checks.

## Run with Docker (or Podman)
One container runs the API and the web app (FastAPI serves the built React app).
Build the data first (skill list, jobs, indexes; see Setup), because the image copies `data/`.

```bash
podman build -t careerai .          # or: docker build -t careerai .   (~2 GB: models + index)
podman run -p 8000:8000 \
  -e JR_TEAM_PASSWORD='choose-a-team-password' \
  -e JR_APP_SECRET='a-long-random-string' \
  careerai
# open http://127.0.0.1:8000
```

- `JR_TEAM_PASSWORD` protects the evaluation tools, grading and the feedback export. **Set it before
  putting the app online** (empty = open, only for a laptop).
- `JR_APP_SECRET` signs login tokens; keep it the same between restarts or everyone is logged out.
- OCR (Tesseract) is inside the image. Ollama is not: to turn on AI explanations, run Ollama somewhere the
  container can reach and pass `-e JR_LLM_URL=http://<host>:11434`. Without it a template explanation is used.
- The SQLite database is inside the image, so accounts made in a container are lost when it is rebuilt.
  For a long-running deployment mount `data/app.db` as a volume or use Postgres (`JR_DATABASE_URL`).

## Share a public link from your laptop (free)
For demos and for team grading, without any hosting account:

```bash
sudo pacman -S cloudflared          # once (Ubuntu: see Cloudflare's docs)
uv run python scripts/make_public_db.py   # jobs + a demo account only, no real users or resumes
scripts/serve_public.sh             # builds the web app, prints the team password, serves on :8080
cloudflared tunnel --url http://localhost:8080   # in a second terminal: prints https://....trycloudflare.com
```

The link works while the laptop and both commands are running, and changes every time. Local AI
explanations (Ollama) work too, because everything runs on the laptop.

## For the team
- [Grading guide](docs/team/grading-guide.md): how to collect resumes (with permission) and grade jobs 0–3.
- [User survey](docs/team/user-survey.md): questions for a 10–20 student pilot study.
- Tests run on every push (GitHub Actions): ruff + pytest for the backend (with OCR), ESLint + Vitest + build
  for the frontend. Locally: `uv run pytest`, `uvx ruff check backend scripts tests`,
  `cd frontend && pnpm lint && pnpm test`.
- Browser and API checks against the real data: see [tests/e2e](tests/e2e/README.md).

## Data credits
This project uses O*NET 31.0 data from the U.S. Department of Labor, Employment and Training
Administration (USDOL/ETA), licensed under CC BY 4.0 (https://www.onetcenter.org/license_db.html).
O*NET® is a trademark of USDOL/ETA. The data was changed (filtered and given short names) for this project.

Job postings: "Tech Job Postings - 9 ATS Platforms (Sep 2026)" by makenomistakesllc and
"Multi-ATS Job Postings Snapshot (June 2026)" by NextGig (https://www.nextgig.rocks), both CC BY 4.0,
from Hugging Face. We kept only tech roles, removed boilerplate and joined list fields into one text.

Indian job postings: "Job postings for Software Engineers and Data Scientists in Naukri" by muhammetakkurt
(https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset), CC BY-NC 4.0 (non-commercial).
We kept tech roles, a sample of 6,000 posts, joined the summary, experience range and skill tags into one text.
