import { useRef, useState } from "react";
import { ArrowRight, FileText, UploadCloud } from "lucide-react";
import { api } from "../api.js";
import { Button, Card, Chip, ErrorBox, Spinner } from "../components.jsx";

const TYPE_LABEL = { tool: "Tools & languages", concept: "Concepts", soft: "Soft skills" };

export default function UploadPage({ resume, onResume, go }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [drag, setDrag] = useState(false);
  const input = useRef(null);

  async function upload(file) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      onResume(await api.uploadResume(file));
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
      <header>
        <h1 className="text-2xl font-bold text-slate-900">Upload your resume</h1>
        <p className="mt-1 text-slate-500">PDF, DOCX or TXT. We read it, find your skills, and match you with real tech jobs.</p>
      </header>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          upload(e.dataTransfer.files[0]);
        }}
        onClick={() => input.current?.click()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-10 text-center transition ${
          drag ? "border-brand-500 bg-brand-50" : "border-slate-300 bg-white hover:border-brand-500"
        }`}
      >
        <input ref={input} type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={(e) => upload(e.target.files[0])} />
        <UploadCloud className="mx-auto h-10 w-10 text-brand-500" />
        <p className="mt-3 font-semibold text-slate-700">Drop your resume here, or click to choose a file</p>
        <p className="text-sm text-slate-500">Max 5 MB</p>
      </div>

      {busy && <Spinner label="Reading your resume..." />}
      <ErrorBox error={error} />

      {resume && !busy && (
        <>
          <Card>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <FileText className="h-8 w-8 text-slate-400" />
                <div>
                  <p className="font-semibold text-slate-800">{resume.filename}</p>
                  <p className="text-sm text-slate-500">
                    {resume.sections.length} sections · {resume.skills.length} skills
                    {resume.columns_per_page?.includes(2) && " · two-column layout detected"}
                  </p>
                  {resume.contact?.email && <p className="text-sm text-slate-500">{resume.contact.email}</p>}
                </div>
              </div>
              <Button onClick={() => go("jobs")}>
                See matching jobs <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
            {resume.warnings.length > 0 && (
              <ul className="mt-4 space-y-1 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
                {resume.warnings.map((w) => (
                  <li key={w}>⚠ {w}</li>
                ))}
              </ul>
            )}
          </Card>

          <Card>
            <h2 className="font-semibold text-slate-800">Skills we found</h2>
            <p className="mb-4 text-sm text-slate-500">Hover a skill to see how it was written in your resume.</p>
            {resume.skills.length === 0 && <p className="text-sm text-slate-500">No skills found. Check that your resume has a Skills section.</p>}
            <div className="space-y-4">
              {Object.entries(groups).map(([type, skills]) => (
                <div key={type}>
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">{TYPE_LABEL[type] || type}</p>
                  <div className="flex flex-wrap gap-2">
                    {skills.map((s) => (
                      <Chip key={s.skill_id} kind={type === "soft" ? "soft" : "neutral"} title={`Written as: ${s.matched.join(", ")} · in ${s.sections.join(", ")}`}>
                        {s.label}
                      </Chip>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 font-semibold text-slate-800">Sections</h2>
            <div className="divide-y divide-slate-100">
              {resume.sections.map((s, i) => (
                <details key={i} className="py-2">
                  <summary className="cursor-pointer text-sm font-medium text-slate-700">
                    {s.name === "header" ? "Top of resume" : s.heading || s.name}
                    <span className="ml-2 text-xs font-normal text-slate-400">{s.name}</span>
                  </summary>
                  <pre className="mt-2 whitespace-pre-wrap font-sans text-sm text-slate-600">{s.text}</pre>
                </details>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
