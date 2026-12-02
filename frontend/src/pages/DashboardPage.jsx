import { ArrowRight, Briefcase, FileCheck2, FileUp, Sparkles, Target, Zap } from "lucide-react";
import { api } from "../api.js";
import { Badge, Button, Card, Empty, ErrorBox, LEVEL_STYLE, PageHeader, Ring, STATUS_STYLE, SectionTitle, Skeleton, Stat, scoreColor } from "../components.jsx";
import { go, useApp, useLoad } from "../store.jsx";

export default function DashboardPage() {
  const { resume, setFamily, user } = useApp();

  const ready = useLoad(() => (resume ? api.readiness(resume.id) : null), [resume?.id, user?.id]);
  const best = ready.data?.roles?.[0];
  const road = useLoad(() => (resume && best ? api.roadmap(resume.id, best.family, 6) : null), [resume?.id, best?.family, user?.id]);
  const jobs = useLoad(() => (resume ? api.recommendations(resume.id, { k: 4, rerank: false }) : null), [resume?.id]);
  const topJob = jobs.data?.results?.[0];
  const health = useLoad(() => (resume && topJob ? api.match(resume.id, topJob.job_id) : null), [resume?.id, topJob?.job_id]);

  if (!resume) {
    return (
      <Empty icon={FileUp} title="Start by uploading your resume"
        text="We read your resume, find your skills, and show the roles you fit, matching jobs, and what to learn next."
        action={<Button onClick={() => go("upload")}>Upload resume <ArrowRight className="h-4 w-4" /></Button>} />
    );
  }

  const bestStep = road.data?.steps?.slice().sort((a, b) => b.more_jobs - a.more_jobs)[0];
  const openRole = (family, page = "roadmap") => {
    setFamily(family);
    go(page);
  };

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Dashboard" title={user ? `Hi ${user.name.split(" ")[0]}, here is where you stand` : "Here is where you stand"}
        subtitle={`Based on ${resume.filename} and thousands of real tech job postings.`}
        actions={<Button variant="ghost" onClick={() => go("upload")}><FileUp className="h-4 w-4" /> New resume</Button>} />
      <ErrorBox error={ready.error} />

      <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
        {/* Best fit */}
        {best ? (
          <Card className="relative overflow-hidden p-6">
            <div className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-brand-50" />
            <div className="relative flex flex-wrap items-center gap-6">
              <Ring score={best.score_with_progress} size={132} />
              <div className="min-w-0 flex-1">
                <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-brand-600"><Target className="h-3.5 w-3.5" /> Best fit role</p>
                <h2 className="mt-1 text-2xl font-semibold text-slate-900">{best.name}</h2>
                <p className="mt-1 text-sm text-slate-600">
                  You have {best.covered.length} of the top skills employers ask for in {best.jobs} {best.name} jobs.
                  {best.score_with_progress > best.score && ` (${best.score}% from resume, more from skills you marked as learned.)`}
                </p>
                {bestStep && bestStep.more_jobs > 0 && (
                  <p className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1 text-sm text-amber-800">
                    <Zap className="h-4 w-4" /> Learning <b>{bestStep.skill}</b> opens <b>+{bestStep.more_jobs}</b> more good-match jobs
                  </p>
                )}
                <div className="mt-4 flex flex-wrap gap-2">
                  <Button onClick={() => openRole(best.family)}>View my roadmap <ArrowRight className="h-4 w-4" /></Button>
                  <Button variant="ghost" onClick={() => openRole(best.family, "jobs")}>See {best.name} jobs</Button>
                </div>
              </div>
            </div>
          </Card>
        ) : <Skeleton className="h-56" />}

        <div className="grid grid-cols-2 gap-4">
          <Stat icon={Sparkles} label="Skills found" value={resume.skills.length} hint="from your resume" />
          <Stat icon={Briefcase} label="Good-match jobs" value={road.data ? road.data.good_matches_now : "–"}
            hint={road.data ? `of ${road.data.jobs_in_scope} ${best?.name || ""} jobs at your level` : " "} />
          <Stat icon={FileCheck2} label="Resume health" value={health.data ? `${health.data.quality_score}%` : "–"} hint="ATS-style checks" />
          <Stat icon={Target} label="Your level" value={<span className="capitalize">{road.data?.level || "–"}</span>} hint="from your experience" />
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <SectionTitle hint="How much of each role's most asked-for skills you already have. Click a role to plan it.">Readiness by role</SectionTitle>
          {!ready.data && <Skeleton className="h-64" />}
          <div className="space-y-1">
            {ready.data?.roles.map((r) => {
              const col = scoreColor(r.score_with_progress);
              return (
                <button key={r.family} onClick={() => openRole(r.family)} className="group flex w-full items-center gap-3 rounded-xl px-2 py-1.5 text-left hover:bg-slate-50">
                  <span className="w-40 shrink-0 truncate text-sm font-medium text-slate-700">{r.name}</span>
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                    <div className={`h-full rounded-full ${col.bg}`} style={{ width: `${r.score_with_progress}%` }} />
                  </div>
                  <span className={`w-10 text-right text-sm font-semibold tabular-nums ${col.text}`}>{r.score_with_progress}%</span>
                  <ArrowRight className="h-3.5 w-3.5 text-slate-300 group-hover:text-brand-600" />
                </button>
              );
            })}
          </div>
        </Card>

        <div className="space-y-5">
          <Card>
            <SectionTitle right={<Button variant="link" size="sm" onClick={() => go("jobs")}>All jobs</Button>}>Top jobs for you</SectionTitle>
            {!jobs.data && <Skeleton className="h-32" />}
            <div className="divide-y divide-slate-100">
              {jobs.data?.results.slice(0, 4).map((j) => (
                <div key={j.job_id} className="flex items-center justify-between gap-3 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-800">{j.title}</p>
                    <p className="truncate text-xs text-slate-500">{j.company} · {j.location || "—"}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <Badge className={LEVEL_STYLE[j.seniority]}>{j.seniority}</Badge>
                    <span className="w-8 text-right text-sm font-semibold tabular-nums text-brand-700">{Math.round(j.score * 100)}</span>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <SectionTitle right={best && <Button variant="link" size="sm" onClick={() => openRole(best.family)}>Full roadmap</Button>}>Your next steps</SectionTitle>
            {!road.data && <Skeleton className="h-24" />}
            <ol className="space-y-2">
              {road.data?.steps.slice(0, 3).map((s) => (
                <li key={s.skill_id} className="flex items-center gap-3">
                  <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${s.done ? "bg-emerald-100 text-emerald-700" : "bg-brand-50 text-brand-700"}`}>
                    {s.done ? "✓" : s.step}
                  </span>
                  <span className="flex-1 text-sm font-medium text-slate-700">{s.skill}</span>
                  {s.more_jobs > 0 && <span className="text-xs font-medium text-emerald-700">+{s.more_jobs} jobs</span>}
                </li>
              ))}
            </ol>
          </Card>
        </div>
      </div>

      {health.data && (
        <Card>
          <SectionTitle hint={`Checked against your top match: ${health.data.job.title}`}
            right={<span className="text-sm font-semibold text-slate-700">{health.data.quality_score}% healthy</span>}>Resume health</SectionTitle>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {health.data.checks.map((c) => (
              <div key={c.id} className="flex items-start gap-2.5 rounded-xl border border-slate-100 p-3">
                <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${STATUS_STYLE[c.status].dot}`} />
                <div>
                  <p className="text-sm font-medium text-slate-800">{c.title}</p>
                  <p className="text-xs text-slate-500">{c.detail}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
