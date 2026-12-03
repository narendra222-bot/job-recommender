import { useEffect, useState } from "react";
import { BookOpen, CheckCircle2, Circle, ExternalLink, FlaskConical, Map as MapIcon, ShieldCheck, Zap } from "lucide-react";
import { api } from "../api.js";
import { Button, Card, Chip, Empty, ErrorBox, PageHeader, Ring, SectionTitle, ShareBar, Skeleton } from "../components.jsx";
import { useFamilies } from "../hooks.js";
import { go, useApp, useLoad } from "../store.jsx";

function Step({ step, last, onToggle, canTrack }) {
  const r = step.resource;
  return (
    <div className="relative flex gap-4">
      <div className="flex flex-col items-center">
        <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
          step.done ? "bg-emerald-500 text-white" : "bg-brand-600 text-white"}`}>
          {step.done ? "✓" : step.step}
        </div>
        {!last && <div className="w-0.5 flex-1 bg-slate-200" />}
      </div>
      <Card className={`mb-4 flex-1 ${step.done ? "border-emerald-200 bg-emerald-50/30" : ""}`}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h3 className={`text-lg font-semibold ${step.done ? "text-emerald-800" : "text-slate-900"}`}>{step.skill}</h3>
            <p className="mt-0.5 text-sm text-slate-600">{step.why}</p>
          </div>
          <div className="flex flex-col items-end gap-1.5">
            {step.more_jobs > 0 && (
              <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700">
                <Zap className="h-3 w-3" /> +{step.more_jobs} good-match jobs
              </span>
            )}
            {step.share >= 0.01 && <ShareBar value={step.share} width="w-20" />}
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-stretch gap-3">
          {r ? (
            <a href={r.url} target="_blank" rel="noreferrer"
              className="flex min-w-0 flex-1 items-center gap-3 rounded-xl border border-slate-200 bg-surface p-3 transition hover:border-brand-400 hover:bg-brand-50/40">
              <BookOpen className="h-5 w-5 shrink-0 text-brand-600" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-slate-800">{r.title}</p>
                <p className="text-xs text-slate-500">{r.provider} · {r.type} · <span className="text-emerald-700">link checked</span></p>
              </div>
              <ExternalLink className="h-4 w-4 text-slate-400" />
            </a>
          ) : (
            <p className="flex-1 rounded-xl bg-slate-50 p-3 text-sm text-slate-500">{step.resource_note}</p>
          )}
          <button onClick={onToggle} title={canTrack ? "" : "Log in to track your progress"}
            className={`flex items-center gap-1.5 rounded-xl px-3 text-sm font-medium ring-1 ring-inset transition ${
              step.done ? "bg-emerald-500 text-white ring-emerald-500" : "bg-surface text-slate-600 ring-slate-300 hover:ring-emerald-400"}`}>
            {step.done ? <CheckCircle2 className="h-4 w-4" /> : <Circle className="h-4 w-4" />}
            {step.done ? "Learned" : "Mark as learned"}
          </button>
        </div>
      </Card>
    </div>
  );
}

function WhatIf({ resumeId, family }) {
  const [picked, setPicked] = useState([]);
  const suggestions = useLoad(() => api.whatIf(resumeId, family, ""), [resumeId, family]);
  const combo = useLoad(() => (picked.length ? api.whatIf(resumeId, family, picked.join(",")) : null), [resumeId, family, picked.join(",")]);
  useEffect(() => setPicked([]), [family]);

  const s = suggestions.data;
  const max = Math.max(1, ...(s?.skills || []).map((x) => x.more_jobs));
  return (
    <Card>
      <SectionTitle hint={s ? `Good match = ${s.good_match_rule}. Right now: ${s.good_matches_now} of ${s.jobs_in_scope} jobs at your level.` : ""}>
        <span className="flex items-center gap-2"><FlaskConical className="h-4 w-4 text-brand-600" /> What if I learn...?</span>
      </SectionTitle>
      {!s && <Skeleton className="h-40" />}
      <div className="space-y-1.5">
        {s?.skills.map((x) => (
          <button key={x.skill_id} onClick={() => setPicked((p) => (p.includes(x.skill) ? p.filter((y) => y !== x.skill) : [...p, x.skill]))}
            className={`flex w-full items-center gap-3 rounded-xl px-2 py-1.5 text-left transition ${picked.includes(x.skill) ? "bg-brand-50" : "hover:bg-slate-50"}`}>
            <input type="checkbox" readOnly checked={picked.includes(x.skill)} className="accent-brand-600" />
            <span className="w-36 shrink-0 truncate text-sm font-medium text-slate-700">{x.skill}</span>
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
              <div className="h-full rounded-full bg-emerald-500" style={{ width: `${(100 * x.more_jobs) / max}%` }} />
            </div>
            <span className="w-14 text-right text-sm font-semibold tabular-nums text-emerald-700">+{x.more_jobs}</span>
          </button>
        ))}
      </div>
      {picked.length > 0 && combo.data && (
        <div className="mt-4 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-900">
          Learning <b>{picked.join(" + ")}</b>: good-match jobs go from <b>{combo.data.good_matches_now}</b> to{" "}
          <b>{combo.data.together_after}</b> (<b>+{combo.data.together_after - combo.data.good_matches_now}</b>)
        </div>
      )}
    </Card>
  );
}

export default function RoadmapPage() {
  const { resume, family, setFamily, user, openAuth, refreshResume } = useApp();
  const families = useFamilies();
  const [steps, setSteps] = useState(null);

  // No role picked yet: use the best-fit role.
  const ready = useLoad(() => (resume ? api.readiness(resume.id) : null), [resume?.id, user?.id]);
  useEffect(() => {
    if (!family && ready.data?.best_fit) setFamily(ready.data.best_fit);
  }, [family, ready.data, setFamily]);

  const road = useLoad(() => (resume && family ? api.roadmap(resume.id, family, 8) : null), [resume?.id, family, user?.id]);
  useEffect(() => setSteps(road.data?.steps || null), [road.data]);
  const role = ready.data?.roles.find((r) => r.family === family);

  if (!resume) {
    return <Empty icon={MapIcon} title="No resume yet" text="Upload your resume to get a learning roadmap."
      action={<Button onClick={() => go("upload")}>Upload resume</Button>} />;
  }

  async function toggle(step) {
    if (!user) return openAuth();
    if (!resume.owned) {
      // Progress belongs to an account, so save this resume to it first.
      await api.claim(resume.id).then(refreshResume).catch(() => {});
    }
    const done = !step.done;
    setSteps((all) => all.map((s) => (s.skill_id === step.skill_id ? { ...s, done } : s)));
    try {
      await api.setProgress(step.skill_id, done, family);
      ready.reload();
    } catch {
      setSteps((all) => all.map((s) => (s.skill_id === step.skill_id ? { ...s, done: !done } : s)));
    }
  }

  const d = road.data;
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Roadmap" title="Your skill roadmap" subtitle="What to learn next for a role, in order, with free resources we have checked."
        actions={
          <select value={family} onChange={(e) => setFamily(e.target.value)} className="rounded-xl border border-slate-300 bg-surface px-3 py-2 text-sm">
            {!family && <option value="">Choosing a role...</option>}
            {families.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
        } />
      <ErrorBox error={road.error} />

      <div className="grid gap-5 [&>*]:min-w-0 lg:grid-cols-[1fr_1.2fr]">
        <Card className="flex items-center gap-6">
          {role ? <Ring score={role.score_with_progress} size={128} /> : <Skeleton className="h-32 w-32 rounded-full" />}
          <div className="min-w-0 flex-1">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Readiness</p>
            <h2 className="text-xl font-semibold text-slate-900">{d?.family_name || "..."}</h2>
            {role && <p className="mt-1 text-sm text-slate-600">From your resume: {role.score}%{role.score_with_progress !== role.score && ` · with learned skills: ${role.score_with_progress}%`}</p>}
            {d && <p className="mt-1 text-sm text-slate-500">Based on {d.jobs} jobs · your level: <span className="capitalize">{d.level}</span></p>}
            {!user && <button onClick={openAuth} className="mt-2 text-sm font-medium text-brand-600 hover:underline">Log in to track progress</button>}
          </div>
        </Card>
        {family && <WhatIf resumeId={resume.id} family={family} />}
      </div>

      {d && (
        <div className="grid gap-5 [&>*]:min-w-0 md:grid-cols-2">
          <Card>
            <SectionTitle hint="* = we guessed it from a related skill you listed.">
              <span className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-600" /> You already have</span>
            </SectionTitle>
            <div className="flex flex-wrap gap-1.5">
              {d.have.length === 0 && <p className="text-sm text-slate-500">None of the top skills yet. That is fine, start with step 1.</p>}
              {d.have.map((h) => <Chip key={h.skill} kind="have" title={`Asked in ${Math.round(h.share * 100)}% of jobs`}>{h.skill}{h.implied && "*"}</Chip>)}
            </div>
          </Card>
          <Card>
            <SectionTitle hint={`Share of ${d.jobs} ${d.family_name} jobs that ask for it.`}>Missing, most asked first</SectionTitle>
            <div className="space-y-1.5">
              {d.gaps.map((g) => (
                <div key={g.skill} className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-slate-700">{g.skill}</span><ShareBar value={g.share} />
                </div>
              ))}
            </div>
            {d.soft_skills.length > 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-3">
                <span className="text-xs text-slate-500">Also show in interviews:</span>
                {d.soft_skills.map((s) => <Chip key={s.skill} kind="soft">{s.skill}</Chip>)}
              </div>
            )}
          </Card>
        </div>
      )}

      {road.loading && <Skeleton className="h-64" />}
      {d && steps && (steps.length === 0 ? (
        <Empty title="Nothing big missing" text="You already have the most asked-for skills for this role." />
      ) : (
        <div>
          <SectionTitle hint={<span className="flex items-center gap-1.5"><ShieldCheck className="h-3.5 w-3.5 text-emerald-600" /> Every link comes from our checked list. We never show a course we have not verified.</span>}>
            Learning steps
          </SectionTitle>
          {steps.map((s, i) => <Step key={s.skill_id} step={s} last={i === steps.length - 1} canTrack={!!user} onToggle={() => toggle(s)} />)}
        </div>
      ))}
    </div>
  );
}
