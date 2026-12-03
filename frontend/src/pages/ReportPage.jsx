// A one-document career report (A4) to save as PDF or print: readiness,
// best matches, skills, roadmap with free links, resume health and the plan.
// It uses the browser's "Save as PDF", so no extra library is needed.
import { useEffect } from "react";
import { ArrowLeft, Download } from "lucide-react";
import { api } from "../api.js";
import { Button, Empty, Spinner } from "../components.jsx";
import { go, useApp, useLoad } from "../store.jsx";
import { useJobCount } from "../hooks.js";

const H = ({ n, children }) => (
  <h2 className="mb-3 mt-8 flex items-center gap-3 border-b border-ink/15 pb-2 text-lg font-bold text-ink [break-after:avoid]">
    <span className="grid size-7 place-items-center rounded-full bg-ink text-xs text-surface">{n}</span>{children}
  </h2>
);

export default function ReportPage() {
  const { resume, user, family } = useApp();
  const jobCount = useJobCount();
  const ready = useLoad(() => (resume ? api.readiness(resume.id) : null), [resume?.id, user?.id]);
  const fam = family || ready.data?.best_fit;
  const road = useLoad(() => (resume && fam ? api.roadmap(resume.id, fam, 8) : null), [resume?.id, fam, user?.id]);
  const jobs = useLoad(() => (resume && fam ? api.recommendations(resume.id, { k: 8, family: fam, rerank: false }) : null), [resume?.id, fam]);
  const top = jobs.data?.results?.[0];
  const health = useLoad(() => (resume && top ? api.match(resume.id, top.job_id) : null), [resume?.id, top?.job_id]);
  const plan = useLoad(() => (resume && fam ? api.plan(resume.id, fam, 6) : null), [resume?.id, fam, user?.id]);
  const loaded = ready.data && road.data && jobs.data && plan.data && (health.data || !top);
  useEffect(() => { document.title = `CareerAI report${resume ? ` · ${resume.filename}` : ""}`; return () => { document.title = "CareerAI · Find the jobs your resume is ready for"; }; }, [resume]);

  if (!resume) {
    return <div className="p-10"><Empty title="No resume yet" text="Upload a resume first, then come back for your report." action={<Button onClick={() => go("upload")}>Upload resume</Button>} /></div>;
  }
  const role = ready.data?.roles.find((r) => r.family === fam);
  const today = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });

  return (
    <div className="keep-light min-h-screen bg-dim py-8 print:bg-white print:py-0">
      <div className="no-print mx-auto mb-6 flex max-w-[210mm] items-center justify-between px-4">
        <button onClick={() => go("dashboard")} className="inline-flex items-center gap-1.5 text-sm font-bold text-slate-600 hover:text-ink"><ArrowLeft className="size-4" /> Back to app</button>
        <button onClick={() => window.print()} disabled={!loaded}
          className="inline-flex items-center gap-2 rounded-full bg-ink px-5 py-2.5 text-sm font-bold text-surface shadow-[0_14px_30px_-14px_rgba(22,22,22,.7)] transition hover:-translate-y-0.5 disabled:opacity-50">
          <Download className="size-4" /> {loaded ? "Download PDF" : "Preparing…"}
        </button>
      </div>
      <p className="no-print mx-auto mb-4 max-w-[210mm] px-4 text-xs text-slate-500">In the print window choose "Save as PDF" as the destination.</p>

      <article className="report mx-auto max-w-[210mm] bg-white px-[14mm] py-[12mm] text-[10.5pt] leading-relaxed text-slate-700 shadow-[0_30px_80px_-40px_rgba(22,22,22,.5)] print:max-w-none print:p-0 print:shadow-none">
        {!loaded && <Spinner label="Collecting your results…" />}
        {loaded && (<>
          <header className="flex items-start justify-between gap-6 border-b-2 border-ink pb-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.24em] text-ink">Career<span className="text-accent">AI</span> · career report</p>
              <h1 className="mt-2 text-3xl font-bold leading-tight tracking-[-0.04em] text-ink">{user?.name || resume.contact?.name || "Student"}</h1>
              <p className="text-sm text-slate-500">{resume.filename} · {today}</p>
            </div>
            <div className="text-right">
              <p className="text-4xl font-bold leading-none tracking-[-0.05em] text-accent">{role?.score_with_progress}%</p>
              <p className="text-xs text-slate-500">ready for {role?.name}</p>
            </div>
          </header>

          <p className="mt-4">
            Based on {role?.jobs} {role?.name} job posts, you already have {role?.covered.length} of the skills employers ask for most.
            {" "}{road.data.good_matches_now} of {road.data.jobs_in_scope} jobs at your level ({road.data.level}) are already a good match.
            {plan.data.weeks.length > 0 && ` At 6 hours a week, the plan below takes about ${plan.data.weeks.length} weeks and opens up to ${plan.data.more_jobs} more good matches.`}
          </p>

          <H n="1">Readiness by role</H>
          <table className="w-full text-[9.5pt]">
            <tbody>
              {ready.data.roles.map((r) => (
                <tr key={r.family} className={r.family === fam ? "font-bold text-ink" : ""}>
                  <td className="w-44 py-0.5">{r.name}</td>
                  <td className="py-0.5"><div className="h-2 rounded-full bg-dim2"><div className="h-2 rounded-full bg-accent" style={{ width: `${r.score_with_progress}%` }} /></div></td>
                  <td className="w-12 py-0.5 text-right tabular-nums">{r.score_with_progress}%</td>
                  <td className="w-24 py-0.5 text-right text-slate-500">{r.jobs} jobs</td>
                </tr>
              ))}
            </tbody>
          </table>

          <H n="2">Skills found in your resume</H>
          <p>{resume.skills.map((s) => s.label).join(" · ")}</p>

          <H n="3">Best matching {role?.name} jobs</H>
          <table className="w-full text-[9.5pt]">
            <thead><tr className="text-left text-[8.5pt] uppercase tracking-wider text-slate-500"><th className="pb-1">Job</th><th className="pb-1">You have</th><th className="pb-1">Missing</th><th className="pb-1 text-right">Match</th></tr></thead>
            <tbody>
              {jobs.data.results.map((j) => (
                <tr key={j.job_id} className="border-t border-ink/10 align-top [break-inside:avoid]">
                  <td className="py-1.5 pr-3"><b className="text-ink">{j.title}</b><br /><span className="text-slate-500">{j.company} · {j.remote ? "Remote" : j.location} · {j.seniority}</span></td>
                  <td className="py-1.5 pr-3">{j.matched_skills.slice(0, 4).join(", ") || "–"}</td>
                  <td className="py-1.5 pr-3">{j.missing_skills.slice(0, 3).join(", ") || "–"}</td>
                  <td className="py-1.5 text-right font-bold tabular-nums text-ink">{Math.round(j.score * 100)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <H n="4">What to learn next, in order</H>
          <ol className="space-y-1.5">
            {road.data.steps.map((s) => (
              <li key={s.skill_id} className="grid grid-cols-[1.5rem_1fr_auto] gap-2 [break-inside:avoid]">
                <span className="font-bold text-accent">{s.step}.</span>
                <span><b className="text-ink">{s.skill}</b>{s.done && " (learned)"} — {s.why}
                  {s.resource && <><br /><span className="text-slate-500">Free: {s.resource.title} ({s.resource.provider}) · {s.resource.url}</span></>}</span>
                <span className="whitespace-nowrap text-right text-slate-500">+{s.more_jobs} jobs</span>
              </li>
            ))}
          </ol>

          {health.data && (<>
            <H n="5">Resume health · {health.data.quality_score}%</H>
            <ul className="grid grid-cols-2 gap-x-6 gap-y-1">
              {health.data.checks.map((c) => (
                <li key={c.id} className="flex gap-2 [break-inside:avoid]">
                  <span className={`mt-1.5 size-2 shrink-0 rounded-full ${c.status === "good" ? "bg-emerald-600" : c.status === "warn" ? "bg-amber-500" : "bg-rose-600"}`} />
                  <span><b className="text-ink">{c.title}.</b> {c.detail}</span>
                </li>
              ))}
            </ul>
          </>)}

          {plan.data.weeks.length > 0 && (<>
            <H n="6">Study plan · 6 hours a week</H>
            <table className="w-full text-[9.5pt]">
              <tbody>
                {plan.data.weeks.slice(0, 16).map((w) => (
                  <tr key={w.week} className="border-t border-ink/10 [break-inside:avoid]">
                    <td className="w-20 py-1 font-bold text-ink">Week {w.week}</td>
                    <td className="w-32 py-1 text-slate-500">{w.starts}</td>
                    <td className="py-1">{w.items.map((i) => `${i.skill}${i.parts > 1 ? ` (${i.part}/${i.parts})` : ""}`).join(", ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {plan.data.weeks.length > 16 && <p className="mt-1 text-slate-500">…and {plan.data.weeks.length - 16} more weeks in the app.</p>}
          </>)}

          <footer className="mt-10 border-t border-ink/15 pt-3 text-[8.5pt] text-slate-500">
            Made with CareerAI, a student project. Scores come from {jobCount || "thousands of"} public tech job posts (open datasets, see the app for sources) and are a guide, not a promise of a job.
          </footer>
        </>)}
      </article>
    </div>
  );
}
