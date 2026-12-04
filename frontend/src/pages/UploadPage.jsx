import { useEffect, useRef, useState } from "react";
import { ArrowRight, Check, CheckCircle2, FileText, Loader2, Lock, UploadCloud } from "lucide-react";
import { api } from "../api.js";
import { Button, Card, Chip, ErrorBox, PageHeader, SectionTitle, Spinner } from "../components.jsx";
import { go, useApp } from "../store.jsx";

const TYPE_LABEL = { tool: "Tools & languages", concept: "Concepts", soft: "Soft skills" };
const STEPS = ["Reading the file", "Finding the columns and sections", "Matching skills to 7,600+ known skills", "Saving your profile"];

// Step list shown while the resume is being read. The server does it in one
// call, so steps move on a timer and the last one waits for the answer.
function ReadingSteps() {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setStep((x) => Math.min(x + 1, STEPS.length - 1)), 900);
    return () => clearInterval(t);
  }, []);
  return (
    <div className="mx-auto mt-6 max-w-sm text-left" onClick={(e) => e.stopPropagation()}>
      <div className="mb-4 h-1.5 overflow-hidden rounded-full bg-dim2">
        <div className="h-full rounded-full bg-accent transition-[width] duration-700" style={{ width: `${((step + 1) / (STEPS.length + 1)) * 100}%` }} />
      </div>
      <ol className="space-y-2.5">
        {STEPS.map((s, i) => (
          <li key={s} className={`flex items-center gap-3 text-sm transition duration-500 ${i <= step ? "opacity-100" : "translate-y-1 opacity-30"}`}>
            <span className={`grid size-6 shrink-0 place-items-center rounded-full text-[11px] font-bold ${
              i < step ? "bg-ink text-surface" : i === step ? "bg-accent text-ink" : "bg-dim2 text-slate-400"}`}>
              {i < step ? <Check className="size-3.5" /> : i === step ? <Loader2 className="size-3.5 animate-spin" /> : i + 1}
            </span>
            <span className={i === step ? "font-bold text-ink" : "text-slate-600"}>{s}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

export default function UploadPage() {
  const { resume, setResume, user, openAuth } = useApp();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [drag, setDrag] = useState(false);
  const [fresh, setFresh] = useState(false); // just uploaded: animate the skills in
  const input = useRef(null);

  async function upload(file) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      // Keep the steps on screen long enough to read, even when parsing is fast.
      const [r] = await Promise.all([api.uploadResume(file), new Promise((ok) => setTimeout(ok, 1600))]);
      setResume(r);
      setFresh(true);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  async function removeResume() {
    if (!window.confirm(`Delete ${resume.filename}? Its matches and roadmap go too.`)) return;
    try {
      await api.deleteResume(resume.id);
      setResume(null);
    } catch (e) {
      setError(e);
    }
  }

  const groups = {};
  for (const s of resume?.skills || []) (groups[s.type] ||= []).push(s);

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Step 1" title="Upload your resume"
        subtitle="PDF, DOCX or TXT, or a clear photo of your resume (JPG/PNG). Two-column resumes are fine. We find your skills and match you with real tech jobs." />

      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); upload(e.dataTransfer.files[0]); }}
        onClick={() => !busy && input.current?.click()}
        className={`cursor-pointer rounded-2xl border-2 border-dashed px-6 py-12 text-center transition ${
          drag ? "border-brand-500 bg-brand-50" : "border-slate-300 bg-surface hover:border-brand-400 hover:bg-slate-50/60"}`}
      >
        <input ref={input} type="file" accept=".pdf,.docx,.txt,.jpg,.jpeg,.png" className="hidden" onChange={(e) => upload(e.target.files[0])} />
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50">
          <UploadCloud className={`h-7 w-7 text-brand-600 ${busy ? "animate-bounce" : ""}`} />
        </div>
        <p className="font-semibold text-slate-800">Drop your resume here, or click to choose a file</p>
        <p className="mt-1 text-sm text-slate-500">Max 10 MB · {user ? "Saved privately to your account" : "Log in to save it to your account"}</p>
        {busy && <ReadingSteps />}
      </div>
      <ErrorBox error={error} />

      {resume && !busy && (
        <>
          <Card className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50"><CheckCircle2 className="h-6 w-6 text-emerald-600" /></div>
              <div>
                <p className="font-semibold text-slate-900">{resume.filename}</p>
                <p className="text-sm text-slate-500">
                  {resume.sections.length} sections · {resume.skills.length} skills
                  {resume.columns_per_page?.includes(2) && " · two-column layout handled"}
                  {resume.contact?.email && ` · ${resume.contact.email}`}
                </p>
              </div>
            </div>
            <div className="flex gap-2">
              {!resume.owned && !user && (
                <Button variant="ghost" onClick={openAuth}><Lock className="h-4 w-4" /> Save to account</Button>
              )}
              <Button variant="ghost" onClick={removeResume} title="Delete this resume and everything made from it">Delete</Button>
              <Button onClick={() => go("dashboard")}>See my dashboard <ArrowRight className="h-4 w-4" /></Button>
            </div>
          </Card>

          {resume.warnings.length > 0 && (
            <ul className="space-y-1 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
              {resume.warnings.map((w) => <li key={w}>⚠ {w}</li>)}
            </ul>
          )}

          <div className="grid gap-5 [&>*]:min-w-0 lg:grid-cols-[1.3fr_1fr]">
            <Card>
              <SectionTitle hint="Hover a skill to see how it was written in your resume.">Skills we found</SectionTitle>
              {resume.skills.length === 0 && <p className="text-sm text-slate-500">No skills found. Check that your resume has a Skills section.</p>}
              <div className="space-y-4">
                {Object.entries(groups).map(([type, skills]) => (
                  <div key={type}>
                    <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">{TYPE_LABEL[type] || type}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {skills.map((s, k) => (
                        <span key={s.skill_id} className={fresh ? "animate-rise" : ""} style={fresh ? { animationDelay: `${k * 70}ms` } : undefined}><Chip kind={type === "soft" ? "soft" : "brand"} title={`Written as: ${s.matched.join(", ")} · in ${s.sections.join(", ")}`}>
                          {s.label}
                        </Chip></span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </Card>
            <Card>
              <SectionTitle hint="What we read from each part of your resume.">Sections</SectionTitle>
              <div className="divide-y divide-slate-100">
                {resume.sections.map((s, i) => (
                  <details key={i} className="group py-2">
                    <summary className="flex cursor-pointer items-center justify-between text-sm font-medium text-slate-700">
                      <span><FileText className="mr-2 inline h-3.5 w-3.5 text-slate-400" />{s.name === "header" ? "Top of resume" : s.heading || s.name}</span>
                      <span className="text-xs font-normal text-slate-400">{s.name}</span>
                    </summary>
                    <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-slate-50 p-3 font-sans text-sm text-slate-600">{s.text}</pre>
                  </details>
                ))}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
