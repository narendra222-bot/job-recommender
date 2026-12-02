# AI-Powered Job Recommendation and Career Intelligence Platform

Course project. A student uploads a resume, and the platform:

1. reads the resume (handles two-column layouts),
2. finds the skills in it (ESCO + O*NET),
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
| 1 | Resume parsing (PDF two-column fix, DOCX, TXT, sections, contact) | ✅ Done (OCR pending) |
| 2 | Skill extraction: dictionary + aliases + context checks | ✅ Done (NER pass and ESCO pending) |
| 3 | Job data, BM25 + embeddings search, ranking | ⏳ |
| 4 | Skill gaps, roadmap, checked catalogue, LLM | ⏳ |
| 5 | Frontend (React) | ⏳ |
| 6 | Evaluation (real numbers for the paper) | ⏳ |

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

Start the API:
```bash
uv run uvicorn app.main:app --reload --app-dir backend   # start API on :8000
```

Open http://localhost:8000/docs to try the API in the browser.

Make sample resumes to upload: `uv run python scripts/make_samples.py` (files go to `data/samples/`).

## API so far
| Method | Path | What it does |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/resumes` | Upload a PDF/DOCX/TXT resume, returns sections, skills + warnings |
| POST | `/api/skills/extract` | Find skills in any text: `{"text": "Python, R, K8s"}` |
| GET | `/api/resumes/{id}` | Get a parsed resume |
| GET | `/api/resumes/{id}/debug` | Every parsed line with page, column, position and font |

## Database
SQLite (`data/app.db`) by default for local work. To use PostgreSQL, set
`JR_DATABASE_URL` in `.env` (see `.env.example`) and install a driver (`uv add "psycopg[binary]"`).

## Folder layout
```
backend/app/
  main.py          FastAPI routes
  config.py        settings (env prefix JR_)
  db.py            tables: resumes, resume_sections, resume_skills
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
data/taxonomy/aliases.yaml   hand-written skills, short forms, blocked names (edit this!)
backend/tests/     pytest tests + fake sample resumes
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

## Data credits
This project uses O*NET 31.0 data from the U.S. Department of Labor, Employment and Training
Administration (USDOL/ETA), licensed under CC BY 4.0 (https://www.onetcenter.org/license_db.html).
O*NET® is a trademark of USDOL/ETA. The data was changed (filtered and given short names) for this project.
