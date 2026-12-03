# Grading guide for the CareerAI evaluation

This is how we measure whether CareerAI's job matches are good. The numbers in our
paper (NDCG, precision, MRR, skill F1) come only from this grading, so please follow
the steps carefully. Plan about **1–2 hours** per grader for 10 resumes.

## What we need

| What | How many | Who |
|---|---|---|
| Real student resumes | **~45** (at least 30) | Everyone collects ~9 |
| Graders | **at least 2 per resume** | All 5 team members |
| Skill labels | same 45 resumes | 1–2 people |

## Step 1 – Collect resumes (with permission)

1. Ask classmates, juniors and friends for their resume (PDF or DOCX, a photo is fine too).
2. **Ask clearly**: "We will use your resume only to test our college project. It will not be shared."
   Only use a resume if the person says yes.
3. Before uploading, you may remove the phone number and home address. Keep the skills,
   projects, education and experience as they are.
4. Try to get a **mix**: CSE / IT / ECE / others, data, web, software, testing, design,
   first-years to final-years. Do not pick only strong resumes.
5. Save them in a shared folder named `eval-resumes/` with file names like `r01.pdf`, `r02.pdf`.
   Do **not** put this folder on GitHub.

## Step 2 – Add a resume to the evaluation set (one person does this)

1. Open the app **without logging in** (log out first).
2. Click **Grader mode** (top bar), enter your name and the **team password**.
3. Go to **Upload resume** and upload `r01.pdf`.
4. Go to **Evaluation** and click **Add current resume** (keep the suggested role unless it is clearly wrong).
5. Repeat for every resume.

## Step 3 – Grade the jobs (every grader)

1. Open the app, click **Grader mode**, enter **your own name** and the team password.
2. Go to **Evaluation**. Pick a resume. You will see about **60 jobs in random order, without scores**.
3. For each job, read the title, level and the first lines of the description, then give a grade:

| Grade | Meaning | Example (data-analysis student) |
|---|---|---|
| **3 – Strong match** | They could apply today and have a real chance | "Junior Data Analyst – SQL, Excel, Power BI" |
| **2 – Possible match** | Right field, but 1–2 important skills are missing or the level is a bit high | "Data Analyst – needs Tableau and 2 years" |
| **1 – Nearby field** | Related area but a different role | "Data Engineer – Spark, Airflow" |
| **0 – Not related** | Wrong field or far too senior | "Senior Java Architect", "Sales Manager" |

Rules:
- **Grade on your own.** Do not discuss grades with other graders until everyone is done.
- Judge the job against **this student's resume**, not against what you would want.
- Seniority matters: a "Senior / 8+ years" job is at most **1** for a fresher.
- Not sure between two grades? Pick the **lower** one.
- If a job post is broken or empty, give **0**.

## Step 4 – Label skills (1–2 people)

1. In **Evaluation**, open a resume's **Skills** tab.
2. For every skill the system found, mark **correct** or **wrong** (wrong = not really a skill of
   this student, e.g. a word that was misread).
3. Add skills the system **missed** (type the name and pick it from the list).

## Step 5 – Tell Narendra when done

He runs `uv run python scripts/evaluate.py`, which writes `data/eval/report.md` with the
numbers for the paper (and agreement between graders, Cohen's kappa).

## Privacy checklist

- [ ] Every resume owner said yes
- [ ] Resumes uploaded **without** logging in (evaluation resumes must not be in a personal account)
- [ ] No resumes in GitHub, WhatsApp groups or public drives
- [ ] Delete the shared folder after the paper is accepted
