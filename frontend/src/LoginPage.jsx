// Full-page log in / sign up (Nova style), using the real /api/auth endpoints.
import { useEffect, useState } from "react";
import { ArrowLeft, Loader2 } from "lucide-react";
import { api } from "./api.js";
import { go, useApp } from "./store.jsx";
import { ThemeToggle } from "./theme.jsx";
import sample from "./landing/sample.json";

// Local demo account (created in the dev database).
const DEMO = { email: "demo.student@example.com", password: "demo-pass-123" };

export default function LoginPage({ mode: startMode = "login" }) {
  const { loginWith, resume, refreshResume, user } = useApp();
  const [mode, setMode] = useState(startMode);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [saveResume, setSaveResume] = useState(true);
  const [j, setJ] = useState(0);
  const jobs = sample.jobs.slice(0, 5);

  useEffect(() => setMode(startMode), [startMode]);
  useEffect(() => {
    const t = setInterval(() => setJ((x) => (x + 1) % jobs.length), 2600);
    return () => clearInterval(t);
  }, [jobs.length]);
  useEffect(() => { if (user) go(resume ? "dashboard" : "upload"); }, [user, resume]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function send(body, m = mode) {
    setBusy(true);
    setError("");
    try {
      const data = m === "login" ? await api.login({ email: body.email, password: body.password }) : await api.register(body);
      const claim = resume && !resume.owned && saveResume;
      await loginWith(data);
      if (claim) {
        await api.claim(resume.id).catch(() => {});
        await refreshResume().catch(() => {});
      }
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  function submit(e) {
    e.preventDefault();
    if (mode === "signup" && form.name.trim().length < 2) return setError("Please enter your name.");
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email)) return setError("Please enter a valid email.");
    if (mode === "signup" && form.password.length < 8) return setError("Password needs at least 8 characters.");
    if (!form.password) return setError("Please enter your password.");
    send({ name: form.name.trim(), email: form.email.trim(), password: form.password }, mode === "signup" ? "register" : "login");
  }

  const input = "w-full rounded-[0.9rem] border border-ink/15 bg-surface px-4 py-3 outline-none transition focus:border-accent focus:ring-4 focus:ring-accent/20";
  return (
    <main className="grid min-h-dvh bg-surface lg:grid-cols-2">
      <section className="flex flex-col px-[clamp(1.5rem,6vw,6rem)] py-8">
        <div className="flex items-center justify-between">
          <button onClick={() => go("")} className="text-sm font-bold uppercase tracking-[0.24em] text-ink">Career<span className="text-accent">AI</span></button>
          <div className="flex items-center gap-3"><ThemeToggle /><button onClick={() => go("")} className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-ink"><ArrowLeft className="size-4" /> Back to site</button></div>
        </div>

        <div className="my-auto w-full max-w-md py-12 animate-rise">
          <p className="mb-3 text-xs font-bold uppercase tracking-[0.18em] text-accent">{mode === "login" ? "Welcome back" : "New here"}</p>
          <h1 className="text-[clamp(2.4rem,4vw,3.4rem)] font-bold leading-[0.98] tracking-[-0.055em] text-ink">
            {mode === "login" ? "Log in to your" : "Create your"} <span className="text-accent">career space</span>
          </h1>
          <p className="mt-4 text-slate-500">Your matches, readiness score and roadmap stay saved here.</p>

          <div className="mt-8 inline-flex rounded-full border border-ink/10 bg-dim p-1 text-sm font-bold">
            {[["login", "Log in"], ["signup", "Sign up"]].map(([m, l]) => (
              <button type="button" key={m} onClick={() => { go(m); setError(""); }} className={`rounded-full px-5 py-2 transition ${mode === m ? "bg-ink text-surface" : "text-slate-500"}`}>{l}</button>
            ))}
          </div>

          <form onSubmit={submit} noValidate className="mt-6 grid gap-4">
            {mode === "signup" && (
              <label className="grid gap-1.5 text-sm font-medium">Full name<input className={input} value={form.name} onChange={set("name")} autoComplete="name" placeholder="Your name" /></label>
            )}
            <label className="grid gap-1.5 text-sm font-medium">Email<input className={input} type="email" value={form.email} onChange={set("email")} autoComplete="email" placeholder="you@college.edu" /></label>
            <label className="grid gap-1.5 text-sm font-medium">Password<input className={input} type="password" value={form.password} onChange={set("password")}
              autoComplete={mode === "login" ? "current-password" : "new-password"} placeholder={mode === "signup" ? "At least 8 characters" : "Your password"} /></label>
            {resume && !resume.owned && (
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input type="checkbox" checked={saveResume} onChange={(e) => setSaveResume(e.target.checked)} className="accent-[#b98b6e]" />
                Save {resume.filename} to my account
              </label>
            )}
            <p className="min-h-5 text-sm text-[#b4452f]" role="alert">{error}</p>
            <button type="submit" disabled={busy} className="inline-flex items-center justify-center gap-2 rounded-full bg-ink px-6 py-3.5 font-bold text-surface shadow-[0_14px_30px_-14px_rgba(22,22,22,.6)] transition hover:-translate-y-0.5 disabled:opacity-60">
              {busy && <Loader2 className="size-4 animate-spin" />}{mode === "login" ? "Log in" : "Create account"}
            </button>
            {mode === "login" && (
              <button type="button" disabled={busy} onClick={() => send(DEMO, "login")} className="rounded-full border border-ink/15 px-6 py-3 text-sm font-bold transition hover:border-accent">
                Use the demo student account
              </button>
            )}
            <button type="button" onClick={() => go("upload")} className="text-sm text-slate-500 underline underline-offset-4 hover:text-ink">Try without an account</button>
          </form>
        </div>
        <p className="text-xs text-slate-500">Resumes saved to your account are private to you.</p>
      </section>

      <section className="relative hidden overflow-hidden p-4 lg:block">
        <div className="keep-light relative h-full overflow-hidden rounded-[2rem] bg-ink">
          <img src="/img/login.webp" alt="Student thinking at a desk by a window" className="absolute inset-0 size-full object-cover animate-kb" />
          <div className="absolute inset-0 bg-gradient-to-t from-ink/80 via-transparent to-transparent" />
          <div className="absolute left-8 top-10 w-60 rounded-[1.25rem] bg-surface/95 p-4 shadow-xl backdrop-blur animate-bob">
            <span className="text-[0.65rem] font-bold uppercase tracking-[0.14em] text-slate-500">Readiness · {sample.readiness.role}</span>
            <div className="mt-2 flex items-end gap-2"><strong className="text-4xl leading-none tracking-[-0.05em]">{sample.readiness.score}%</strong><span className="pb-1 text-xs text-slate-500">of {sample.readiness.jobs} jobs</span></div>
            <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-ink/10"><span className="block h-full rounded-full bg-accent" style={{ width: `${sample.readiness.score}%` }} /></div>
          </div>
          <div className="absolute bottom-32 right-8 h-[5.75rem] w-72 animate-bob [animation-delay:-3s]">
            {jobs.map((job, i) => (
              <div key={i} className={`absolute inset-0 rounded-[1.25rem] bg-surface/95 p-4 shadow-xl backdrop-blur transition duration-500 ${i === j ? "opacity-100" : "translate-y-3 opacity-0"}`}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0"><span className="text-[0.65rem] font-bold uppercase tracking-[0.14em] text-accent">Match</span><strong className="block truncate">{job.title}</strong><span className="block truncate text-xs text-slate-500">{job.company}</span></div>
                  <span className="rounded-full bg-ink px-2.5 py-1 text-xs font-bold text-surface">{job.score}%</span>
                </div>
              </div>
            ))}
          </div>
          <blockquote className="absolute inset-x-8 bottom-8 text-surface">
            <p className="max-w-md text-xl leading-snug tracking-[-0.02em]">"Which jobs fit me today, and what should I learn next?"</p>
            <span className="mt-2 block text-sm text-surface/70">The two questions CareerAI answers.</span>
          </blockquote>
        </div>
      </section>
    </main>
  );
}
