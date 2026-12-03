// Compare two career paths side by side: readiness, demand, and which skills
// they share, so a student can see which one is closer and what helps both.
import { useEffect, useMemo, useState } from "react";
import { ArrowLeftRight, Briefcase, Check, GitCompareArrows, Plus, Sparkles } from "lucide-react";
import { api } from "../api.js";
import { Button, Empty, ErrorBox, PageHeader, Ring, Skeleton } from "../components.jsx";
import { useFamilies } from "../hooks.js";
import { go, useApp, useLoad } from "../store.jsx";

function useRole(resumeId, family) {
  const market = useLoad(() => (family ? api.market(family) : null), [family]);
  const whatif = useLoad(() => (resumeId && family ? api.whatIf(resumeId, family, "") : null), [resumeId, family]);
  return { market: market.data, whatif: whatif.data, loading: market.loading || whatif.loading, error: market.error || whatif.error };
}

function Side({ role, data, have, shared, accent }) {
  if (!role || !data.market) return <Skeleton className="h-[30rem] rounded-[1.75rem]" />;
  const skills = data.market.skills.filter((s) => s.type !== "soft").slice(0, 12);
  return (
    <div className={`rounded-[1.75rem] border bg-surface p-6 ${accent ? "border-accent shadow-[0_30px_60px_-40px_rgba(185,139,110,.9)]" : "border-ink/[.08]"}`}>
      <div className="flex items-center gap-5">
        <Ring score={role.score_with_progress} size={120} />
        <div className="min-w-0">
          {accent && <span className="mb-1 inline-flex items-center gap-1 rounded-full bg-accent-l px-2.5 py-0.5 text-xs font-bold text-accent-d"><Sparkles className="size-3" /> Closer to you</span>}
          <h2 className="text-2xl font-bold tracking-[-0.04em] text-ink">{role.name}</h2>
          <p className="text-sm text-slate-500">{role.jobs.toLocaleString("en-US")} jobs in our data</p>
        </div>
      </div>
      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-2xl bg-dim p-3"><p className="text-xs font-bold text-slate-500">Good matches now</p><p className="text-2xl font-bold text-ink">{data.whatif ? data.whatif.good_matches_now : "–"}</p><p className="text-xs text-slate-500">of {data.whatif?.jobs_in_scope ?? "–"} at your level</p></div>
        <div className="rounded-2xl bg-dim p-3"><p className="text-xs font-bold text-slate-500">Skills to learn</p><p className="text-2xl font-bold text-ink">{role.missing.length}</p><p className="text-xs text-slate-500">of the most asked</p></div>
      </div>
      <p className="mt-6 text-xs font-bold uppercase tracking-[0.14em] text-slate-500">Most asked skills</p>
      <ul className="mt-3 space-y-2">
        {skills.map((s) => {
          const got = have.has(s.skill.toLowerCase());
          const both = shared.has(s.skill);
          return (
            <li key={s.skill} className="grid grid-cols-[1.25rem_1fr_6rem_2.5rem] items-center gap-2 text-sm">
              <span className={`grid size-5 place-items-center rounded-full ${got ? "bg-emerald-600 text-white" : "bg-dim2 text-slate-400"}`}>{got ? <Check className="size-3" /> : <Plus className="size-3" />}</span>
              <span className={`truncate ${got ? "text-ink" : "text-slate-600"}`}>{s.skill}{both && <span className="ml-1.5 rounded-full bg-accent-l px-1.5 text-[10px] font-bold text-accent-d">both</span>}</span>
              <span className="h-1.5 overflow-hidden rounded-full bg-dim2"><span className="block h-full rounded-full bg-accent" style={{ width: `${Math.round(s.share * 100)}%` }} /></span>
              <span className="text-right text-xs tabular-nums text-slate-500">{Math.round(s.share * 100)}%</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export default function ComparePage() {
  const { resume, user, setFamily } = useApp();
  const families = useFamilies();
  const ready = useLoad(() => (resume ? api.readiness(resume.id) : null), [resume?.id, user?.id]);
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  useEffect(() => {
    const roles = ready.data?.roles;
    if (roles?.length > 1 && !a) { setA(roles[0].family); setB(roles[1].family); }
  }, [ready.data, a]);
  const A = useRole(resume?.id, a);
  const B = useRole(resume?.id, b);
  const roleA = ready.data?.roles.find((r) => r.family === a);
  const roleB = ready.data?.roles.find((r) => r.family === b);

  const have = useMemo(() => new Set([
    ...(resume?.skills || []).map((s) => s.label.toLowerCase()),
    ...(roleA?.covered || []).map((s) => s.toLowerCase()), ...(roleB?.covered || []).map((s) => s.toLowerCase()),
  ]), [resume, roleA, roleB]);
  const top = (m) => (m?.skills || []).filter((s) => s.type !== "soft").slice(0, 12);
  const shared = useMemo(() => {
    const sb = new Set(top(B.market).map((s) => s.skill));
    return new Set(top(A.market).map((s) => s.skill).filter((s) => sb.has(s)));
  }, [A.market, B.market]);
  const learnBoth = [...shared].filter((s) => !have.has(s.toLowerCase()));

  if (!resume) {
    return <Empty icon={GitCompareArrows} title="No resume yet" text="Upload your resume to compare career paths."
      action={<Button onClick={() => go("upload")}>Upload resume</Button>} />;
  }
  const closer = roleA && roleB ? (roleA.score_with_progress >= roleB.score_with_progress ? "a" : "b") : null;
  const gap = roleA && roleB ? Math.abs(roleA.score_with_progress - roleB.score_with_progress) : 0;
  const sel = "min-w-0 flex-1 rounded-full border border-ink/15 bg-surface px-4 py-2.5 text-sm font-bold";

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Compare" title="Compare two career paths" subtitle="See which role you are closer to, and which skills help with both." />
      <ErrorBox error={ready.error || A.error || B.error} />

      <div className="flex items-center gap-3">
        <select value={a} onChange={(e) => setA(e.target.value)} className={sel} aria-label="First role">
          {families.map((f) => <option key={f.id} value={f.id} disabled={f.id === b}>{f.name}</option>)}
        </select>
        <button onClick={() => { setA(b); setB(a); }} title="Swap" className="grid size-10 shrink-0 place-items-center rounded-full bg-ink text-surface transition hover:rotate-180"><ArrowLeftRight className="size-4" /></button>
        <select value={b} onChange={(e) => setB(e.target.value)} className={sel} aria-label="Second role">
          {families.map((f) => <option key={f.id} value={f.id} disabled={f.id === a}>{f.name}</option>)}
        </select>
      </div>

      {roleA && roleB && (
        <div className="keep-light relative overflow-hidden rounded-[1.75rem] bg-ink p-6 text-surface animate-rise">
          <div className="pointer-events-none absolute -right-10 -top-10 size-44 rounded-full bg-accent/15" />
          <p className="relative text-xs font-bold uppercase tracking-[0.16em] text-accent">In short</p>
          <p className="relative mt-2 text-[clamp(1.3rem,2.4vw,1.9rem)] font-bold leading-snug tracking-[-0.03em]">
            {gap === 0 ? `You are equally ready for ${roleA.name} and ${roleB.name}.`
              : `You are ${gap} point${gap === 1 ? "" : "s"} closer to ${closer === "a" ? roleA.name : roleB.name}.`}
            {" "}{shared.size > 0 && `They share ${shared.size} of their top skills.`}
          </p>
          {learnBoth.length > 0 && (
            <p className="relative mt-3 text-surface/75">Learning <b className="text-surface">{learnBoth.slice(0, 3).join(", ")}</b> helps with both roles.</p>
          )}
          <div className="relative mt-5 flex flex-wrap gap-2">
            {[[a, roleA], [b, roleB]].map(([f, r]) => (
              <button key={f} onClick={() => { setFamily(f); go("roadmap"); }} className="inline-flex items-center gap-1.5 rounded-full border border-surface/30 px-4 py-2 text-sm font-bold hover:border-surface">
                <Briefcase className="size-4" /> Plan {r.name}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="grid gap-5 [&>*]:min-w-0 md:grid-cols-2">
        <Side role={roleA} data={A} have={have} shared={shared} accent={closer === "a" && gap > 0} />
        <Side role={roleB} data={B} have={have} shared={shared} accent={closer === "b" && gap > 0} />
      </div>
    </div>
  );
}
