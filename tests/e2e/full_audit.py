"""Full click-through audit of the React app against the live backend.

    uv run --with websocket-client python tests/e2e/full_audit.py
Prints one line per check (OK / BAD), unexpected HTTP errors and JS errors.
Creates one throwaway account (audit-*@example.com).
"""
import base64
import json
import os
import subprocess
import tempfile
import time
import urllib.request
import uuid

import websocket

B = "http://localhost:5173"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
os.makedirs(OUT, exist_ok=True)
PORT = 9350
DL = tempfile.mkdtemp()
chrome = subprocess.Popen(["chromium", "--headless=new", "--no-sandbox", "--hide-scrollbars", f"--remote-debugging-port={PORT}",
                           "--remote-allow-origins=*", f"--user-data-dir={tempfile.mkdtemp()}", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(60):
    try:
        page = next(t for t in json.loads(urllib.request.urlopen(f"http://localhost:{PORT}/json").read()) if t["type"] == "page"); break
    except Exception:
        time.sleep(0.2)
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=180)
n = 0
js_errors, http_errors, results = [], [], []
EXPECTED_4XX = {(401, "/api/auth/login")}  # login with the deleted account, on purpose


def cmd(method, **params):
    global n
    n += 1
    ws.send(json.dumps({"id": n, "method": method, "params": params}))
    while True:
        m = json.loads(ws.recv())
        meth = m.get("method")
        if meth == "Runtime.exceptionThrown":
            js_errors.append(m["params"]["exceptionDetails"].get("exception", {}).get("description", "?")[:200])
        elif meth == "Runtime.consoleAPICalled" and m["params"]["type"] == "error":
            js_errors.append("console: " + " ".join(str(a.get("value", a.get("description", "")))[:150] for a in m["params"]["args"]))
        elif meth == "Network.responseReceived":
            r = m["params"]["response"]
            if r["status"] >= 400 and "/api/" in r["url"]:
                path = r["url"].split("5173")[-1]
                if not any(r["status"] == s and f in path for s, f in EXPECTED_4XX):
                    http_errors.append(f"{r['status']} {path[:120]}")
        if m.get("id") == n:
            return m.get("result", {})


def js(expr):
    res = cmd("Runtime.evaluate", expression=f"(async()=>{{{expr}}})()", returnByValue=True, awaitPromise=True)
    return res.get("result", {}).get("value")


def wait(cond, timeout=20):
    t = time.time()
    while time.time() - t < timeout:
        if js(f"try {{ return !!({cond}); }} catch(e) {{ return false; }}"):
            return True
        time.sleep(0.3)
    return False


def ok(label, cond, detail=""):
    results.append((bool(cond), label))
    print(("OK  " if cond else "BAD ") + label + ("" if cond else f"   [{detail}]"))


def click(text, scope="body", exact=False):
    t = json.dumps(text)
    m = f"x.textContent.trim()==={t}" if exact else f"x.textContent.trim().startsWith({t})"
    return js(f"const x=[...document.querySelectorAll({json.dumps(scope + ' button, ' + scope + ' a')})].find(x=>{m} && x.offsetParent!==null); if(!x) return false; x.click(); return true;")


def shot(name):
    open(os.path.join(OUT, name + ".png"), "wb").write(base64.b64decode(cmd("Page.captureScreenshot", format="png")["data"]))


def size(w, h):
    cmd("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=w < 700)


def nav(page):
    js(f"location.hash = '#/{page}'")
    time.sleep(0.8)


def h1():
    return js("return document.querySelector('h1')?.textContent || ''")


def set_input(selector, value):
    js(f"""const el=document.querySelector({json.dumps(selector)}); const proto=el.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:el.tagName==='SELECT'?HTMLSelectElement.prototype:HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto,'value').set.call(el,{json.dumps(value)}); el.dispatchEvent(new Event(el.tagName==='SELECT'?'change':'input',{{bubbles:true}}));""")


def upload(path):
    wait("document.querySelector('input[type=file]')", 10)
    time.sleep(0.5)
    doc = cmd("DOM.getDocument")["root"]["nodeId"]
    node = cmd("DOM.querySelector", nodeId=doc, selector="input[type=file]")["nodeId"]
    cmd("DOM.setFileInputFiles", nodeId=node, files=[os.path.abspath(path)])


cmd("Page.enable"); cmd("Runtime.enable"); cmd("Network.enable"); cmd("DOM.enable")
cmd("Browser.setDownloadBehavior", behavior="allow", downloadPath=DL)
size(1440, 900)

# ---------------- landing ----------------
cmd("Page.navigate", url=B + "/")
ok("landing loads", wait("document.querySelector('h1')?.textContent.includes('Find the jobs')"))
ok("landing: live role cards", wait("document.querySelectorAll('#roles button').length >= 18"))
ok("landing: stats show 11,116 jobs", wait("document.body.innerText.includes('11,116')"))
for label, target in [("How it works", "how"), ("Roles", "roles"), ("Features", "features"), ("Matches", "matches"), ("FAQ", "faq")]:
    top = js(f"const x=[...document.querySelectorAll('header button')].find(b=>b.textContent.trim()==={json.dumps(label)}); x.click(); await new Promise(r=>setTimeout(r,1500)); return Math.round(document.getElementById('{target}').getBoundingClientRect().top) + 0")
    ok(f"landing nav '{label}' scrolls to its section", top is not None and -50 < top < 200, top)
js("document.getElementById('how').scrollIntoView()"); time.sleep(0.5)
js("[...document.querySelectorAll('#how button[aria-label^=\"Step 3\"], #how button[aria-label^=\"3:\"]')].find(b=>b.offsetParent)?.click()"); time.sleep(2)
ok("landing: ring dot jumps to step 3", js("return document.querySelector('#how .sticky h3')?.textContent") == "Rank jobs", js("return document.querySelector('#how .sticky h3')?.textContent"))
js("document.getElementById('faq').scrollIntoView()"); time.sleep(0.8)
click("Where do the jobs come from?", "#faq"); time.sleep(0.8)
ok("landing: FAQ opens an answer", js("return document.querySelector('#faq').innerText.includes('Naukri')"))
ok("landing: dark/light toggle", js("document.querySelector('[aria-label=\"Switch to dark mode\"]').click(); await new Promise(r=>setTimeout(r,600)); const d=document.documentElement.dataset.theme; document.querySelector('[aria-label=\"Switch to light mode\"]').click(); return d") == "dark")
shot("01-landing")

# ---------------- anonymous upload ----------------
click("Upload your resume")
ok("landing CTA opens Upload", wait("location.hash === '#/upload'"))
upload("data/samples/two_column.pdf")
ok("upload shows reading steps", wait("document.querySelectorAll('main ol li').length === 4", 5))
ok("upload finishes with skills", wait("document.body.innerText.includes('Skills we found')", 30))
ok("resume kept with secret key", js("return !!JSON.parse(localStorage.getItem('careerai.resume')||'{}').access_key"))
shot("02-upload")

# a phone photo of a resume goes through OCR
nav("upload")
upload("data/samples/resume_photo.jpg")
ok("photo resume read with OCR", wait("document.body.innerText.includes('Read with OCR') && document.body.innerText.includes('Skills we found')", 30))
ok("photo resume skills found", js("return ['Python','SQL'].every(s=>document.querySelector('main').innerText.includes(s))"))
upload("data/samples/two_column.pdf")
wait("!document.body.innerText.includes('Read with OCR')", 30)

nav("dashboard")
ok("dashboard hero", wait("document.querySelector('h1')?.textContent.includes('ready for')", 20), h1())
ok("dashboard stats", wait("document.body.innerText.includes('Resume health')"))
shot("03-dashboard")

nav("jobs")
ok("jobs load", wait("document.querySelectorAll('main article, main .grid > div.flex-col').length >= 5", 60))
n_all = js("return document.querySelectorAll('main .grid > div.flex-col').length")
set_input("select[aria-label=Where]", "IN"); time.sleep(0.5)
ok("jobs: India + remote filter", wait("[...document.querySelectorAll('main .grid > div.flex-col')].length >= 5", 60))
js("document.querySelector('[title=List]').click()"); time.sleep(0.5)
ok("jobs: list view", js("return !document.querySelector('main .grid.md\\\\:grid-cols-2')"))
js("document.querySelector('[title=Grid]').click()"); time.sleep(0.5)
click("Check my fit", "main")
ok("fit drawer opens", wait("document.body.innerText.includes('Resume check')", 15))
ok("fit drawer: why-this-job text (AI or summary)", wait("document.body.innerText.toLowerCase().includes('why this job') && /AI · |SUMMARY|Summary/.test(document.body.innerText) && !document.body.innerText.includes('Writing your explanation')", 60))
js("document.querySelector('[aria-label=Close]').click()"); time.sleep(0.6)
js("document.querySelector('main .grid > div.flex-col button.text-left').click()")
ok("job drawer opens", wait("document.body.innerText.includes('Source dataset')", 15))
js("document.querySelector('[aria-label=Close]').click()"); time.sleep(0.6)
click("Save", "main", exact=True); time.sleep(0.8)
ok("save without account asks to log in", js("return document.body.innerText.includes('Welcome back') || document.body.innerText.includes('Create your account')"))
js("document.querySelector('.fixed.inset-0')?.click()"); time.sleep(0.5)
js("document.querySelector('[title=\"Good suggestion\"]')?.click()"); time.sleep(0.8)
ok("thumbs up saves", js("return document.querySelector('[title=\"Good suggestion\"]')?.className.includes('emerald') || document.querySelector('[title=\"Good suggestion\"]')?.className.includes('bg-')"))
set_input("select[aria-label=Where]", ""); time.sleep(0.3)
shot("04-jobs")

nav("roadmap")
ok("roadmap loads", wait("document.body.innerText.includes('What if I learn')", 20), h1())
js("document.querySelector('main input[type=checkbox]')?.click()"); time.sleep(1.2)
ok("roadmap what-if changes", js("return /\\+\\d+/.test(document.querySelector('main').innerText)"))
shot("05-roadmap")

nav("plan")
ok("study plan weeks", wait("document.querySelectorAll('main ol > li').length > 0", 20))
set_input("input[type=range]", "14"); time.sleep(1.5)
ok("plan slider changes weeks", wait("document.body.innerText.includes('14')"))
click("Add to calendar", "main"); time.sleep(1.5)
ok("calendar file downloads", any(f.endswith(".ics") for f in os.listdir(DL)), os.listdir(DL))

nav("interview")
ok("interview cards", wait("document.querySelector('[aria-label=\"Show answer points\"]')", 20))
js("document.querySelector('[aria-label=\"Show answer points\"]').click()"); time.sleep(0.8)
click("I knew it", "main", exact=True); time.sleep(0.4)
ok("interview mark counts", js("return [...document.querySelectorAll('main .grid-cols-3 p.text-3xl')][1]?.textContent") == "1")

nav("progress")
ok("progress asks to log in (anonymous)", wait("document.body.innerText.includes('Log in to track your progress')"))
nav("applications")
ok("applications asks to log in", wait("document.body.innerText.includes('Log in to use the tracker')"))
nav("market")
ok("market + trends", wait("document.body.innerText.includes('Skills on the rise') && document.querySelectorAll('.spark').length > 0", 20))
nav("compare")
ok("compare summary", wait("document.body.innerText.includes('closer to') || document.body.innerText.includes('equally ready')", 20))
js("document.querySelector('[title=Swap]').click()"); time.sleep(1)
nav("evaluation")
ok("evaluation asks for grader mode", wait("document.body.innerText.includes('Grader mode')"))
click("Grader mode", "body", exact=True); time.sleep(0.6)
set_input(".fixed input", "Audit Grader"); click("Start grading", ".fixed"); time.sleep(2)
ok("grader mode opens evaluation tools", wait("document.body.innerText.includes('Grading as Audit Grader') && document.querySelector('main h1')", 10), h1())
js("[...document.querySelectorAll('button')].find(b=>b.title==='Stop grading')?.click()")

nav("report")
ok("report ready", wait("[...document.querySelectorAll('button')].some(b=>b.textContent.includes('Download PDF') && !b.disabled)", 40))
pdf = cmd("Page.printToPDF", printBackground=True, preferCSSPageSize=True)["data"]
open(os.path.join(OUT, "report.pdf"), "wb").write(base64.b64decode(pdf))
ok("report PDF has pages", len(base64.b64decode(pdf)) > 20000)
click("Back to app"); time.sleep(0.8)

# ---------------- sign up, claim, learn, save, log out, log in ----------------
email = f"audit-{uuid.uuid4().hex[:6]}@example.com"
nav("signup")
ok("signup page", wait("document.body.innerText.includes('Create your')"))
set_input("input[autocomplete=name]", "Audit Student")
set_input("input[type=email]", email)
set_input("input[type=password]", "audit-pass-123")
ok("save-resume checkbox offered", js("return document.body.innerText.includes('to my account')"))
js("document.querySelector('form button[type=submit]').click()")
ok("signup logs in", wait("location.hash === '#/dashboard'", 15), js("return location.hash + ' ' + (document.querySelector('[role=alert]')?.textContent||'')"))
ok("resume claimed to account", wait("JSON.parse(localStorage.getItem('careerai.resume')||'{}').owned === true", 10))
nav("roadmap"); wait("document.body.innerText.includes('What if I learn')", 20)
before = js("return document.querySelector('main [class*=text-]')?.innerText")
learn = js("const b=[...document.querySelectorAll('main button')].find(b=>/learned/i.test(b.textContent)); if(!b) return false; b.click(); return true;")
time.sleep(1.5)
ok("mark learned on roadmap", learn)
nav("jobs"); wait("document.querySelectorAll('main .grid > div.flex-col').length >= 3", 60)
click("Save", "main", exact=True)
ok("save job to tracker", wait("[...document.querySelectorAll('main button')].some(b=>b.textContent.trim()==='Saved')", 10))
nav("applications")
ok("tracker shows saved job", wait("document.querySelectorAll('article[draggable]').length === 1", 10))
set_input("article select", "interview"); time.sleep(1)
ok("move card to Interview", js("return [...document.querySelectorAll('section header')].find(h=>h.textContent.startsWith('Interview'))?.querySelector('span')?.textContent") == "1")
nav("progress")
ok("progress shows learned skill", wait("document.querySelector('main svg') || document.body.innerText.includes('learned')", 10))
shot("06-progress")
js("[...document.querySelectorAll('button')].find(b=>b.title==='Log out')?.click()")
ok("logout goes home", wait("document.querySelector('h1')?.textContent.includes('Find the jobs')", 10))
ok("private resume forgotten on logout", js("return !localStorage.getItem('careerai.resume') || localStorage.getItem('careerai.resume')==='null'"))
nav("login")
set_input("input[type=email]", email); set_input("input[type=password]", "audit-pass-123")
js("document.querySelector('form button[type=submit]').click()")
ok("login again", wait("location.hash === '#/dashboard'", 15))
ok("saved resume opens again after login", wait("JSON.parse(localStorage.getItem('careerai.resume')||'{}').owned === true", 10))
nav("applications")
ok("tracker remembers the job", wait("document.querySelectorAll('article[draggable]').length === 1", 10))
click("Log in", "main")  # no-op if hidden

# ---------------- delete resume, then delete account ----------------
nav("upload"); wait("document.body.innerText.includes('Skills we found')", 15)
js("window.confirm = () => true")
click("Delete", "main", exact=True)
ok("delete resume clears it", wait("!document.body.innerText.includes('Skills we found')", 10))
js("document.querySelector('[aria-label=\"Account menu\"]').click()"); time.sleep(0.5)
click("Delete my account", "body"); time.sleep(0.5)
set_input(".fixed input[type=password]", "audit-pass-123")
click("Delete everything", ".fixed")
ok("delete account logs out", wait("document.querySelector('h1')?.textContent.includes('Find the jobs')", 15))
nav("login"); set_input("input[type=email]", email); set_input("input[type=password]", "audit-pass-123")
js("document.querySelector('form button[type=submit]').click()"); time.sleep(2)
ok("deleted account cannot log in", js("return document.querySelector('[role=alert]')?.textContent.includes('Wrong')"))

# ---------------- dark mode + mobile sweep ----------------
js("document.documentElement.dataset.theme='dark'; localStorage.setItem('careerai.theme','dark')")
for p in ["dashboard", "jobs", "roadmap", "plan", "interview", "applications", "market", "compare"]:
    nav(p); time.sleep(2.5)
    low = js("""const bg=getComputedStyle(document.body).backgroundColor; const h=document.querySelector('main h1, h1'); const c=h?getComputedStyle(h).color:''; return bg+' | '+c""")
    shot(f"dark-{p}")
    ok(f"dark mode readable: {p}", low and "rgb(19, 18, 16)" in low and "rgb(22, 22, 22)" not in low.split("|")[1], low)
js("document.documentElement.dataset.theme='light'; localStorage.setItem('careerai.theme','light')")
size(390, 844)
for p in ["", "login", "dashboard", "jobs", "roadmap", "plan", "interview", "applications", "market", "compare", "upload", "progress"]:
    nav(p); time.sleep(2.5)
    w = js("return [document.documentElement.scrollWidth, innerWidth]")
    ok(f"mobile no sideways scroll: /{p}", w and w[0] <= w[1], w)
    if p in ("dashboard", "jobs", "applications"):
        shot(f"mobile-{p or 'home'}")

print(f"\n{sum(1 for r in results if r[0])}/{len(results)} checks OK")
print("JS errors:", js_errors or "none")
print("Unexpected API errors:", http_errors or "none")
print("AUDIT_EMAIL", email)
ws.close(); chrome.terminate()
