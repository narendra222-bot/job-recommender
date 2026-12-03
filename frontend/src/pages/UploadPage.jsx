import { useRef, useState } from "react";
import { ArrowRight, CheckCircle2, FileText, Lock, UploadCloud } from "lucide-react";
import { api } from "../api.js";
import { Button, Card, Chip, ErrorBox, PageHeader, SectionTitle, Spinner } from "../components.jsx";
import { go, useApp } from "../store.jsx";

const TYPE_LABEL = { tool: "Tools & languages", concept: "Concepts", soft: "Soft skills" };
const STEPS = ["Reading the file", "Finding sections", "Matching skills"];

export default function UploadPage() {
  const { resume, setResume, user, openAuth } = useApp();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [drag, setDrag] = useState(false);
  const input = useRef(null);

  async function upload(file) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      setResume(await api.uploadResume(file));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  const groups = {};
  for (const s of resume?.skills || []) (groups[s.type] ||= []).push(s);

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Step 1" title="Upload your resume"
        subtitle="PDF, DOCX or TXT. Two-column resumes are fine. We find your skills and match you with real tech jobs." />

      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); upload(e.dataTransfer.files[0]); }}
        onClick={() => !busy && input.current?.click()}
        className={`cursor-pointer rounded-2xl border-2 border-dashed px-6 py-12 text-center transition ${
          drag ? "border-brand-500 bg-brand-50" : "border-slate-300 bg-surface hover:border-brand-400 hover:bg-slate-50/60"}`}
      >
        <input ref={input} type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={(e) => upload(e.target.files[0])} />
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50">
          <UploadCloud className="h-7 w-7 text-brand-600" />
        </div>
        <p className="font-semibold text-slate-800">Drop your resume here, or click to choose a file</p>
        <p className="mt-1 text-sm text-slate-500">Max 5 MB · {user ? "Saved privately to your account" : "Log in to save it to your account"}</p>
        {busy && (
          <div className="mx-auto mt-5 flex max-w-sm justify-center"><Spinner label={`${STEPS.join(" · ")}...`} /></div>
        )}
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
              <Button onClick={() => go("dashboard")}>See my dashboard <ArrowRight className="h-4 w-4" /></Button>
            </div>
          </Card>

          {resume.warnings.length > 0 && (
            <ul className="space-y-1 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
              {resume.warnings.map((w) => <li key={w}>⚠ {w}</li>)}
            </ul>
          )}

          <div className="grid gap-5 lg:grid-cols-[1.3fr_1fr]">
            <Card>
              <SectionTitle hint="Hover a skill to see how it was written in your resume.">Skills we found</SectionTitle>
              {resume.skills.length === 0 && <p className="text-sm text-slate-500">No skills found. Check that your resume has a Skills section.</p>}
              <div className="space-y-4">
                {Object.entries(groups).map(([type, skills]) => (
                  <div key={type}>
                    <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">{TYPE_LABEL[type] || type}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {skills.map((s) => (
                        <Chip key={s.skill_id} kind={type === "soft" ? "soft" : "brand"} title={`Written as: ${s.matched.join(", ")} · in ${s.sections.join(", ")}`}>
                          {s.label}
                        </Chip>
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
