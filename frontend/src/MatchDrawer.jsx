// "Check my fit": compare the current resume with one job.
import { ExternalLink, Lightbulb } from "lucide-react";
import { api } from "./api.js";
import { Badge, Chip, Drawer, ErrorBox, LEVEL_STYLE, Ring, STATUS_STYLE, SectionTitle, Spinner } from "./components.jsx";
import { useLoad } from "./store.jsx";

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

          {data.tips.length > 0 && (
            <div className="rounded-2xl bg-amber-50 p-4">
              <p className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-amber-900"><Lightbulb className="h-4 w-4" /> What to do</p>
              <ul className="list-disc space-y-1 pl-5 text-sm text-amber-900">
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
          </div>
          {job.url && (
            <a href={job.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700">
              Apply on company site <ExternalLink className="h-4 w-4" />
            </a>
          )}
          <div className="flex flex-wrap gap-1.5">{job.skills.map((s) => <Chip key={s}>{s}</Chip>)}</div>
          <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700">{job.text}</pre>
          <p className="text-xs text-slate-400">Source dataset: {job.source}</p>
        </div>
      )}
    </Drawer>
  );
}
