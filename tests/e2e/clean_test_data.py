"""Remove what the audit / smoke scripts create in the local database
(audit-*@example.com accounts and today's uploads of the sample files)."""
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
c = sqlite3.connect(ROOT / "data" / "app.db")
users = [r[0] for r in c.execute("select id from users where email like 'audit-%@example.com'")]
samples = ("two_column.pdf", "single_column_dates.pdf", "layout_table.docx", "numbered_headings.txt", "scanned.pdf",
           "x.exe", "resume_photo.jpg", "scanned_resume.pdf")
q = (f"select id from resumes where user_id in ({','.join('?' * len(users)) or 'NULL'}) or "
     f"(user_id is null and filename in ({','.join('?' * len(samples))}) and id > 9)")
res = [r[0] for r in c.execute(q, (*users, *samples))]
marks = ",".join("?" * len(res)) or "NULL"
for t in ("feedback", "ranking_runs", "roadmaps", "resume_skills", "resume_sections", "skill_labels", "eval_pool", "eval_profiles"):
    c.execute(f"delete from {t} where resume_id in ({marks})", res)
c.execute(f"delete from resumes where id in ({marks})", res)
for u in users:
    for t in ("progress", "applications"):
        c.execute(f"delete from {t} where user_id=?", (u,))
    c.execute("delete from users where id=?", (u,))
c.commit()
keep = {os.path.realpath(p) for (p,) in c.execute("select stored_path from resumes")}
gone = 0
for f in (ROOT / "data" / "uploads").rglob("*"):
    if f.is_file() and os.path.realpath(f) not in keep:
        f.unlink()
        gone += 1
print(f"removed {len(users)} test accounts, {len(res)} test resumes, {gone} files")
