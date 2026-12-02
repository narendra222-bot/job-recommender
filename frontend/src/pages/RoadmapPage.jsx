import { useEffect, useState } from "react";
import { BookOpen, CheckCircle2, ExternalLink, ShieldCheck } from "lucide-react";
import { api } from "../api.js";
import { Button, Card, Chip, Empty, ErrorBox, ShareBar, Spinner } from "../components.jsx";
import { useFamilies } from "./JobsPage.jsx";

function Step({ step, last }) {
  const r = step.resource;
  return (
    <div className="relative flex gap-4">
      <div className="flex flex-col items-center">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white">{step.step}</div>
        {!last && <div className="w-0.5 flex-1 bg-brand-100" />}
      </div>
      <Card className="mb-4 flex-1">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-lg font-semibold text-slate-900">{step.skill}</h3>
          {step.share >= 0.01 && <ShareBar value={step.share} />}
        </div>
        <p className="mt-1 text-sm text-slate-600">{step.why}</p>
        {r ? (
          <a
            href={r.url}
            target="_blank"
            rel="noreferrer"
            className="mt-3 flex items-center gap-3 rounded-lg border border-slate-200 p-3 transition hover:border-brand-500 hover:bg-brand-50"
          >
            <BookOpen className="h-5 w-5 shrink-0 text-brand-600" />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-slate-800">{r.title}</p>
              <p className="text-xs text-slate-500">
                {r.provider} · {r.type} · <span className="text-emerald-700">link checked</span>
              </p>
            </div>
            <ExternalLink className="h-4 w-4 text-slate-400" />
          </a>
        ) : (
          <p className="mt-3 rounded-lg bg-slate-50 p-3 text-sm text-slate-500">{step.resource_note}</p>
        )}
      </Card>
    </div>
  );
}

export default function RoadmapPage({ resume, go, family, setFamily }) {
  const families = useFamilies();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  // No role picked yet: use the role that shows up most in the student's top jobs.
  useEffect(() => {
    if (!resume || family) return;
    api
      .recommendations(resume.id, { k: 10, rerank: false })
      .then((d) => {
        const counts = {};
        for (const r of d.results) counts[r.family] = (counts[r.family] || 0) + 1;
        const best = Object.entries(counts).sort((a, b) => b[1] - a[1])[0];
        setFamily(best ? best[0] : "software_engineering");
      })
      .catch(() => setFamily("software_engineering"));
  }, [resume, family, setFamily]);

  useEffect(() => {
    if (!resume || !family) return;
    setLoading(true);
    setError(null);
    api
      .roadmap(resume.id, family, 8)
      .then(setData)
      .catch(setError)
      .finally(() => setLoading(false));
  }, [resume, family]);

  if (!resume) {
    return <Empty title="No resume yet" text="Upload your resume to get a learning roadmap." action={<Button onClick={() => go("upload")}>Upload resume</Button>} />;
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Your skill roadmap</h1>
          <p className="mt-1 text-slate-500">What to learn next for a role, in order, with free resources.</p>
        </div>
        <select value={family} onChange={(e) => setFamily(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
          {!family && <option value="">Choosing a role...</option>}
          {families.map((f) => (
            <option key={f.id} value={f.id}>
              {f.name}
            </option>
          ))}
        </select>
      </header>

      <ErrorBox error={error} />
      {(loading || !family) && <Spinner label="Building your roadmap..." />}

      {!loading && data && (
        <>
          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <h2 className="flex items-center gap-2 font-semibold text-slate-800">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" /> You already have
              </h2>
              <p className="mb-3 text-xs text-slate-500">In-demand skills for {data.family_name}. * means we guessed it from a skill you listed.</p>
              <div className="flex flex-wrap gap-1.5">
                {data.have.length === 0 && <p className="text-sm text-slate-500">None of the top skills yet. That is fine, start with step 1.</p>}
                {data.have.map((h) => (
                  <Chip key={h.skill} kind="have" title={`Asked in ${Math.round(h.share * 100)}% of jobs`}>
                    {h.skill}
                    {h.implied && "*"}
                  </Chip>
                ))}
              </div>
            </Card>
            <Card>
              <h2 className="font-semibold text-slate-800">Missing (most asked first)</h2>
              <p className="mb-3 text-xs text-slate-500">Based on {data.jobs} {data.family_name} jobs in our data.</p>
              <div className="space-y-1.5">
                {data.gaps.map((g) => (
                  <div key={g.skill} className="flex items-center justify-between gap-3 text-sm">
                    <span className="text-slate-700">{g.skill}</span>
                    <ShareBar value={g.share} />
                  </div>
                ))}
              </div>
              {data.soft_skills.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  <span className="text-xs text-slate-500">Also show:</span>
                  {data.soft_skills.map((s) => (
                    <Chip key={s.skill} kind="soft">{s.skill}</Chip>
                  ))}
                </div>
              )}
            </Card>
          </div>

          {data.steps.length === 0 ? (
            <Empty title="Nothing big missing" text="You already have the most asked-for skills for this role." />
          ) : (
            <div>
              <h2 className="mb-1 text-lg font-semibold text-slate-800">Learning steps</h2>
              <p className="mb-4 flex items-center gap-1.5 text-sm text-slate-500">
                <ShieldCheck className="h-4 w-4 text-emerald-600" /> Every link comes from our checked list. We never show a course we have not verified.
              </p>
              {data.steps.map((s, i) => (
                <Step key={s.skill_id} step={s} last={i === data.steps.length - 1} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
