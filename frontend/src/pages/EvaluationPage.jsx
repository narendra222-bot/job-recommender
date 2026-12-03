// Team tool: grade job pools (0-3) and label extracted skills, for the paper's evaluation.
import { useEffect, useRef, useState } from "react";
import { CheckCircle2, ClipboardCheck, Download, FileText, Plus, Search, Tags, Trash2, XCircle } from "lucide-react";
import { api } from "../api.js";
import { Badge, Button, Card, Chip, Empty, ErrorBox, LEVEL_STYLE, PageHeader, SectionTitle, Skeleton } from "../components.jsx";
import { JobDrawer } from "../MatchDrawer.jsx";
import { useApp, useLoad } from "../store.jsx";

const GRADES = [
  { v: 0, title: "Unrelated", style: "bg-slate-600" },
  { v: 1, title: "Nearby field", style: "bg-amber-500" },
  { v: 2, title: "Possible match", style: "bg-sky-600" },
  { v: 3, title: "Strong match", style: "bg-emerald-600" },
];

function ResumeText({ sections }) {
  return (
    <Card className="lg:sticky lg:top-20 lg:max-h-[calc(100vh-7rem)] lg:overflow-y-auto">
      <SectionTitle hint="Read this first. Grade each job for THIS person.">Resume</SectionTitle>
      <div className="space-y-3">
        {sections.map((s, i) => (
          <div key={i}>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{s.name === "header" ? "Top" : s.heading || s.name}</p>
            <pre className="whitespace-pre-wrap font-sans text-sm text-slate-700">{s.text}</pre>
          </div>
        ))}
      </div>
    </Card>
  );
}

function GradeJobs({ resumeId, grader, onChange }) {
  const pool = useLoad(() => api.evalPool(resumeId, grader), [resumeId, grader]);
  const [grades, setGrades] = useState({});
  const [openId, setOpenId] = useState(null);
  useEffect(() => {
    if (pool.data) setGrades(Object.fromEntries(pool.data.jobs.map((j) => [j.job_id, j.grade])));
  }, [pool.data]);

  async function grade(jobId, value) {
    const prev = grades[jobId];
    setGrades((g) => ({ ...g, [jobId]: value }));
    try {
      await api.sendFeedback({ resume_id: resumeId, job_id: jobId, kind: "grade", value, grader });
      onChange();
    } catch {
      setGrades((g) => ({ ...g, [jobId]: prev }));
    }
  }

  if (pool.error) return <ErrorBox error={pool.error} />;
  if (!pool.data) return <Skeleton className="h-96" />;
  const done = Object.values(grades).filter((g) => g !== null && g !== undefined).length;
  const total = pool.data.jobs.length;
  return (
    <div className="grid gap-5 [&>*]:min-w-0 lg:grid-cols-[1fr_1.4fr]">
      <ResumeText sections={pool.data.sections} />
      <div className="space-y-3">
        <Card className="sticky top-16 z-10 p-4">
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium text-slate-700">{done} of {total} jobs graded</span>
            <span className="text-xs text-slate-500">Random jobs from: {pool.data.family_name}</span>
          </div>
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
            <div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${(100 * done) / Math.max(total, 1)}%` }} />
          </div>
          <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-500">
            {GRADES.map((g) => <span key={g.v}><b className="text-slate-700">{g.v}</b> {g.title}</span>)}
          </div>
        </Card>
        {pool.data.jobs.map((j, i) => {
          const value = grades[j.job_id];
          return (
            <Card key={j.job_id} className={`p-4 ${value !== null && value !== undefined ? "border-emerald-200" : ""}`}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <button onClick={() => setOpenId(j.job_id)} className="text-left font-semibold text-slate-900 hover:text-brand-700">
                    <span className="mr-2 text-xs font-normal text-slate-400">#{i + 1}</span>{j.title}
                  </button>
                  <p className="text-sm text-slate-500">
                    {j.company} · {j.location || "—"} · <Badge className={LEVEL_STYLE[j.seniority]}>{j.seniority}</Badge>
                    {j.min_years ? ` · ${j.min_years}+ yrs` : ""}
                  </p>
                </div>
                <div className="flex gap-1">
                  {GRADES.map((g) => (
                    <button key={g.v} title={g.title} onClick={() => grade(j.job_id, g.v)}
                      className={`h-9 w-9 rounded-xl text-sm font-semibold transition ${
                        value === g.v ? `${g.style} text-white shadow-sm` : "bg-surface text-slate-600 ring-1 ring-inset ring-slate-300 hover:ring-slate-500"}`}>
                      {g.v}
                    </button>
                  ))}
                </div>
              </div>
              <p className="mt-2 line-clamp-3 text-sm text-slate-600">{j.summary}</p>
              <div className="mt-2 flex flex-wrap gap-1">{j.skills.map((s) => <Chip key={s}>{s}</Chip>)}</div>
            </Card>
          );
        })}
      </div>
      {openId && <JobDrawer id={openId} onClose={() => setOpenId(null)} />}
    </div>
  );
}

function SkillSearch({ onPick }) {
  const [q, setQ] = useState("");
  const [hits, setHits] = useState([]);
  const timer = useRef(null);
  useEffect(() => {
    clearTimeout(timer.current);
    if (!q.trim()) return setHits([]);
    timer.current = setTimeout(() => api.searchSkills(q).then(setHits).catch(() => setHits([])), 200);
  }, [q]);
  return (
    <div className="relative">
      <div className="flex items-center gap-2 rounded-xl border border-slate-300 px-3 py-2 focus-within:border-brand-500">
        <Search className="h-4 w-4 text-slate-400" />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Add a skill the system missed (e.g. Docker)"
          className="w-full text-sm outline-none" />
      </div>
      {hits.length > 0 && (
        <div className="absolute z-20 mt-1 w-full overflow-hidden rounded-xl border border-slate-200 bg-surface shadow-lg">
          {hits.map((h) => (
            <button key={h.skill_id} onClick={() => { onPick(h); setQ(""); setHits([]); }}
              className="block w-full px-3 py-2 text-left text-sm hover:bg-slate-50">{h.name}</button>
          ))}
        </div>
      )}
    </div>
  );
}

function LabelSkills({ resumeId, annotator, onChange }) {
  const data = useLoad(() => api.evalSkills(resumeId, annotator), [resumeId, annotator]);
  const [error, setError] = useState(null);

  async function label(skill, verdict) {
    setError(null);
    try {
      await api.setSkillLabel({ resume_id: resumeId, annotator, skill, verdict });
      data.reload();
      onChange();
    } catch (e) {
      setError(e);
    }
  }

  if (data.error) return <ErrorBox error={data.error} />;
  if (!data.data) return <Skeleton className="h-96" />;
  const d = data.data;
  const done = d.extracted.filter((s) => s.verdict).length;
  return (
    <div className="grid gap-5 [&>*]:min-w-0 lg:grid-cols-[1fr_1.2fr]">
      <ResumeText sections={d.sections} />
      <div className="space-y-4">
        <Card>
          <SectionTitle hint="Is each skill really in this resume? Wrong = not a skill here (for example the word 'Go' used as a verb).">
            Extracted skills ({done}/{d.extracted.length} labelled)
          </SectionTitle>
          <div className="divide-y divide-slate-100">
            {d.extracted.map((s) => (
              <div key={s.skill_id} className="flex items-center justify-between gap-3 py-2">
                <div className="min-w-0">
                  <p className="text-sm font-medium text-slate-800">{s.label}</p>
                  <p className="truncate text-xs text-slate-400">written as: {s.matched.join(", ")}</p>
                </div>
                <div className="flex shrink-0 gap-1.5">
                  <button onClick={() => label(s.skill_id, s.verdict === "correct" ? "clear" : "correct")}
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${
                      s.verdict === "correct" ? "bg-emerald-600 text-white ring-emerald-600" : "text-emerald-700 ring-emerald-200 hover:bg-emerald-50"}`}>
                    <CheckCircle2 className="h-3.5 w-3.5" /> Correct
                  </button>
                  <button onClick={() => label(s.skill_id, s.verdict === "wrong" ? "clear" : "wrong")}
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${
                      s.verdict === "wrong" ? "bg-rose-600 text-white ring-rose-600" : "text-rose-700 ring-rose-200 hover:bg-rose-50"}`}>
                    <XCircle className="h-3.5 w-3.5" /> Wrong
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <SectionTitle hint="Read the resume and add every real skill the system did not find.">Missed skills</SectionTitle>
          <SkillSearch onPick={(h) => label(h.skill_id, "missed")} />
          <ErrorBox error={error} />
          <div className="mt-3 flex flex-wrap gap-1.5">
            {d.missed.length === 0 && <p className="text-sm text-slate-500">None added yet.</p>}
            {d.missed.map((m) => (
              <Chip key={m.skill_id} kind="missing" onClick={() => label(m.skill_id, "clear")} title="Click to remove">{m.label}</Chip>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

export default function EvaluationPage() {
  const { grader, resume } = useApp();
  const profiles = useLoad(() => api.evalProfiles(grader), [grader]);
  const [selected, setSelected] = useState(null);
  const [tab, setTab] = useState("grade");
  const [error, setError] = useState(null);

  if (!grader) {
    return <Empty icon={ClipboardCheck} title="Turn on Grader mode first"
      text="Evaluation is for the project team. Click 'Grader mode' in the top bar and enter your name, so your grades are saved under your name." />;
  }

  const list = profiles.data || [];
  const inSet = resume && list.some((p) => p.resume_id === resume.id);
  async function addCurrent() {
    setError(null);
    try {
      await api.addEvalProfile(resume.id);
      profiles.reload();
      setSelected(resume.id);
    } catch (e) {
      setError(e);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Team tools" title="Evaluation"
        subtitle="Grade job pools and label skills for each evaluation resume. These numbers go into the paper, so grade honestly and on your own."
        actions={<>
          <a href="/api/feedback/export?kind=grade" target="_blank" rel="noreferrer"><Button variant="ghost"><Download className="h-4 w-4" /> Export grades</Button></a>
          {resume && !resume.owned && !inSet && <Button onClick={addCurrent}><Plus className="h-4 w-4" /> Add current resume</Button>}
        </>} />
      <ErrorBox error={error || profiles.error} />
      {resume?.owned && <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">Your current resume is saved to an account, so it is private. Upload evaluation resumes while logged out.</p>}

      <Card className="p-0">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-100 text-left text-xs uppercase tracking-wider text-slate-400">
              <th className="px-5 py-3 font-semibold">Resume</th><th className="px-3 py-3 font-semibold">Role</th>
              <th className="px-3 py-3 font-semibold">Your grades</th><th className="px-3 py-3 font-semibold">Your skill labels</th><th />
            </tr>
          </thead>
          <tbody>
            {list.length === 0 && (
              <tr><td colSpan={5} className="px-5 py-8 text-center text-slate-500">No evaluation resumes yet. Upload a resume (logged out), then click "Add current resume".</td></tr>
            )}
            {list.map((p) => (
              <tr key={p.resume_id} className={`border-b border-slate-50 ${selected === p.resume_id ? "bg-brand-50/60" : "hover:bg-slate-50"}`}>
                <td className="px-5 py-3"><button onClick={() => setSelected(p.resume_id)} className="flex items-center gap-2 font-medium text-slate-800 hover:text-brand-700">
                  <FileText className="h-4 w-4 text-slate-400" />#{p.resume_id} {p.filename}</button></td>
                <td className="px-3 py-3 text-slate-600">{p.family_name}</td>
                <td className="px-3 py-3"><span className={p.graded === p.pool_size ? "font-semibold text-emerald-700" : "text-slate-600"}>{p.graded} / {p.pool_size}</span></td>
                <td className="px-3 py-3 text-slate-600">{p.skills_labelled} ({p.skills_extracted} extracted)</td>
                <td className="px-3 py-3 text-right">
                  <button title="Remove from evaluation set" onClick={async () => { await api.removeEvalProfile(p.resume_id); if (selected === p.resume_id) setSelected(null); profiles.reload(); }}
                    className="rounded-lg p-1.5 text-slate-300 hover:bg-rose-50 hover:text-rose-600"><Trash2 className="h-4 w-4" /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      {selected && (
        <div className="space-y-4">
          <div className="inline-grid grid-cols-2 rounded-xl bg-slate-100 p-1 text-sm font-medium">
            <button onClick={() => setTab("grade")} className={`flex items-center gap-1.5 rounded-lg px-4 py-1.5 ${tab === "grade" ? "bg-surface shadow-sm" : "text-slate-500"}`}>
              <ClipboardCheck className="h-4 w-4" /> Grade jobs</button>
            <button onClick={() => setTab("skills")} className={`flex items-center gap-1.5 rounded-lg px-4 py-1.5 ${tab === "skills" ? "bg-surface shadow-sm" : "text-slate-500"}`}>
              <Tags className="h-4 w-4" /> Label skills</button>
          </div>
          {tab === "grade" ? <GradeJobs resumeId={selected} grader={grader} onChange={profiles.reload} />
            : <LabelSkills resumeId={selected} annotator={grader} onChange={profiles.reload} />}
        </div>
      )}
    </div>
  );
}
