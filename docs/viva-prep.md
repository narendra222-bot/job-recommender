# CareerAI: presentation and viva preparation

Everything here is checked against the real code (commit `d8c619f`). Only say what is in
this file. If you are not sure, say: *"That part is in our future work."* Never guess a number.

---

## 1. The project in 30 seconds (memorise this)

> "CareerAI is an AI job recommendation and career platform for students. A student uploads a
> resume. The system reads it, finds their skills, and recommends matching jobs from 11,116 real
> tech job posts, with a reason for each match. It then shows the skills they are missing for a
> target role, a learning roadmap with verified free resources, and a week-by-week study plan.
> It runs fully on a normal laptop CPU, with no paid API and no internet needed, and a free
> online version is live on Vercel."

## 2. The project in 2 minutes

1. **Problem.** Students apply to jobs without knowing which ones fit them, or what to learn next.
   Job portals match keywords only, and they do not tell you *why* a job fits or *what is missing*.
2. **What we built.** A full web platform: resume upload → skills → job matches with reasons →
   skill gaps → roadmap → study plan → interview practice → application tracker.
3. **How it works.** Classic search (BM25) + AI meaning search (MiniLM sentence embeddings),
   combined into one score with skill overlap, seniority and recency; then an AI re-ranker
   (cross-encoder) re-orders the top 50. A small local AI model (Qwen 2.5, 3B) writes the
   "Why this job" text, using only facts the system computed, so it cannot invent things.
4. **Why it is different.** Explainable (every score has parts you can show), works on limited
   hardware (CPU only, no GPU, no cloud AI), private (resumes are private, delete any time),
   and it has India-specific data (6,000 Naukri posts).

## 3. Key numbers you CAN say (all real)

| What | Number |
|---|---|
| Job posts | **11,116** tech jobs (1,444 + 3,672 from two Hugging Face datasets, 6,000 Indian posts from Naukri) |
| Job families (roles) | **9**: software engineering, web, product & design, data analysis, data science & ML, devops & cloud, QA, data engineering, security |
| Skills in the dictionary | **7,603** (from the O*NET 31.0 database, US Dept. of Labor) |
| Learning resources | **125 links, all checked automatically** (no fake links) |
| Interview questions | **63** checked questions |
| API endpoints | **43** (FastAPI) |
| Tests | **88** backend tests + **8** frontend tests + **60** API checks + browser checks; GitHub Actions CI runs on every push |
| Speed (laptop CPU) | resume parse 10–25 ms (scan with OCR ~0.5–1 s) · recommendations ~0.13 s · with AI re-rank +2.5–6 s · repeated search ~0.02 s (cache) · AI explanation 10–25 s the first time, then instant |
| Embedding size | 384 numbers per job/resume (all-MiniLM-L6-v2) |

## 4. Numbers you must NOT say

The paper draft has numbers that were written **before** the system existed. They are **not real yet**:
NDCG 0.658/0.687/0.692, F1 0.906, top-1 36/45, McNemar p = 0.039, κ = 0.83 / 0.71, 87.9% useful,
3.4 vs 4.2 ratings, "3.3% fake links", any GPU (RTX 2050) timing, 41 s re-embedding.
Also do not claim: **spaCy NER, ESCO, MPNet, TF-IDF comparison, LLM re-ranking, QLoRA/NF4**. None are built.

**If asked "What are your results / accuracy?"** say:
> "We built the full evaluation system: graders score each recommended job 0–3, and we label
> each resume's skills as correct, wrong or missed. A script then computes NDCG@10, Precision@5,
> MRR and skill-level precision/recall/F1 for seven ranking setups. The team is grading 45 resumes
> now, so final numbers are not ready. Our tests show the pipeline works end to end, and manual
> checks on test resumes give sensible matches."

That is honest, and examiners respect it far more than a number you cannot defend.

---

## 5. Architecture (draw this on the board)

```
 Resume (PDF / DOCX / TXT / scan / photo)
        │
        ▼
 1. PARSING ── PyMuPDF (text + word positions, two-column fix)
        │       Tesseract OCR for scans/photos (300 dpi, column gap found)
        ▼
 2. SKILLS ─── dictionary of 7,603 O*NET skills + aliases ("JS" → JavaScript)
        │       longest match first, common-word check, blocked false matches
        ▼
 3. SEARCH ─── BM25 (keywords) top 60  +  MiniLM embeddings (meaning) top 60
        │       → up to 120 candidate jobs
        ▼
 4. SCORE ──── 0.45·meaning + 0.35·skill overlap + 0.15·seniority + 0.05·recency
        │       × freshness (old posts lower) · no duplicates · max 2 per company
        ▼
 5. RE-RANK ── cross-encoder (ms-marco-MiniLM) on top 50, blended 50/50
        ▼
 6. EXPLAIN ── "Why this job": Qwen 2.5 3B (Ollama, local) from computed facts
        │       template fallback if the model is off
        ▼
 7. CAREER ─── skill gaps → ordered roadmap → week plan → readiness score
                → what-if simulator → interview practice → tracker → PDF report
```

**Tech stack:** Python 3.12, FastAPI, SQLAlchemy (SQLite on laptop, Postgres/Neon online),
bm25s, fastembed (ONNX, CPU), FAISS, PyMuPDF, Tesseract, Ollama · React 19, Vite, Tailwind CSS 4 ·
GitHub Actions CI · Vercel + Neon (free hosting).

---

## 6. Each module: how and why (most viva questions are here)

### 6.1 Resume parsing
- **How:** PyMuPDF gives every word with its x/y position. We detect a vertical gap between
  columns, read the left column fully, then the right. Otherwise two-column resumes get mixed
  line by line ("Python Education" garbage).
- **Scans/photos:** if a PDF has almost no text but has images, it is a scan. We render each page
  at 300 dpi, run Tesseract, get word boxes, find the column gap the same way.
- **Also:** DOCX (python-docx, tables included), TXT; sections (Education, Skills, Experience)
  and contact details are found; 10 MB limit; only safe file types (.exe is rejected).

### 6.2 Skill extraction
- **How:** a dictionary built from O*NET 31.0 (7,603 skills) plus our own aliases
  (`aliases.yaml`: "JS" → JavaScript, "ML" → Machine Learning). We match the **longest phrase first**
  ("machine learning" before "learning").
- **False matches:** common English words that are also skill names ("Excel", "Go", "presentation")
  need context; some names are **blocked** after we reviewed wrong matches (e.g. "Multitask").
  Word commonness comes from a word-frequency table.
- **Why a dictionary, not a trained model?** No labelled data to train on, it is fast (milliseconds),
  explainable, and works on CPU. Trade-off: it misses skills not in the dictionary.

### 6.3 Search: BM25 + embeddings (hybrid)
- **BM25:** classic keyword ranking (like a search engine). Good when exact words match ("Django").
- **MiniLM embeddings:** a small sentence-transformer turns text into 384 numbers; similar meaning →
  close vectors (cosine similarity). Finds "web developer" ≈ "frontend engineer" even without shared words.
- **Why both?** Keywords are precise, embeddings understand meaning. Hybrid gets the strengths of both.
- **FAISS:** fast vector search library (Facebook). Online we use plain numpy, same exact results.

### 6.4 Scoring formula
`score = 0.45·semantic + 0.35·skills + 0.15·seniority + 0.05·recency`
- **Skill overlap is IDF-weighted:** rare skills (Kubernetes) count more than very common ones
  (communication). IDF = inverse document frequency, the same idea as in search engines.
- **Seniority:** entry / mid / senior from the job title and years asked, compared with the student's level.
- **Recency:** small bonus for posts from the last 7 days. Older posts × 0.92 (1–2 years) or × 0.85 (older).
- **Diversity:** no repeated job, at most 2 jobs per company, English posts only.
- **Honest point:** the weights were **chosen by hand**, not tuned. Tuning them on graded data is future work.

### 6.5 Re-ranking (cross-encoder)
- The first score looks at resume and job **separately**. A cross-encoder reads the **pair together**,
  so it is more accurate but slower. So we use it only on the top 50 ("retrieve then re-rank",
  the standard design in search).
- Final = 50% first-stage score + 50% cross-encoder score, so one model cannot dominate.
- The student can turn it on/off ("AI rerank"). Results appear fast first, then the re-ranked list.

### 6.6 "Why this job" explanations (LLM)
- Model: **Qwen 2.5, 3B parameters, via Ollama, running locally** (4-bit quantised, CPU).
- **Grounding:** the model receives only facts the system computed: score, skills you have,
  missing skills, level. It writes them as friendly text. It does **not** decide the ranking.
  This prevents hallucination about the student.
- Only one model call at a time (lock); the top 3 jobs are prepared in the background, then cached.
- If the model is off → a template sentence. The app never breaks.

### 6.7 Skill gaps, roadmap, study plan
- **Gaps:** skills often asked in the target role (e.g. data analysis) that the resume lacks,
  ranked by how many jobs ask for them.
- **Roadmap:** ordered by prerequisites (`prerequisites.yaml`: learn Python before pandas).
  Each step says why ("asked in 27% of data analysis jobs") and gives a **checked** free resource.
- **Study plan:** the roadmap split into weeks for the hours you have (2–20 h/week), calendar
  export (.ics) for Google Calendar.
- **Readiness score:** how many of a role's **top 20 most-asked skills** you already have, weighted
  by how often jobs ask for each one (0–100%).
- **Good match** (used by the what-if): a job where you have ≥ 50% of its skills (IDF-weighted) and
  your level is within one step.
- **What-if simulator:** "If I learn Docker, how many more jobs become good matches?"

### 6.8 Other features
Resume-vs-job checker, compare two roles, market trends (equal time periods of dated posts),
salary info where posted, interview practice (63 questions), application tracker (kanban),
PDF career report, dark/light theme.

### 6.9 Privacy and safety
- Passwords hashed with **scrypt**; login tokens signed with **HMAC**.
- Resumes are private to the owner. Without an account, a resume can only be opened with a
  secret key the browser holds.
- **Delete resume / delete account** removes the data and files.
- **Rate limits** (e.g. 10 login tries per minute) against abuse.
- Team tools (grading) need a team password.

### 6.10 Evaluation design (what we will measure)
- **Ranking:** graders score each job 0–3 for each resume → NDCG@10, Precision@5, MRR,
  compared across 7 setups: keywords, BM25, MiniLM, hybrid, hybrid+skills, re-rank, final.
- **Fair grading:** jobs are shown shuffled, without scores, from a mixed pool
  (BM25 20 + embeddings 20 + 20 random), so graders are not biased. ≥ 2 graders → Cohen's κ (agreement).
- **Skills:** per resume, each skill marked correct / wrong / missed → precision, recall, F1.

### 6.11 Deployment
- **Laptop (full version):** `scripts/run_offline.sh`, works with no internet (tested: 60/60 checks).
- **Online (free):** https://careerai-plum-six.vercel.app: Vercel (website + Python function) +
  Neon Postgres. Online we switch off the LLM, the re-ranker and OCR to fit the free limits
  (500 MB function size).

---

## 7. Demo script (5 minutes)

**Before the viva:** laptop charged; run `ollama serve` (if not running) and
`~/Projects/job-recommender/scripts/run_offline.sh`; open http://localhost:8000. Keep the
online link open in another tab as a backup. Keep a sample resume ready
(`data/samples/two_column.pdf`).

1. **Landing page** (20 s): "This is CareerAI." Scroll once.
2. **Upload** a two-column resume (40 s): show the reading steps, then the skills found.
   Say: "Two-column layouts are read correctly; this is a common failure in other parsers."
3. **Jobs** (60 s): top matches with % score. Open one → **Why this job** (AI text) and the
   score breakdown (meaning / skills / level / recency). Turn **AI rerank** on. Show the India filter.
4. **Dashboard / Readiness** (40 s): readiness % for the best-fit role; what-if: "learn X → +N jobs".
5. **Roadmap → Study plan** (40 s): ordered skills, checked links, weeks, Add to calendar.
6. **Interview practice / Compare roles / Tracker** (30 s): quick tour.
7. **Privacy** (20 s): delete resume button. "Resumes are private."
8. Close: "Runs on a CPU laptop, no paid AI, offline-capable, and live online for free."

**If something fails:** stay calm, switch to the other tab (online link or demo account:
`demo.student@example.com` / `demo-pass-123`).

---

## 8. Suggested slides (12)

1. Title: CareerAI, AI-Powered Job Recommendation and Career Intelligence Platform. Team names, guide.
2. Problem: keyword portals, no reasons, no "what next".
3. Objectives: parse → skills → match with reasons → gaps → roadmap → explainable, low-cost.
4. Literature / existing systems: keyword job portals; content-based recommenders; BM25; sentence
   embeddings (Sentence-BERT); cross-encoder re-ranking; LLMs grounded on facts. Our gap: explainable +
   career guidance + CPU-only.
5. Architecture diagram (section 5).
6. Resume parsing + skill extraction (two-column picture).
7. Hybrid search + scoring formula.
8. Re-ranking + grounded LLM explanations.
9. Career features: gaps, roadmap, plan, readiness, what-if.
10. Implementation: stack, data, tests/CI, privacy, deployment (laptop + Vercel/Neon).
11. Evaluation plan + current status (honest) + speed table.
12. Limitations, future work, conclusion, Q&A.

---

## 9. Likely viva questions with answers

**Basics**
1. *What is your project?* → Section 1.
2. *Who is the user?* → Students and fresh graduates looking for tech jobs, especially in India.
3. *What is new in your work?* → It does more than matching: explainable scores, grounded AI reasons,
   skill gaps, a verified roadmap and a study plan, all on a CPU laptop with no paid API.
4. *Did you train any model?* → No. We use pre-trained models (MiniLM, cross-encoder, Qwen) and
   combine them. We had no large labelled dataset, and training needs a GPU. Our work is the
   system design, data, ranking and evaluation.

**Data**
5. *Where is the data from?* → Two public Hugging Face job datasets (CC BY 4.0) and a Naukri dataset
   of Indian posts (CC BY-NC 4.0: non-commercial use only, fine for a college project).
6. *How did you clean it?* → Kept tech jobs, removed duplicates and non-English posts, grouped titles
   into 9 families, found skills in each post with the same extractor, detected level from title/years.
7. *What is O*NET?* → A free US Department of Labor database of occupations and skills. We used
   version 31.0 for our skill dictionary.

**AI / ML concepts**
8. *What is BM25?* → A keyword ranking formula: a word scores higher if it appears in the job, is rare
   across all jobs (IDF), with saturation so repeating a word does not help forever, and normalised for length.
9. *What is an embedding?* → A list of numbers representing meaning; similar texts have vectors
   pointing the same way. We compare with cosine similarity.
10. *What is MiniLM?* → A small, distilled sentence-transformer model (≈22M parameters), 384-dim output,
    fast on CPU. We run it with ONNX via fastembed.
11. *Bi-encoder vs cross-encoder?* → Bi-encoder encodes resume and job separately (fast, can pre-compute
    all jobs). Cross-encoder reads both together (more accurate, slow), so we use it only for the top 50.
12. *What is IDF?* → Inverse document frequency: log of (number of jobs / jobs containing the skill).
    Rare skills get higher weight.
13. *Why 0.45 / 0.35 / 0.15 / 0.05?* → Meaning is the strongest signal, skills next, level matters,
    recency only a little. Chosen by hand and checked on test resumes; tuning with graded data is future work.
14. *What is an LLM? Which one?* → Large language model; Qwen 2.5 3B Instruct, run locally by Ollama,
    4-bit quantised so it fits in laptop memory.
15. *How do you stop hallucination?* → The LLM gets only computed facts and must write only from them;
    it never ranks jobs; template fallback if it fails.
16. *What is quantisation?* → Storing model weights in fewer bits (4-bit instead of 16-bit) → about 4×
    less memory, small quality loss.
17. *What is FAISS?* → A library for fast similarity search over vectors.
18. *What is OCR?* → Optical character recognition: reading text from images. We use Tesseract.
19. *What is NDCG?* → Normalised discounted cumulative gain: rewards putting the most relevant jobs at
    the top; 1.0 = perfect order. Precision@5 = relevant share of the top 5; MRR = 1/rank of the first relevant job.
20. *What is Cohen's kappa?* → Agreement between two graders, corrected for chance agreement.

**Design and engineering**
21. *Why FastAPI?* → Python (same language as the AI parts), fast, automatic API docs, type checking.
22. *Why React?* → Component-based UI, big ecosystem; Vite for fast builds; Tailwind for styling.
23. *Database?* → SQLite on the laptop (no setup), Postgres (Neon) online. SQLAlchemy lets the same code use both.
24. *How do you make it fast?* → Models loaded once in the background at start; indexes pre-built;
    re-ranking only top 50; results cached for 15 minutes; pages loaded lazily.
25. *How does it scale?* → Search is over pre-computed vectors (11k jobs in milliseconds). For millions
    of jobs we would use an approximate FAISS index and a job queue for re-ranking.
26. *How did you test it?* → 88 automated backend tests, 8 frontend tests, a 60-check API test, browser
    tests, CI on GitHub for every push, and an offline test with networking switched off.
27. *Security?* → Section 6.9.
28. *Why does the online version not have the AI explanation?* → Free hosting allows a 500 MB function
    and no GPU/large memory; the LLM and re-ranker do not fit. The full version runs on the laptop.

**Limitations / future work (say these yourself; it shows maturity)**
- Dictionary misses skills not in O*NET (could add NER or ESCO).
- Weights are hand-chosen (tune with graded data, learning-to-rank).
- Job data is a snapshot (add live job feeds), and the Naukri data is non-commercial only.
- Evaluation with real users and graders is in progress.
- Only English resumes.
- Explanations are slow on CPU the first time (~10–25 s).

---

## 10. Final checklist for tomorrow
- [ ] Each member can explain sections 5 and 6 (any of us can be asked anything).
- [ ] Practise the 30-second and 2-minute versions out loud.
- [ ] Run the demo once tonight with internet off.
- [ ] Do not use any number from section 4.
- [ ] Note: the README still says "ESCO + O*NET" in one line. Only O*NET is used; say O*NET.
