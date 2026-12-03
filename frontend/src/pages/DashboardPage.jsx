import { ArrowRight, Briefcase, FileCheck2, FileDown, FileUp, Sparkles, Target, Zap } from "lucide-react";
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
      {/* Hero: best-fit role on a photo, Nova style */}
      {best ? (
        <section className="keep-light relative overflow-hidden rounded-[2rem] bg-ink text-surface">
          <img src="/img/cta-mountains@1080.webp" alt="" className="absolute inset-0 size-full object-cover opacity-45 animate-kb" />
          <div className="absolute inset-0 bg-gradient-to-r from-ink via-ink/80 to-ink/20" />
          <div className="relative grid items-center gap-8 p-[clamp(1.5rem,4vw,3rem)] md:grid-cols-[1fr_auto]">
            <div className="min-w-0">
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-accent">{user ? `Hi ${user.name.split(" ")[0]} · your best fit today` : "Your best fit today"}</p>
              <h1 className="mt-3 text-[clamp(2.2rem,4.6vw,4rem)] font-bold leading-[0.98] tracking-[-0.055em]">
                You are <span className="text-accent">{best.score_with_progress}%</span> ready for {best.name}
              </h1>
              <p className="mt-4 max-w-xl text-surface/75">
                You have {best.covered.length} of the top skills employers ask for in {best.jobs} {best.name} jobs.
                {best.score_with_progress > best.score && ` (${best.score}% from your resume, the rest from skills you marked as learned.)`}
              </p>
              {bestStep && bestStep.more_jobs > 0 && (
                <p className="mt-4 inline-block rounded-2xl bg-accent/20 px-3.5 py-1.5 text-sm text-[#f1d9c7]">
                  <Zap className="mr-1 inline h-4 w-4 align-[-3px]" /> Learning <b>{bestStep.skill}</b> opens <b>+{bestStep.more_jobs}</b> more good-match jobs
                </p>
              )}
              <div className="mt-6 flex flex-wrap gap-2">
                <button onClick={() => openRole(best.family)} className="inline-flex items-center gap-2 rounded-full bg-accent px-5 py-2.5 text-sm font-bold text-ink transition hover:-translate-y-0.5">View my roadmap <ArrowRight className="h-4 w-4" /></button>
                <button onClick={() => openRole(best.family, "jobs")} className="rounded-full border border-surface/30 px-5 py-2.5 text-sm font-bold transition hover:border-surface">See {best.name} jobs</button>
                <button onClick={() => go("report")} className="inline-flex items-center gap-1.5 rounded-full px-4 py-2.5 text-sm text-surface/70 hover:text-surface"><FileDown className="h-4 w-4" /> PDF report</button>
                <button onClick={() => go("upload")} className="inline-flex items-center gap-1.5 rounded-full px-4 py-2.5 text-sm text-surface/70 hover:text-surface"><FileUp className="h-4 w-4" /> New resume</button>
              </div>
            </div>
            <div className="relative mx-auto">
              <span className="absolute inset-[-18px] rounded-full border border-accent/30 animate-[ping_3s_cubic-bezier(0,0,.2,1)_infinite]" />
              <Ring score={best.score_with_progress} size={190} track="rgba(255,253,249,.12)" light />
            </div>
          </div>
        </section>
      ) : <Skeleton className="h-72 rounded-[2rem]" />}
      <ErrorBox error={ready.error} />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat icon={Sparkles} label="Skills found" value={resume.skills.length} hint={`from ${resume.filename}`} />
        <Stat icon={Briefcase} label="Good-match jobs" value={road.data ? road.data.good_matches_now : "–"}
          hint={road.data ? `of ${road.data.jobs_in_scope} ${best?.name || ""} jobs at your level` : " "} />
        <Stat icon={FileCheck2} label="Resume health" value={health.data ? `${health.data.quality_score}%` : "–"} hint="ATS-style checks" />
        <Stat icon={Target} label="Your level" value={<span className="capitalize">{road.data?.level || "–"}</span>} hint="from your experience" />
      </div>

      <div className="grid gap-5 [&>*]:min-w-0 lg:grid-cols-2">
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
