import { useEffect, useState } from "react";
import { Briefcase, FileSearch, LayoutGrid, List, Wallet, MapPin, SlidersHorizontal, ThumbsDown, ThumbsUp } from "lucide-react";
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

// Placeholder card shaped like a job card while jobs load.
function JobSkeleton() {
  return (
    <div className="rounded-2xl border border-ink/[.06] bg-surface p-5">
      <div className="flex items-start gap-3"><div className="shimmer size-11 rounded-2xl" /><div className="flex-1 space-y-2"><div className="shimmer h-4 w-3/4 rounded" /><div className="shimmer h-3 w-1/2 rounded" /></div><div className="shimmer size-14 rounded-full" /></div>
      <div className="mt-5 flex gap-1.5"><div className="shimmer h-6 w-16 rounded-full" /><div className="shimmer h-6 w-20 rounded-full" /><div className="shimmer h-6 w-14 rounded-full" /></div>
      <div className="shimmer mt-4 h-3 w-full rounded" /><div className="shimmer mt-2 h-3 w-2/3 rounded" />
      <div className="mt-6 flex justify-end gap-2"><div className="shimmer h-7 w-16 rounded-full" /><div className="shimmer h-7 w-28 rounded-full" /></div>
    </div>
  );
}

// Company "logo": initials on a colour picked from the company name.
const LOGO_COLORS = ["#b98b6e", "#657a4a", "#8a6248", "#5d5751", "#c79d6a", "#a9523b", "#4f6239", "#6c4b37"];
export function CompanyLogo({ name = "", size = 44 }) {
  const words = name.replace(/[^\p{L}\p{N} ]/gu, " ").trim().split(/\s+/).filter(Boolean);
  const initials = (words.length > 1 ? words[0][0] + words[1][0] : (words[0] || "?").slice(0, 2)).toUpperCase();
  let h = 0;
  for (const c of name) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return (
    <span className="grid shrink-0 place-items-center rounded-2xl font-bold text-white shadow-[inset_0_-8px_16px_rgba(0,0,0,.15)]"
      style={{ width: size, height: size, background: LOGO_COLORS[h % LOGO_COLORS.length], fontSize: size * 0.36 }}>{initials}</span>
  );
}

function JobCard({ job, resumeId, feedback, setFeedback, grader, onOpen, onCheck, index }) {
  const score = Math.round(job.score * 100);
  return (
    <Card className="group flex h-full flex-col animate-rise hover:-translate-y-1" style={{ animationDelay: `${Math.min(index, 8) * 50}ms` }}>
      <div className="flex items-start gap-3">
        <CompanyLogo name={job.company} />
        <div className="min-w-0 flex-1">
          <button onClick={onOpen} className="block text-left text-[17px] font-bold leading-snug tracking-[-0.02em] text-ink hover:text-accent-d">{job.title}</button>
          <p className="mt-0.5 truncate text-sm font-medium text-slate-600">{job.company}</p>
        </div>
        <div className="relative grid size-14 shrink-0 place-items-center" title="Match score">
          <svg viewBox="0 0 36 36" className="absolute inset-0 -rotate-90"><circle cx="18" cy="18" r="15.5" fill="none" stroke="currentColor" strokeWidth="3" className="text-dim2" />
            <circle cx="18" cy="18" r="15.5" fill="none" stroke="#b98b6e" strokeWidth="3" strokeLinecap="round" pathLength="100" strokeDasharray={`${score} 100`} /></svg>
          <span className="text-sm font-bold tabular-nums text-ink">{score}</span>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-500">
        <span className="rounded-full bg-dim px-2 py-0.5 font-bold text-slate-500">#{job.rank}</span>
        {job.location && <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" />{job.location}</span>}
        {job.remote && <Badge className="bg-brand-50 text-brand-700">Remote</Badge>}
        <Badge className={LEVEL_STYLE[job.seniority]}>{job.seniority}</Badge>
        {job.old && <span className="rounded-full bg-dim2 px-2 py-0.5 text-[11px] font-bold text-slate-500" title={`Posted ${job.posted_at}. It may be closed.`}>Older post</span>}
      </div>
      {job.salary && (
        <p className="mt-2 inline-flex w-fit items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-bold text-emerald-700">
          <Wallet className="size-3.5" /> {job.salary}
        </p>
      )}

      <div className="mt-4 flex flex-wrap gap-1.5">
        {job.matched_skills.map((s) => <Chip key={s} kind="have">{s}</Chip>)}
        {job.missing_skills.map((s) => <Chip key={s} kind="missing">{s}</Chip>)}
      </div>
      <p className="mt-3 text-sm text-slate-600">{job.seniority_note}</p>

      <div className="mt-auto pt-4">
        <div className="grid grid-cols-[repeat(auto-fit,minmax(3.2rem,1fr))] gap-2 border-t border-ink/[.06] pt-3">
          {Object.entries(job.parts).map(([k, v]) => (
            <div key={k} title={`${PART_NAMES[k] || k}: ${Math.round(v * 100)}`}>
              <p className="truncate text-[10px] font-bold uppercase tracking-wider text-slate-400">{PART_NAMES[k] || k}</p>
              <div className="mt-1 h-1 overflow-hidden rounded-full bg-dim2"><div className="h-full rounded-full bg-accent" style={{ width: `${Math.round(v * 100)}%` }} /></div>
            </div>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
          <Feedback resumeId={resumeId} jobId={job.job_id} value={feedback} onChange={setFeedback} grader={grader} />
          <div className="flex items-center gap-2">
            <SaveJob jobId={job.job_id} />
            <Button size="sm" variant="ghost" onClick={onCheck}><FileSearch className="h-3.5 w-3.5" /> Check my fit</Button>
          </div>
        </div>
      </div>
    </Card>
  );
}

export default function JobsPage() {
  const { resume, family, setFamily, grader } = useApp();
  const families = useFamilies();
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [hideOld, setHideOld] = useState(false);
  const [country, setCountry] = useState(() => { try { return localStorage.getItem("careerai.jobsCountry") || ""; } catch { return ""; } });
  const pickCountry = (c) => { setCountry(c); try { localStorage.setItem("careerai.jobsCountry", c); } catch { /* ignore */ } };
  const [view, setView] = useState(() => { try { return localStorage.getItem("careerai.jobsView") || "grid"; } catch { return "grid"; } });
  const pickView = (v) => { setView(v); try { localStorage.setItem("careerai.jobsView", v); } catch { /* ignore */ } };
  const [rerank, setRerank] = useState(true);
  const [openId, setOpenId] = useState(null);
  const [checkId, setCheckId] = useState(null);
  const [feedback, setFeedback] = useState({});

  // Two steps: the fast first-stage ranking shows at once; when "AI rerank" is on, the
  // AI-ordered list (a few seconds on a laptop CPU) replaces it when ready.
  const params = { k: 15, family, remote_only: remoteOnly || undefined, country: country || undefined, hide_old: hideOld || undefined };
  const fast = useLoad(() => (resume ? api.recommendations(resume.id, { ...params, rerank: false }) : null),
    [resume?.id, family, remoteOnly, country, hideOld]);
  const slow = useLoad(() => (resume && rerank ? api.recommendations(resume.id, { ...params, rerank: true }) : null),
    [resume?.id, family, remoteOnly, country, hideOld, rerank]);
  const reordering = rerank && slow.loading && !!fast.data;
  const data = rerank && slow.data ? slow.data : fast.data;
  const error = fast.error || (rerank ? slow.error : null);
  const loading = !data && (fast.loading || slow.loading);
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
        <select value={country} onChange={(e) => pickCountry(e.target.value)} className={select} aria-label="Where">
          <option value="">Anywhere</option>
          <option value="IN">India + remote</option>
        </select>
        <label className="flex items-center gap-2 text-sm text-slate-600">
          <input type="checkbox" checked={remoteOnly} onChange={(e) => setRemoteOnly(e.target.checked)} className="accent-brand-600" /> Remote only
        </label>
        <label className="flex items-center gap-2 text-sm text-slate-600" title="Leave out posts more than a year older than the newest ones">
          <input type="checkbox" checked={hideOld} onChange={(e) => setHideOld(e.target.checked)} className="accent-brand-600" /> Hide older posts
        </label>
        <label className="flex items-center gap-2 text-sm text-slate-600" title="Re-score the top 50 with a cross-encoder model">
          <input type="checkbox" checked={rerank} onChange={(e) => setRerank(e.target.checked)} className="accent-brand-600" /> AI rerank
          {reordering && <span className="ml-1 inline-flex items-center gap-1 rounded-full bg-accent-l px-2 py-0.5 text-[11px] font-bold text-accent-d"><span className="size-1.5 animate-pulse rounded-full bg-accent" /> improving order…</span>}
        </label>
        <div className="ml-auto inline-flex rounded-full bg-dim p-1" role="group" aria-label="Layout">
          {[["grid", LayoutGrid], ["list", List]].map(([v, Icon]) => (
            <button key={v} onClick={() => pickView(v)} title={v === "grid" ? "Grid" : "List"} aria-pressed={view === v}
              className={`rounded-full p-1.5 transition ${view === v ? "bg-ink text-surface" : "text-slate-500 hover:text-ink"}`}><Icon className="size-4" /></button>
          ))}
        </div>
        {grader && <span className=" rounded-lg bg-amber-50 px-2.5 py-1 text-xs text-amber-800">Grader mode: grade each job 0–3 for this resume</span>}
      </Card>

      <ErrorBox error={error} />
      {data?.notes?.map((n) => <p key={n} className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">⚠ {n}</p>)}
      {loading && <div className={`grid gap-4 ${view === "grid" ? "md:grid-cols-2 xl:grid-cols-3" : ""}`}>{[0, 1, 2, 3, 4, 5].map((i) => <JobSkeleton key={i} />)}</div>}
      {!loading && data && data.results.length === 0 && <Empty title="No jobs found" text="Try another role, Anywhere, or turn off Remote only." />}
      {!loading && data && (
        <div className={`grid gap-4 ${view === "grid" ? "md:grid-cols-2 xl:grid-cols-3" : ""}`}>
          {data.results.map((j, i) => (
            <JobCard key={j.job_id} index={i} job={j} resumeId={resume.id} grader={grader}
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
