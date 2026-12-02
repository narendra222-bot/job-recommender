import { useEffect, useState } from "react";
import { ExternalLink, MapPin, X } from "lucide-react";
import { api } from "../api.js";
import { Badge, Button, Card, Chip, Empty, ErrorBox, LEVEL_STYLE, Spinner } from "../components.jsx";

export function useFamilies() {
  const [families, setFamilies] = useState([]);
  useEffect(() => {
    api.families().then(setFamilies).catch(() => setFamilies([]));
  }, []);
  return families;
}

function ScoreParts({ parts }) {
  const names = { semantic: "Meaning", skills: "Skills", seniority: "Level", recency: "New", cross_encoder: "Reranker" };
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
      {Object.entries(parts).map(([k, v]) => (
        <span key={k}>
          {names[k] || k} <span className="font-semibold tabular-nums text-slate-700">{Math.round(v * 100)}</span>
        </span>
      ))}
    </div>
  );
}

function JobCard({ job, onOpen }) {
  return (
    <Card className="transition hover:border-brand-500">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <button onClick={onOpen} className="text-left text-lg font-semibold text-slate-900 hover:text-brand-700">
            {job.rank}. {job.title}
          </button>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-sm text-slate-500">
            <span>{job.company}</span>
            {job.location && (
              <span className="flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5" /> {job.location}
              </span>
            )}
            {job.remote && <Badge className="bg-brand-50 text-brand-700">Remote</Badge>}
            <Badge className={LEVEL_STYLE[job.seniority]}>{job.seniority}</Badge>
          </div>
        </div>
        <div className="text-right">
          <p className="text-2xl font-bold tabular-nums text-brand-700">{Math.round(job.score * 100)}</p>
          <p className="text-xs text-slate-400">match score</p>
        </div>
      </div>

      <div className="mt-4 space-y-2">
        {job.matched_skills.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {job.matched_skills.map((s) => (
              <Chip key={s} kind="have">{s}</Chip>
            ))}
          </div>
        )}
        {job.missing_skills.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {job.missing_skills.map((s) => (
              <Chip key={s} kind="missing">{s}</Chip>
            ))}
          </div>
        )}
        <p className="text-sm text-slate-600">{job.seniority_note}</p>
        <ScoreParts parts={job.parts} />
      </div>
    </Card>
  );
}

function JobDrawer({ id, onClose }) {
  const [job, setJob] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    api.job(id).then(setJob).catch(setError);
  }, [id]);
  return (
    <div className="fixed inset-0 z-20 flex justify-end bg-slate-900/30" onClick={onClose}>
      <div className="h-full w-full max-w-2xl overflow-y-auto bg-white p-6 shadow-xl" onClick={(e) => e.stopPropagation()}>
        <button onClick={onClose} className="float-right text-slate-400 hover:text-slate-700">
          <X className="h-5 w-5" />
        </button>
        <ErrorBox error={error} />
        {!job && !error && <Spinner />}
        {job && (
          <div className="space-y-4">
            <div>
              <h2 className="pr-8 text-xl font-bold text-slate-900">{job.title}</h2>
              <p className="text-slate-500">
                {job.company} · {job.location || job.country} {job.posted_at && `· posted ${job.posted_at}`}
              </p>
            </div>
            {job.url && (
              <a href={job.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm font-semibold text-brand-600 hover:underline">
                Open the job posting <ExternalLink className="h-4 w-4" />
              </a>
            )}
            <div className="flex flex-wrap gap-1.5">
              {job.skills.map((s) => (
                <Chip key={s}>{s}</Chip>
              ))}
            </div>
            <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700">{job.text}</pre>
            <p className="text-xs text-slate-400">Source dataset: {job.source}</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default function JobsPage({ resume, go, family, setFamily }) {
  const families = useFamilies();
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [rerank, setRerank] = useState(true);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [openId, setOpenId] = useState(null);

  useEffect(() => {
    if (!resume) return;
    setLoading(true);
    setError(null);
    api
      .recommendations(resume.id, { k: 15, family, remote_only: remoteOnly || undefined, rerank })
      .then(setData)
      .catch(setError)
      .finally(() => setLoading(false));
  }, [resume, family, remoteOnly, rerank]);

  if (!resume) {
    return <Empty title="No resume yet" text="Upload your resume first to see matching jobs." action={<Button onClick={() => go("upload")}>Upload resume</Button>} />;
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Matching jobs</h1>
          <p className="mt-1 text-slate-500">
            Ranked by meaning, skill overlap, level and freshness.
            {data && ` Your level looks: ${data.your_level}.`}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <select value={family} onChange={(e) => setFamily(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-3 py-2">
            <option value="">All roles</option>
            {families.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name} ({f.jobs})
              </option>
            ))}
          </select>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={remoteOnly} onChange={(e) => setRemoteOnly(e.target.checked)} /> Remote only
          </label>
          <label className="flex items-center gap-2" title="Re-score the top 50 with a cross-encoder model (slower, often better order)">
            <input type="checkbox" checked={rerank} onChange={(e) => setRerank(e.target.checked)} /> Rerank
          </label>
        </div>
      </header>

      <ErrorBox error={error} />
      {data?.notes?.map((n) => (
        <p key={n} className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">⚠ {n}</p>
      ))}
      {loading && <Spinner label="Finding jobs..." />}
      {!loading && data && data.results.length === 0 && <Empty title="No jobs found" text="Try another role or turn off Remote only." />}
      {!loading && data && (
        <div className="space-y-4">
          {data.results.map((j) => (
            <JobCard key={j.job_id} job={j} onOpen={() => setOpenId(j.job_id)} />
          ))}
        </div>
      )}
      {data && data.results.length > 0 && (
        <Card className="flex flex-wrap items-center justify-between gap-3 bg-brand-50">
          <p className="text-sm text-slate-700">Want to close the gaps for one of these roles?</p>
          <Button onClick={() => go("roadmap")}>Build my skill roadmap</Button>
        </Card>
      )}
      {openId && <JobDrawer id={openId} onClose={() => setOpenId(null)} />}
    </div>
  );
}
