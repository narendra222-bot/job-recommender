// "Check my fit": compare the current resume with one job.
import { ExternalLink, Lightbulb, Sparkles } from "lucide-react";
import { api } from "./api.js";
import SaveJob from "./SaveJob.jsx";
import { Badge, Chip, Drawer, ErrorBox, LEVEL_STYLE, Ring, STATUS_STYLE, SectionTitle, Spinner } from "./components.jsx";
import { useLoad } from "./store.jsx";

// "Why this job": local AI text when Ollama runs, otherwise a plain summary.
function WhyCard({ resumeId, jobId }) {
  const { data, error } = useLoad(() => api.explain(resumeId, jobId), [resumeId, jobId]);
  if (error) return null;
  return (
    <div className="keep-light relative overflow-hidden rounded-2xl bg-ink p-5 text-surface">
      <div className="pointer-events-none absolute -right-10 -top-10 size-36 rounded-full bg-accent/20 animate-[pulse_4s_ease-in-out_infinite]" />
      <p className="relative mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-accent">
        <Sparkles className="size-4" /> Why this job
        {data && <span className="rounded-full bg-white/10 px-2 py-0.5 text-[10px] tracking-normal text-surface/70">{data.source === "llm" ? `AI · ${data.model} (on this computer)` : "Summary"}</span>}
      </p>
      {data ? <p className="relative text-[15px] leading-relaxed text-surface/90">{data.text}</p>
        : <div className="relative space-y-2"><div className="h-3 w-full animate-pulse rounded bg-white/10" /><div className="h-3 w-4/5 animate-pulse rounded bg-white/10" /><div className="h-3 w-3/5 animate-pulse rounded bg-white/10" />
            <p className="pt-1 text-xs text-surface/50">Writing your explanation… the AI runs on this computer, so the first one can take about 15 seconds.</p></div>}
    </div>
  );
}

export function MatchDrawer({ resumeId, jobId, onClose }) {
  const { data, error } = useLoad(() => api.match(resumeId, jobId), [resumeId, jobId]);
  return (
    <Drawer onClose={onClose}>
      <ErrorBox error={error} />
      {!data && !error && <Spinner label="Comparing your resume with this job..." />}
      {data && (
        <div className="space-y-6">
          <div className="pr-8">
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">Resume check</p>
            <h2 className="mt-1 text-xl font-semibold text-slate-900">{data.job.title}</h2>
            <p className="text-sm text-slate-500">{data.job.company} · {data.job.family_name} · <span className="capitalize">{data.job.seniority}</span></p>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col items-center rounded-2xl border border-slate-200 p-4">
              <Ring score={data.skill_match} size={104} label="skill match" />
              <p className="mt-2 text-center text-xs text-slate-500">{data.good_match ? "Good match: you have most of the skills." : "Below 50%: a few key skills are missing."}</p>
            </div>
            <div className="flex flex-col items-center rounded-2xl border border-slate-200 p-4">
              <Ring score={data.quality_score} size={104} label="health" />
              <p className="mt-2 text-center text-xs text-slate-500">General checks recruiters and ATS tools care about.</p>
            </div>
          </div>

          <WhyCard resumeId={resumeId} jobId={jobId} />

          {data.tips.length > 0 && (
            <div className="rounded-2xl bg-accent-l p-4">
              <p className="mb-2 flex items-center gap-1.5 text-sm font-bold text-accent-d"><Lightbulb className="h-4 w-4" /> What to do</p>
              <ul className="list-disc space-y-1 pl-5 text-sm text-accent-d">
                {data.tips.map((t) => <li key={t}>{t}</li>)}
              </ul>
            </div>
          )}

          <div>
            <SectionTitle hint="Skills this job asks for.">Skills</SectionTitle>
            <div className="flex flex-wrap gap-1.5">
              {data.have.map((s) => <Chip key={s} kind="have">{s}</Chip>)}
              {data.implied.map((s) => <Chip key={s} kind="have" title="We assume you know this because of a related skill">{s}*</Chip>)}
              {data.missing.map((s) => <Chip key={s} kind="missing">{s}</Chip>)}
              {!data.have.length && !data.missing.length && <p className="text-sm text-slate-500">No specific skills listed in this posting.</p>}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 p-4 text-sm">
            <p className="mb-1 font-semibold text-slate-800">Level</p>
            <div className="mb-1 flex items-center gap-2">
              You: <Badge className={LEVEL_STYLE[data.level.yours]}>{data.level.yours}</Badge>
              Job: <Badge className={LEVEL_STYLE[data.level.job]}>{data.level.job}</Badge>
            </div>
            <p className="text-slate-600">{data.level.note}</p>
          </div>

          <div>
            <SectionTitle>Resume checklist</SectionTitle>
            <div className="divide-y divide-slate-100 rounded-2xl border border-slate-200">
              {data.checks.map((c) => (
                <div key={c.id} className="flex items-start gap-3 p-3">
                  <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${STATUS_STYLE[c.status].dot}`} />
                  <div className="flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-medium text-slate-800">{c.title}</p>
                      <span className={`text-xs font-medium ${STATUS_STYLE[c.status].text}`}>{STATUS_STYLE[c.status].label}</span>
                    </div>
                    <p className="text-xs text-slate-500">{c.detail}</p>
                    {c.tip && <p className="mt-1 text-xs text-slate-600">{c.tip}</p>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </Drawer>
  );
}

export function JobDrawer({ id, onClose }) {
  const { data: job, error } = useLoad(() => api.job(id), [id]);
  return (
    <Drawer onClose={onClose}>
      <ErrorBox error={error} />
      {!job && !error && <Spinner />}
      {job && (
        <div className="space-y-5">
          <div className="pr-8">
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">{job.family_name}</p>
            <h2 className="mt-1 text-xl font-semibold text-slate-900">{job.title}</h2>
            <p className="text-sm text-slate-500">{job.company} · {job.location || job.country}{job.posted_at && ` · posted ${job.posted_at}`}</p>
            {job.salary && <p className="mt-2 inline-flex rounded-full bg-emerald-50 px-3 py-1 text-sm font-bold text-emerald-700">{job.salary}</p>}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {job.url && (
              <a href={job.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 rounded-full bg-ink px-5 py-2.5 text-sm font-bold text-surface hover:-translate-y-0.5 transition">
                Apply on company site <ExternalLink className="h-4 w-4" />
              </a>
            )}
            <SaveJob jobId={job.id} size="md" />
          </div>
          <div className="flex flex-wrap gap-1.5">{job.skills.map((s) => <Chip key={s}>{s}</Chip>)}</div>
          <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700">{job.text}</pre>
          <p className="text-xs text-slate-400">Source dataset: {job.source}</p>
        </div>
      )}
    </Drawer>
  );
}
