# Paper vs. the real system (checklist before submission)

The paper draft was written **before** the system was built. Many numbers in it are
placeholders and several methods it describes were built differently or not at all.
**Do not submit until every row below is fixed.** Status on 2026-12-04, at commit `96e1bc2`.

Legend: **Fix text now** = the system is done, only the paper text must change ·
**After evaluation** = needs the team's grading / rating results ·
**Decide** = build it, or remove it from the paper.

## 1. Data

| Paper says | Real system | Action |
|---|---|---|
| 3,412 job postings from "a public data dump" | **11,116** postings: 1,444 + 3,672 from two Hugging Face datasets (CC BY 4.0, mostly US/EU, 2026) and 6,000 Indian posts from Naukri (CC BY-NC 4.0, 2019–2024; 3,600 entry level) | Fix text now (name the datasets and licences; say Naukri is non-commercial) |
| 8 job families; web 572, data analysis 512, QA 298 | **9** families: software eng. 6,141 · product & design 716 · data analysis 687 · data science & ML 662 · web 1,023 · devops & cloud 614 · QA 524 · data eng. 468 · security 281 | Fix text now |
| Trends: Jan–Jun 2026, "LLM/gen AI 6.2% → 9.7% (+56%)", "dbt 24% → 31%", resampling 92%, Spearman 0.97 | Only ~45% of posts have a date and most are Jun–Sep 2026. The app compares 3 equal-size periods of dated posts. Real result (all tech jobs): Computer Science +11 pts, AI +9, DevOps +5, CI/CD +4; AWS −5, React −5 | Fix text now: **delete the invented trend numbers**, describe the equal-period method, use the real values (`GET /api/market/trends`) |
| Re-embedding all postings takes 41 s on the GPU | ~7.5 minutes on the laptop CPU for 11,116 jobs (`scripts/reextract_skills.py` log) | Fix text now |

## 2. Hardware and models

| Paper says | Real system | Action |
|---|---|---|
| Laptop with RTX 2050 (4 GB) GPU; "memory manager keeps one model on the GPU"; LLM in a separate process | Runs **CPU only** (Intel laptop). No memory manager. Ollama runs the LLM as its own service; the app calls it over HTTP and allows **one model call at a time** | Fix text now (CPU-only is a stronger "limited hardware" story) |
| Qwen2.5-3B-Instruct, 4-bit NF4 (QLoRA-style) | `qwen2.5:3b` through Ollama (its default 4-bit GGUF quantisation, not NF4) | Fix text now; drop the QLoRA citation unless still needed |
| LLM **reranks the top 20** and rewrites explanations; "nine ranking setups" incl. `llm` | The LLM **only writes the "Why this job" text** from facts the system computed (score, skills you have, missing skills, level). It does not rerank | Decide: remove the `llm` ranking row, or build an LLM rerank config and evaluate it |
| Compared MPNet and TF-IDF | Not implemented. Ranking configs: keywords, bm25, minilm, hybrid, hybrid_skills, rerank, **final** | Decide: add `tfidf` + `mpnet` configs (≈half a day), or remove them from Tables 2–3 |
| "Three front ends use the same FastAPI service" | One React web app (plus the API) | Fix text now |

## 3. Resume parsing and skills

| Paper says | Real system | Action |
|---|---|---|
| OCR chosen by a "brightness check" | A PDF with almost no text layer but with images is treated as a scan → pages rendered at 300 dpi → Tesseract word boxes → column gap found → read left column then right. Phone photos (JPG/PNG) too | Fix text now |
| "Only 2 of 8 scanned resumes parsed correctly" | Not measured on real scans yet (the synthetic scan and photo now parse fully) | After evaluation (put real scans in the evaluation set) |
| Dictionary of 13,900 ESCO + 2,600 O*NET names, **plus a spaCy NER model**, merged | **O*NET 31.0 only** (7,603 skills after blocking), longest-match dictionary with common-word checks; **no ESCO, no NER** | Decide: remove NER/ESCO from the paper (simplest), or add them and evaluate |
| 127 hand-written short forms | `data/taxonomy/aliases.yaml`: ~50 custom skills, hand aliases, plus **blocked names** found in reviews ("Multitask", "FSA", "presentation"...) | Fix text now; the review of false matches is a good point for Error Analysis |
| Strict **span-level** F1 0.906 on 2,036 mentions / 60 resumes; Table 1 (dictionary vs NER vs combined); two-column fix +4.1 F1; κ = 0.83 | The evaluation tool labels skills **per resume** (correct / wrong / missed) → **skill-level** precision, recall, F1; κ between annotators | After evaluation; change "span" to "skill-level" everywhere; remove the NER rows of Table 1 unless NER is built |

## 4. Ranking

| Paper says | Real system | Action |
|---|---|---|
| s = 0.45·semantic + 0.35·skills + 0.15·seniority + 0.05·recency, "tuned on ten test profiles" | Same weights, but they were **not tuned** | Fix text now ("chosen by hand"), or tune on held-out profiles after evaluation |
| Cross-encoder rescores top 50 | Same, **blended 50/50** with the first-stage score | Fix text now (mention the blend) |
| — | New in the app: old posts ×0.92 / ×0.85, no repeated jobs and max 2 per company, English posts only, optional "hide older posts" | Fix text now; the `final` row of the table measures them |
| NDCG@10 0.658 / 0.687 / 0.692, P@5, MRR, top-1 29/45 → 36/45, McNemar p = 0.039, CI values, error-analysis shares (34% / 28% / 21% / 17%), career-changer drop | **None of these exist yet** | After evaluation: `uv run python scripts/evaluate.py` writes all of them to `data/eval/report.md` |
| One annotator graded all 2,700 pairs; second annotator 20%, 81% agreement | Plan: ≥ 2 graders per resume, Cohen's κ in the report | After evaluation (describe what the team really did) |

## 5. Roadmap and explanations

| Paper says | Real system | Action |
|---|---|---|
| "The LLM writes why a skill is important" | Roadmap reasons are written from the data ("Asked in 27% of Data Analysis jobs. Learn it before …") | Fix text now |
| Fake resources: 7/214 (3.3%) with free generation vs 0/214 with the checked list | Only the checked list exists: **125 verified links** for 130 skills (`scripts/check_links.py`). The "free generation" experiment was never run | Decide: run it now that Ollama works (ask the model for resources on ~200 roadmap steps, check them by hand), or delete the 3.3% claim |
| Three raters, 30 profiles, 214 steps: 87.9% useful, 91.3% in order, κ = 0.71 | Not done | After evaluation (rater study) |
| Explanations rated 3.4 (template) vs 4.2 (LLM) | Not done; both kinds now exist in the app | After evaluation (3 raters × ~45 jobs; easy now) |

## 6. Speed table (Table 5)

All GPU numbers must be replaced with CPU numbers. Measured on this laptop (Dec 2026):

| Step | Time |
|---|---|
| Parse + skills (PDF) | ~10–25 ms; OCR scan/photo ~0.5–1 s |
| Recommendations, first stage (BM25 + MiniLM + skills) | ~0.13 s |
| + cross-encoder on top 50 | +2.5–6 s |
| Same search again (cache) | ~0.02 s |
| LLM "Why this job" (qwen2.5:3b, CPU) | ~10–25 s first time; written in the background for the top 3 jobs, then instant |

Remove "Peak GPU memory". Re-measure on the final machine before submission.

## 7. Not in the paper yet (worth one short section)

Readiness score per role, what-if simulator, week-by-week study plan with calendar export,
interview practice (63 checked questions), role comparison, application tracker, PDF report,
privacy (private resumes, secret keys for uploads without an account, rate limits, delete
account), Indian entry-level data, OCR for photos.

## 8. Small fixes

- Introduction: "[SOURCE NEEDED]" after the keyword-filter claim — find a citation or rephrase.
- Every author must re-check the text is in their own words before submission (we discussed
  AI-writing detectors earlier: disclose AI help as the venue requires).
