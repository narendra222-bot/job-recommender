// Weekly study plan: the roadmap split into weeks for the hours a student has.
// Ticks are kept on this device; "Mark skill learned" saves to the account
// (and moves the readiness score), like on the roadmap page.
import { useEffect, useMemo, useState } from "react";
import { CalendarDays, CalendarPlus, CheckCircle2, Clock, ExternalLink, Flag, Printer, Sparkles } from "lucide-react";
import { api } from "../api.js";
import { Button, Empty, ErrorBox, PageHeader, Skeleton } from "../components.jsx";
import { useFamilies } from "../hooks.js";
import { go, useApp, useLoad } from "../store.jsx";

const fmt = (iso, opts = { day: "numeric", month: "short" }) => new Date(iso + "T00:00:00").toLocaleDateString("en-IN", opts);

function useTicks(key) {
  const [ticks, setTicks] = useState({});
  useEffect(() => {
    try { setTicks(JSON.parse(localStorage.getItem(key)) || {}); } catch { setTicks({}); }
  }, [key]);
  const toggle = (id) => setTicks((t) => {
    const next = { ...t, [id]: !t[id] };
    try { localStorage.setItem(key, JSON.stringify(next)); } catch { /* storage blocked */ }
    return next;
  });
  return [ticks, toggle];
}

// One all-day event per week, for Google Calendar / phone calendars.
function downloadIcs(plan, roleName) {
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
  const esc = (t) => t.replace(/([,;\\])/g, "\\$1").replace(/\n/g, "\\n");
  const day = (iso) => iso.replace(/-/g, "");
  const events = plan.weeks.map((w) => {
    const end = new Date(w.starts + "T00:00:00");
    end.setDate(end.getDate() + 1);
    const desc = w.items.map((i) => `${i.skill} (${i.hours} h${i.parts > 1 ? `, part ${i.part} of ${i.parts}` : ""})\n- ${i.tasks.join("\n- ")}`).join("\n\n");
    return ["BEGIN:VEVENT", `UID:careerai-${plan.family}-w${w.week}-${w.starts}@careerai.local`, `DTSTAMP:${stamp}`,
      `DTSTART;VALUE=DATE:${day(w.starts)}`, `DTEND;VALUE=DATE:${end.toISOString().slice(0, 10).replace(/-/g, "")}`,
      `SUMMARY:${esc(`CareerAI week ${w.week}: ${[...new Set(w.items.map((i) => i.skill))].join(", ")}`)}`,
      `DESCRIPTION:${esc(`${roleName} study plan, ${w.hours} hours this week.\n\n${desc}`)}`, "END:VEVENT"].join("\r\n");
  });
  const ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CareerAI//Study plan//EN", "CALSCALE:GREGORIAN", ...events, "END:VCALENDAR"].join("\r\n");
  const url = URL.createObjectURL(new Blob([ics], { type: "text/calendar" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: `careerai-${plan.family}-plan.ics` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function PlanPage() {
  const { resume, family, setFamily, user, openAuth, refreshResume } = useApp();
  const families = useFamilies();
  const [hours, setHours] = useState(() => { try { return Number(localStorage.getItem("careerai.planHours")) || 6; } catch { return 6; } });
  const [hoursLive, setHoursLive] = useState(hours);
  const [learned, setLearned] = useState({});
  const ready = useLoad(() => (resume ? api.readiness(resume.id) : null), [resume?.id, user?.id]);
  useEffect(() => { if (!family && ready.data?.best_fit) setFamily(ready.data.best_fit); }, [family, ready.data, setFamily]);
  // Wait until the slider stops before asking the server again.
  useEffect(() => {
    const t = setTimeout(() => { setHours(hoursLive); try { localStorage.setItem("careerai.planHours", String(hoursLive)); } catch { /* ignore */ } }, 350);
    return () => clearTimeout(t);
  }, [hoursLive]);
  const plan = useLoad(() => (resume && family ? api.plan(resume.id, family, hours) : null), [resume?.id, family, hours, user?.id]);
  const [ticks, toggleTick] = useTicks(`careerai.plan.${resume?.id}.${family}`);
  const roleName = plan.data?.family_name || families.find((f) => f.id === family)?.name || "";

  const today = new Date().toISOString().slice(0, 10);
  const stats = useMemo(() => {
    const items = plan.data?.weeks.flatMap((w) => w.items) || [];
    const id = (i) => `${i.skill_id}#${i.part}`;
    const doneH = items.filter((i) => ticks[id(i)]).reduce((a, i) => a + i.hours, 0);
    const allH = items.reduce((a, i) => a + i.hours, 0);
    return { doneH, allH, pct: allH ? Math.round((100 * doneH) / allH) : 0, id };
  }, [plan.data, ticks]);

  if (!resume) {
    return <Empty icon={CalendarDays} title="No resume yet" text="Upload your resume to get a week-by-week study plan."
      action={<Button onClick={() => go("upload")}>Upload resume</Button>} />;
  }

  async function markLearned(item) {
    if (!user) return openAuth();
    if (!resume.owned) await api.claim(resume.id).then(refreshResume).catch(() => {});
    await api.setProgress(item.skill_id, true, family);
    setLearned((l) => ({ ...l, [item.skill_id]: true }));
    ready.reload();
  }

  const d = plan.data;
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Study plan" title="Your plan, week by week"
        subtitle="Your roadmap split into weeks for the time you have. Tick tasks as you go; mark a skill learned when you finish it."
        actions={
          <select value={family} onChange={(e) => setFamily(e.target.value)} className="rounded-full border border-ink/15 bg-surface px-4 py-2 text-sm">
            {!family && <option value="">Choosing a role...</option>}
            {families.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
        } />
      <ErrorBox error={plan.error} />

      <div className="grid gap-4 [&>*]:min-w-0 lg:grid-cols-[1.3fr_1fr]">
        <div className="keep-light relative overflow-hidden rounded-[1.75rem] bg-ink p-6 text-surface">
          <div className="pointer-events-none absolute -right-14 -top-14 size-48 rounded-full bg-accent/15 animate-[pulse_5s_ease-in-out_infinite]" />
          <p className="relative text-xs font-bold uppercase tracking-[0.16em] text-accent">How much time do you have?</p>
          <div className="relative mt-3 flex items-end gap-3">
            <span className="text-6xl font-bold leading-none tracking-[-0.06em]">{hoursLive}</span>
            <span className="pb-1.5 text-surface/70">hours a week{hoursLive <= 4 ? " · gentle pace" : hoursLive >= 14 ? " · fast pace" : ""}</span>
          </div>
          <input type="range" min="2" max="20" value={hoursLive} onChange={(e) => setHoursLive(Number(e.target.value))} aria-label="Hours per week"
            className="relative mt-5 w-full accent-[#b98b6e]" />
          <div className="relative mt-1 flex justify-between text-[11px] text-surface/50"><span>2 h</span><span>about 1 h a day = 7 h</span><span>20 h</span></div>
          {d && (
            <div className="relative mt-6 flex flex-wrap gap-2">
              <button onClick={() => downloadIcs(d, roleName)} disabled={!d.weeks.length}
                className="inline-flex items-center gap-2 rounded-full bg-accent px-4 py-2 text-sm font-bold text-ink transition hover:-translate-y-0.5 disabled:opacity-50">
                <CalendarPlus className="size-4" /> Add to calendar
              </button>
              <button onClick={() => window.print()} className="inline-flex items-center gap-2 rounded-full border border-surface/30 px-4 py-2 text-sm font-bold hover:border-surface">
                <Printer className="size-4" /> Print
              </button>
            </div>
          )}
        </div>
        <div className="grid grid-cols-2 gap-3">
          {[[CalendarDays, "Weeks", d ? d.weeks.length : "–", d?.finish ? `done by ${fmt(d.finish)}` : " "],
            [Clock, "Total time", d ? `${d.total_hours} h` : "–", d ? `${d.skills} skills to learn` : " "],
            [Sparkles, "More good matches", d ? `+${d.more_jobs}` : "–", "when you finish"],
            [Flag, "Progress", `${stats.pct}%`, `${stats.doneH} of ${stats.allH} h ticked`]].map(([Icon, l, v, h]) => (
            <div key={l} className="rounded-2xl border border-ink/[.08] bg-surface p-4">
              <div className="flex items-center justify-between text-xs font-bold text-slate-500">{l}<Icon className="size-4 text-slate-400" /></div>
              <p className="mt-1 text-3xl font-bold tracking-[-0.04em] text-ink">{v}</p>
              <p className="text-xs text-slate-500">{h}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="h-2 overflow-hidden rounded-full bg-dim2"><div className="h-full rounded-full bg-accent transition-[width] duration-700" style={{ width: `${stats.pct}%` }} /></div>

      {plan.loading && !d && <div className="space-y-4"><Skeleton className="h-40" /><Skeleton className="h-40" /></div>}
      {d && d.weeks.length === 0 && (
        <Empty icon={CheckCircle2} title="Nothing left to plan" text={`You have marked every roadmap skill for ${roleName} as learned. Try another role.`} />
      )}

      {d && d.weeks.length > 0 && (
        <ol className="relative space-y-5 pl-12">
          <span className="absolute bottom-4 left-[1.15rem] top-4 w-0.5 bg-dim2" aria-hidden="true" />
          {d.weeks.map((w, wi) => {
            const now = today >= w.starts && today <= w.ends;
            const weekDone = w.items.every((i) => ticks[stats.id(i)]);
            return (
              <li key={w.week} className="relative animate-rise" style={{ animationDelay: `${Math.min(wi, 6) * 60}ms` }}>
                <span className={`absolute -left-12 top-4 grid size-10 place-items-center rounded-full border-2 text-sm font-bold ${
                  weekDone ? "border-accent bg-accent text-ink" : now ? "border-accent bg-ink text-surface" : "border-dim2 bg-surface text-slate-500"}`}>
                  {weekDone ? <CheckCircle2 className="size-5" /> : w.week}
                  {now && !weekDone && <span className="absolute inset-[-6px] rounded-full border border-accent/50 animate-[ping_2.4s_cubic-bezier(0,0,.2,1)_infinite]" />}
                </span>
                <div className={`rounded-[1.5rem] border bg-surface p-5 ${now ? "border-accent shadow-[0_24px_50px_-34px_rgba(185,139,110,.9)]" : "border-ink/[.08]"}`}>
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <h2 className="text-lg font-bold text-ink">Week {w.week}{now && <span className="ml-2 rounded-full bg-accent-l px-2 py-0.5 text-xs text-accent-d">This week</span>}</h2>
                    <p className="text-sm text-slate-500">{fmt(w.starts)} – {fmt(w.ends)} · {w.hours} h</p>
                  </div>
                  <div className="mt-4 grid gap-3 [&>*]:min-w-0 md:grid-cols-2">
                    {w.items.map((i) => {
                      const id = stats.id(i);
                      const on = !!ticks[id];
                      const isLearned = learned[i.skill_id];
                      return (
                        <div key={id} className={`rounded-2xl p-4 transition ${on ? "bg-accent-l/60" : "bg-dim"}`}>
                          <label className="flex cursor-pointer items-start gap-3">
                            <input type="checkbox" checked={on} onChange={() => toggleTick(id)} className="mt-1 size-4 accent-[#b98b6e]" />
                            <span className="min-w-0 flex-1">
                              <span className={`block font-bold ${on ? "text-slate-500 line-through" : "text-ink"}`}>{i.skill}</span>
                              <span className="text-xs text-slate-500">{i.hours} h{i.parts > 1 ? ` · part ${i.part} of ${i.parts}` : ""}{i.more_jobs ? ` · opens +${i.more_jobs} jobs` : ""}</span>
                            </span>
                          </label>
                          <ul className="mt-2 space-y-1 pl-7 text-sm text-slate-600">
                            {(i.part === 1 ? i.tasks : i.tasks.slice(1)).map((t) => <li key={t} className="list-disc">{t}</li>)}
                          </ul>
                          <div className="mt-3 flex flex-wrap items-center gap-2 pl-7">
                            {i.resource && i.part === 1 && (
                              <a href={i.resource.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-full bg-surface px-3 py-1 text-xs font-bold text-ink ring-1 ring-ink/10 hover:ring-accent">
                                {i.resource.provider} <ExternalLink className="size-3" />
                              </a>
                            )}
                            {i.finishes && (
                              <button onClick={() => markLearned(i)} disabled={isLearned}
                                className={`rounded-full px-3 py-1 text-xs font-bold transition ${isLearned ? "bg-emerald-50 text-emerald-700" : "bg-ink text-surface hover:-translate-y-0.5"}`}>
                                {isLearned ? "Learned ✓" : "Mark skill learned"}
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
