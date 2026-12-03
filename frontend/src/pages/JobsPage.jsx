import { useEffect, useState } from "react";
import { Briefcase, FileSearch, MapPin, SlidersHorizontal, ThumbsDown, ThumbsUp } from "lucide-react";
import { api } from "../api.js";
import SaveJob from "../SaveJob.jsx";
import { Badge, Button, Card, Chip, Empty, ErrorBox, LEVEL_STYLE, PageHeader, Skeleton } from "../components.jsx";
import { useFamilies } from "../hooks.js";
import { JobDrawer, MatchDrawer } from "../MatchDrawer.jsx";
import { go, useApp, useLoad } from "../store.jsx";

const PART_NAMES = { semantic: "Meaning", skills: "Skills", seniority: "Level", recency: "New", cross_encoder: "Reranker" };
const GRADES = [
  { v: 0, label: "0", title: "Unrelated" },
  { v: 1, label: "1", title: "Nearby field" },
  { v: 2, label: "2", title: "Possible match" },
  { v: 3, label: "3", title: "Strong match" },
];

function Feedback({ resumeId, jobId, value, onChange, grader }) {
  const send = async (kind, v) => {
    const prev = value;
    onChange({ ...value, [kind]: v }); // optimistic
    try {
      await api.sendFeedback({ resume_id: resumeId, job_id: jobId, kind, value: v ?? 0, grader: kind === "grade" ? grader : "" });
    } catch {
      onChange(prev);
    }
  };
  if (grader) {
    return (
      <div className="flex items-center gap-1" title="Grade this job for this resume">
        <span className="mr-1 text-xs font-medium text-amber-700">Grade</span>
        {GRADES.map((g) => (
          <button key={g.v} title={g.title} onClick={() => send("grade", g.v)}
            className={`h-7 w-7 rounded-lg text-xs font-semibold ring-1 ring-inset transition ${
              value?.grade === g.v ? "bg-amber-500 text-white ring-amber-500" : "bg-surface text-slate-600 ring-slate-300 hover:ring-amber-400"}`}>
            {g.label}
          </button>
        ))}
      </div>
    );
  }
  const t = value?.thumb;
  return (
    <div className="flex items-center gap-1">
      <button onClick={() => send("thumb", t === 1 ? null : 1)} title="Good suggestion"
        className={`rounded-lg p-1.5 transition ${t === 1 ? "bg-emerald-50 text-emerald-600" : "text-slate-400 hover:bg-slate-100 hover:text-slate-700"}`}>
        <ThumbsUp className="h-4 w-4" />
      </button>
      <button onClick={() => send("thumb", t === -1 ? null : -1)} title="Not relevant"
        className={`rounded-lg p-1.5 transition ${t === -1 ? "bg-rose-50 text-rose-600" : "text-slate-400 hover:bg-slate-100 hover:text-slate-700"}`}>
        <ThumbsDown className="h-4 w-4" />
      </button>
    </div>
  );
}

function JobCard({ job, resumeId, feedback, setFeedback, grader, onOpen, onCheck }) {
  return (
    <Card className="transition hover:border-brand-200 hover:shadow-md">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <div className="flex items-start gap-3">
            <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-xs font-semibold text-slate-500">{job.rank}</span>
            <div className="min-w-0">
              <button onClick={onOpen} className="text-left text-[17px] font-semibold text-slate-900 hover:text-brand-700">{job.title}</button>
              <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-slate-500">
                <span className="font-medium text-slate-600">{job.company}</span>
                {job.location && <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" />{job.location}</span>}
                {job.remote && <Badge className="bg-brand-50 text-brand-700">Remote</Badge>}
                <Badge className={LEVEL_STYLE[job.seniority]}>{job.seniority}</Badge>
              </div>
            </div>
          </div>
        </div>
        <div className="text-right">
          <p className="text-[28px] font-semibold leading-none tabular-nums text-brand-700">{Math.round(job.score * 100)}</p>
          <p className="mt-1 text-[11px] text-slate-400">match score</p>
        </div>
      </div>

      <div className="mt-4 space-y-2 pl-10">
        <div className="flex flex-wrap gap-1.5">
          {job.matched_skills.map((s) => <Chip key={s} kind="have">{s}</Chip>)}
          {job.missing_skills.map((s) => <Chip key={s} kind="missing">{s}</Chip>)}
        </div>
        <p className="text-sm text-slate-600">{job.seniority_note}</p>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pl-10 pt-3">
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
          {Object.entries(job.parts).map(([k, v]) => (
            <span key={k}>{PART_NAMES[k] || k} <b className="font-semibold tabular-nums text-slate-700">{Math.round(v * 100)}</b></span>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <Feedback resumeId={resumeId} jobId={job.job_id} value={feedback} onChange={setFeedback} grader={grader} />
          <SaveJob jobId={job.job_id} />
          <Button size="sm" variant="ghost" onClick={onCheck}><FileSearch className="h-3.5 w-3.5" /> Check my fit</Button>
        </div>
      </div>
    </Card>
  );
}

export default function JobsPage() {
  const { resume, family, setFamily, grader } = useApp();
  const families = useFamilies();
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [rerank, setRerank] = useState(true);
  const [openId, setOpenId] = useState(null);
  const [checkId, setCheckId] = useState(null);
  const [feedback, setFeedback] = useState({});

  const { data, error, loading } = useLoad(
    () => (resume ? api.recommendations(resume.id, { k: 15, family, remote_only: remoteOnly || undefined, rerank }) : null),
    [resume?.id, family, remoteOnly, rerank],
  );
  useEffect(() => {
    if (resume) api.feedback(resume.id, grader).then(setFeedback).catch(() => setFeedback({}));
  }, [resume, grader]);

  if (!resume) {
    return <Empty icon={Briefcase} title="No resume yet" text="Upload your resume first to see matching jobs."
      action={<Button onClick={() => go("upload")}>Upload resume</Button>} />;
  }

  const select = "rounded-xl border border-slate-300 bg-surface px-3 py-2 text-sm outline-none focus:border-brand-500";
  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Jobs" title="Matching jobs"
        subtitle={`Ranked by meaning, skill overlap, level and freshness.${data ? ` Your level looks ${data.your_level}.` : ""}`} />

      <Card className="flex flex-wrap items-center gap-3 p-3">
        <SlidersHorizontal className="ml-1 h-4 w-4 text-slate-400" />
        <select value={family} onChange={(e) => setFamily(e.target.value)} className={select}>
          <option value="">All roles</option>
          {families.map((f) => <option key={f.id} value={f.id}>{f.name} ({f.jobs})</option>)}
        </select>
        <label className="flex items-center gap-2 text-sm text-slate-600">
          <input type="checkbox" checked={remoteOnly} onChange={(e) => setRemoteOnly(e.target.checked)} className="accent-brand-600" /> Remote only
        </label>
        <label className="flex items-center gap-2 text-sm text-slate-600" title="Re-score the top 50 with a cross-encoder model">
          <input type="checkbox" checked={rerank} onChange={(e) => setRerank(e.target.checked)} className="accent-brand-600" /> AI rerank
        </label>
        {grader && <span className="ml-auto rounded-lg bg-amber-50 px-2.5 py-1 text-xs text-amber-800">Grader mode: grade each job 0–3 for this resume</span>}
      </Card>

      <ErrorBox error={error} />
      {data?.notes?.map((n) => <p key={n} className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">⚠ {n}</p>)}
      {loading && <div className="space-y-4"><Skeleton className="h-44" /><Skeleton className="h-44" /><Skeleton className="h-44" /></div>}
      {!loading && data && data.results.length === 0 && <Empty title="No jobs found" text="Try another role or turn off Remote only." />}
      {!loading && data && (
        <div className="space-y-4">
          {data.results.map((j) => (
            <JobCard key={j.job_id} job={j} resumeId={resume.id} grader={grader}
              feedback={feedback[j.job_id]} setFeedback={(v) => setFeedback((f) => ({ ...f, [j.job_id]: v }))}
              onOpen={() => setOpenId(j.job_id)} onCheck={() => setCheckId(j.job_id)} />
          ))}
        </div>
      )}
      {openId && <JobDrawer id={openId} onClose={() => setOpenId(null)} />}
      {checkId && <MatchDrawer resumeId={resume.id} jobId={checkId} onClose={() => setCheckId(null)} />}
    </div>
  );
}
