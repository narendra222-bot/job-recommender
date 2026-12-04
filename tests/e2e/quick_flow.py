"""E2E for the real React app (Nova theme) against the live backend."""
import base64
import json
import os
import subprocess
import tempfile
import time
import urllib.request

import websocket

B = "http://localhost:5173"
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
os.makedirs(SHOTS, exist_ok=True)
PORT = 9339
chrome = subprocess.Popen(["chromium", "--headless=new", "--no-sandbox", "--disable-gpu", f"--remote-debugging-port={PORT}", "--remote-allow-origins=*",
                           f"--user-data-dir={tempfile.mkdtemp()}", "--hide-scrollbars", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(50):
    try: page = next(t for t in json.loads(urllib.request.urlopen(f"http://localhost:{PORT}/json").read()) if t["type"] == "page"); break
    except Exception: time.sleep(0.2)
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=90); n = 0; errors = []
def cmd(m, **p):
    global n; n += 1; ws.send(json.dumps({"id": n, "method": m, "params": p}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("method") == "Runtime.exceptionThrown": errors.append(msg["params"]["exceptionDetails"].get("exception", {}).get("description", "?")[:200])
        if msg.get("method") == "Runtime.consoleAPICalled" and msg["params"]["type"] == "error": errors.append("console: " + str(msg["params"]["args"][0].get("value", ""))[:200])
        if msg.get("method") == "Log.entryAdded" and msg["params"]["entry"]["level"] == "error": errors.append("log: " + msg["params"]["entry"]["text"][:160] + " " + msg["params"]["entry"].get("url", ""))
        if msg.get("id") == n: return msg.get("result", {})
js = lambda e: cmd("Runtime.evaluate", expression=f"(()=>{{{e}}})()", returnByValue=True, awaitPromise=True).get("result", {}).get("value")
def shot(name, full=False):
    if full:
        h = js("return document.documentElement.scrollHeight")
        for y in range(0, h, 600): js(f"scrollTo(0,{y})"); time.sleep(0.25)
        js("scrollTo(0,0)"); time.sleep(1)
        cmd("Emulation.setDeviceMetricsOverride", width=1440, height=min(h, 14000), deviceScaleFactor=1, mobile=False); time.sleep(1.5)
    open(os.path.join(SHOTS, f"{name}.png"), "wb").write(base64.b64decode(cmd("Page.captureScreenshot", format="png")["data"]))
    if full: cmd("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
click = lambda text, sel="button": js(f"const e=[...document.querySelectorAll({sel!r})].find(x=>x.textContent.trim().startsWith({text!r})); if(!e) return 'MISSING'; e.click(); return 'ok'")
h1 = lambda: js("return document.querySelector('h1')?.textContent")
cmd("Page.enable"); cmd("Runtime.enable"); cmd("Log.enable")
cmd("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
cmd("Page.navigate", url=B + "/"); time.sleep(4)
print("landing h1:", h1(), "| roles live:", js("return document.querySelectorAll('#roles button').length"))
shot("r-landing", full=True)
print("nav Log in:", click("Log in")); time.sleep(1.5); print("->", js("return location.hash"), h1())
print("bad email:", click("Log in", "form button"), js("return document.querySelector('[role=alert]').textContent"))
print("demo:", click("Use the demo")); time.sleep(3)
print("after login ->", js("return location.hash"), "| user:", js("return document.querySelector('[title*=\"@\"]')?.title"))
shot("r-login-after")
for label in ["Dashboard", "Matching jobs", "Skill roadmap", "Progress", "Job market", "Upload resume"]:
    r = click(label, "aside button"); time.sleep(3)
    print(f"{label}: {r} -> {js('return location.hash')} | h1: {h1()}")
    shot("r-" + label.split()[0].lower())
# --- new features ---
click("Matching jobs", "aside button"); time.sleep(6)
print("save job:", click("Save")); time.sleep(1.2)
print("saved label:", js("return [...document.querySelectorAll('main button')].some(b=>b.textContent.trim()==='Saved')"))
print("check fit:", click("Check my fit")); time.sleep(3)
print("why card:", js("return [...document.querySelectorAll('p')].find(p=>p.textContent.includes('Why this job'))?.parentElement.textContent.slice(0,160)"))
shot("r-why")
js("document.querySelector('[aria-label=Close]').click()"); time.sleep(0.6)
print("applications nav:", click("Applications", "aside button")); time.sleep(2)
print("board cards:", js("return document.querySelectorAll('article[draggable]').length"))
js("const s=document.querySelector('article[draggable] select'); s.value='interview'; s.dispatchEvent(new Event('change',{bubbles:true}))"); time.sleep(1.2)
print("interview count:", js("return [...document.querySelectorAll('section header')].find(h=>h.textContent.startsWith('Interview'))?.querySelector('span').textContent"))
js("const t=document.querySelector('article textarea'); t.focus(); const set=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set; set.call(t,'HR call on Monday'); t.dispatchEvent(new Event('input',{bubbles:true})); t.dispatchEvent(new FocusEvent('focusout',{bubbles:true}))"); time.sleep(1.2)
cmd("Page.reload"); time.sleep(4)
print("after reload note:", js("return document.querySelector('article textarea')?.value"), "| status col:", js("return document.querySelector('article select')?.value"))
shot("r-applications")
# upload with step animation
click("Upload resume", "aside button"); time.sleep(1.5)
doc = cmd("DOM.getDocument")["root"]["nodeId"]
node = cmd("DOM.querySelector", nodeId=doc, selector="input[type=file]")["nodeId"]
cmd("DOM.setFileInputFiles", nodeId=node, files=[__import__("os").path.abspath("data/samples/single_column_dates.pdf")])
time.sleep(0.5); print("steps visible:", js("return document.querySelectorAll('main ol li').length")); shot("r-upload-steps")
time.sleep(8); print("upload done:", js("return [...document.querySelectorAll('main p')].some(p=>p.textContent.includes('single_column_dates.pdf'))"))
print("logout:", click("Log out")); time.sleep(1.5); print("->", js("return location.hash"), h1())
cmd("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=True)
cmd("Page.navigate", url=B + "/#/"); time.sleep(3)
print("mobile overflow:", js("return document.documentElement.scrollWidth > innerWidth")); shot("r-mobile")
print("errors:", errors or "none")
ws.close(); chrome.terminate()
