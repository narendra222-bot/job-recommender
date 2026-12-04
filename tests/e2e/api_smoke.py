"""Call every API endpoint against the running backend (real data) and report status + time."""
import json
import time
import urllib.error
import urllib.request
import uuid

B = __import__("os").environ.get("API_BASE", "http://localhost:8000")
def call(method, path, body=None, token=None, form=None):
    h = {"Authorization": f"Bearer {token}"} if token else {}
    data = None
    if body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    if form is not None:
        boundary = uuid.uuid4().hex; name, content, ctype = form
        data = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: {ctype}\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
        h["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    req = urllib.request.Request(B + path, data=data, method=method, headers=h)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            code, out = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, out = e.code, e.read()
    ms = (time.time() - t) * 1000
    try: out = json.loads(out) if out else None
    except ValueError: pass
    return code, ms, out
rows = []
def check(label, method, path, expect=200, **kw):
    code, ms, out = call(method, path, **kw)
    ok = code == expect
    rows.append((ok, label, code, ms))
    print(f"{'OK ' if ok else 'BAD'} {code} {ms:7.0f} ms  {label}" + ("" if ok else f"  -> {str(out)[:160]}"))
    return out

check("health", "GET", "/api/health")
email = f"audit-{uuid.uuid4().hex[:6]}@example.com"
tok = check("register", "POST", "/api/auth/register", 201, body={"email": email, "name": "Audit Student", "password": "audit-pass-1"})["token"]
check("register duplicate", "POST", "/api/auth/register", 409, body={"email": email, "name": "A", "password": "audit-pass-1"})
check("login wrong password", "POST", "/api/auth/login", 401, body={"email": email, "password": "nope"})
check("login", "POST", "/api/auth/login", body={"email": email, "password": "audit-pass-1"})
check("me", "GET", "/api/auth/me", token=tok)
check("me without token", "GET", "/api/auth/me", 401)
uploads = {}
for f, ct in [("two_column.pdf", "application/pdf"), ("single_column_dates.pdf", "application/pdf"), ("layout_table.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
              ("numbered_headings.txt", "text/plain"), ("scanned.pdf", "application/pdf")]:
    out = check(f"upload {f}", "POST", "/api/resumes", 201, token=tok, form=(f, open(f"data/samples/{f}", "rb").read(), ct))
    if isinstance(out, dict) and "id" in out:
        uploads[f] = out
        print(f"      skills={len(out['skills'])} sections={len(out['sections'])} warnings={out.get('warnings')}")
check("upload .exe rejected", "POST", "/api/resumes", 400, token=tok, form=("x.exe", b"MZ....", "application/octet-stream"))
rid = uploads["two_column.pdf"]["id"]
check("resume", "GET", f"/api/resumes/{rid}", token=tok)
check("resume private to owner (anon)", "GET", f"/api/resumes/{rid}", 404)
check("debug", "GET", f"/api/resumes/{rid}/debug", token=tok)
ready = check("readiness", "GET", f"/api/resumes/{rid}/readiness", token=tok)
fam = ready["best_fit"]
check("families", "GET", "/api/families")
check("jobs list", "GET", "/api/jobs?limit=5")
check("market", "GET", "/api/market")
check("market family", "GET", f"/api/market?family={fam}")
check("trends", "GET", "/api/market/trends")
check("trends family", "GET", f"/api/market/trends?family={fam}")
recs = check("recommendations (no rerank)", "GET", f"/api/resumes/{rid}/recommendations?k=15&rerank=false", token=tok)
check("recommendations (rerank)", "GET", f"/api/resumes/{rid}/recommendations?k=15&rerank=true", token=tok)
check("recommendations India", "GET", f"/api/resumes/{rid}/recommendations?k=15&country=IN&rerank=false", token=tok)
check("recommendations family+remote", "GET", f"/api/resumes/{rid}/recommendations?k=10&family={fam}&remote_only=true&rerank=false", token=tok)
jid = recs["results"][0]["job_id"]
check("job", "GET", f"/api/jobs/{jid}")
check("job 404", "GET", "/api/jobs/99999999", 404)
check("gaps", "GET", f"/api/resumes/{rid}/gaps?family={fam}", token=tok)
road = check("roadmap", "GET", f"/api/resumes/{rid}/roadmap?family={fam}", token=tok)
check("plan", "GET", f"/api/resumes/{rid}/plan?family={fam}&hours=6", token=tok)
check("interview", "GET", f"/api/resumes/{rid}/interview?family={fam}", token=tok)
check("whatif", "GET", f"/api/resumes/{rid}/whatif?family={fam}", token=tok)
check("whatif skills", "GET", f"/api/resumes/{rid}/whatif?family={fam}&skills={road['steps'][0]['skill_id']}", token=tok)
check("match", "GET", f"/api/resumes/{rid}/match/{jid}", token=tok)
check("explain", "GET", f"/api/resumes/{rid}/explain/{jid}", token=tok)
check("catalogue stats", "GET", "/api/catalogue/stats")
check("bad family", "GET", f"/api/resumes/{rid}/roadmap?family=astronaut", 400, token=tok)
check("feedback thumb", "POST", "/api/feedback", body={"resume_id": rid, "job_id": jid, "kind": "thumb", "value": 1}, token=tok)
check("feedback list", "GET", f"/api/resumes/{rid}/feedback", token=tok)
check("feedback export", "GET", "/api/feedback/export")
check("my resumes", "GET", "/api/me/resumes", token=tok)
check("progress set", "PUT", "/api/me/progress", body={"skill": road["steps"][0]["skill_id"], "done": True, "family": fam}, token=tok)
check("progress", "GET", "/api/me/progress", token=tok)
check("timeline", "GET", f"/api/me/timeline?family={fam}", token=tok)
r2 = check("readiness after learning", "GET", f"/api/resumes/{rid}/readiness", token=tok)
b = next(x for x in ready["roles"] if x["family"] == fam)["score_with_progress"]; a = next(x for x in r2["roles"] if x["family"] == fam)["score_with_progress"]
print(f"      readiness {b} -> {a}")
check("save application", "PUT", f"/api/me/applications/{jid}", body={"status": "applied", "note": "test"}, token=tok)
check("applications", "GET", "/api/me/applications", token=tok)
check("delete application", "DELETE", f"/api/me/applications/{jid}", 204, token=tok)
anon = check("anonymous upload", "POST", "/api/resumes", 201, form=("two_column.pdf", open("data/samples/two_column.pdf", "rb").read(), "application/pdf"))
check("anonymous resume without key -> 404", "GET", f"/api/resumes/{anon['id']}", 404)
def call_key(path, key):
    req = urllib.request.Request(B + path, headers={"X-Resume-Key": key})
    with urllib.request.urlopen(req, timeout=60) as r: return r.status
code = call_key(f"/api/resumes/{anon['id']}", anon["access_key"]); rows.append((code == 200, "anonymous resume with key", code, 0)); print("OK " if code == 200 else "BAD", code, "anonymous resume with key")
code = call_key(f"/api/resumes/{anon['id']}/recommendations?k=3&rerank=false", anon["access_key"]); rows.append((code == 200, "anon recs with key", code, 0)); print("OK " if code == 200 else "BAD", code, "anon recommendations with key")
check("claim without key -> 404", "POST", f"/api/me/resumes/{anon['id']}/claim", 404, token=tok)
req = urllib.request.Request(B + f"/api/me/resumes/{anon['id']}/claim", method="POST", headers={"Authorization": f"Bearer {tok}", "X-Resume-Key": anon["access_key"]})
code = urllib.request.urlopen(req, timeout=60).status; rows.append((code == 200, "claim with key", code, 0)); print("OK " if code == 200 else "BAD", code, "claim with key")
check("claimed resume now private", "GET", f"/api/resumes/{anon['id']}", 404)
check("skills search", "GET", "/api/skills/search?q=pyth")
check("skills extract", "POST", "/api/skills/extract", body={"text": "I used Python, SQL and React."})
check("eval profiles", "GET", "/api/eval/profiles")
bad = [r for r in rows if not r[0]]
slow = [r for r in rows if r[3] > 3000]
print(f"\n{len(rows) - len(bad)}/{len(rows)} OK; slow (>3 s): {[(r[1], round(r[3])) for r in slow]}")
print("AUDIT_USER", email)
