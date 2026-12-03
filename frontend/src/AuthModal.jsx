import { useState } from "react";
import { api } from "./api.js";
import { Button, ErrorBox, Modal } from "./components.jsx";
import { useApp } from "./store.jsx";

export default function AuthModal() {
  const { closeAuth, loginWith, resume, refreshResume } = useApp();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [saveResume, setSaveResume] = useState(true);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const data = mode === "login" ? await api.login({ email: form.email, password: form.password }) : await api.register(form);
      loginWith(data);
      if (resume && !resume.owned && saveResume) {
        await api.claim(resume.id);
        await refreshResume();
      }
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  const input = "w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100";
  return (
    <Modal onClose={closeAuth}>
      <div className="mb-5">
        <h2 className="text-xl font-semibold text-slate-900">{mode === "login" ? "Welcome back" : "Create your account"}</h2>
        <p className="text-sm text-slate-500">Save your resumes, mark skills as learned, and track your progress.</p>
      </div>
      <div className="mb-5 grid grid-cols-2 rounded-xl bg-slate-100 p-1 text-sm font-medium">
        {["login", "register"].map((m) => (
          <button key={m} onClick={() => setMode(m)} className={`rounded-lg py-1.5 ${mode === m ? "bg-surface text-slate-900 shadow-sm" : "text-slate-500"}`}>
            {m === "login" ? "Log in" : "Sign up"}
          </button>
        ))}
      </div>
      <form onSubmit={submit} className="space-y-3">
        {mode === "register" && (
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-slate-700">Name</span>
            <input className={input} value={form.name} onChange={set("name")} required autoComplete="name" />
          </label>
        )}
        <label className="block text-sm">
          <span className="mb-1 block font-medium text-slate-700">Email</span>
          <input className={input} type="email" value={form.email} onChange={set("email")} required autoComplete="email" />
        </label>
        <label className="block text-sm">
          <span className="mb-1 block font-medium text-slate-700">Password</span>
          <input className={input} type="password" value={form.password} onChange={set("password")} required minLength={mode === "register" ? 8 : 1}
            autoComplete={mode === "login" ? "current-password" : "new-password"} />
          {mode === "register" && <span className="mt-1 block text-xs text-slate-400">At least 8 characters.</span>}
        </label>
        {resume && !resume.owned && (
          <label className="flex items-center gap-2 text-sm text-slate-600">
            <input type="checkbox" checked={saveResume} onChange={(e) => setSaveResume(e.target.checked)} />
            Save the current resume ({resume.filename}) to my account
          </label>
        )}
        <ErrorBox error={error} />
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "Please wait..." : mode === "login" ? "Log in" : "Create account"}
        </Button>
      </form>
    </Modal>
  );
}
