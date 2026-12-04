// The what-if demo, sample matches and the before/after slider.
import { useEffect, useRef, useState } from "react";
import { ArrowLeftRight } from "lucide-react";
import sample from "./sample.json";
import { Eyebrow, H2, Reveal } from "./shared.jsx";

export function WhatIf() {
  const r = sample.readiness;
  const [on, setOn] = useState([]);
  const [demo, setDemo] = useState(true);
  useEffect(() => {
    if (!demo || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = setInterval(() => setOn((o) => (o.length >= r.missing.length ? [] : [...o, o.length])), 1700);
    return () => clearInterval(t);
  }, [demo, r.missing.length]);
  const gain = on.reduce((a, i) => a + r.missing[i].gain, 0);
  const score = Math.min(100, r.score + gain);
  const tap = (i) => { if (demo) { setDemo(false); setOn([i]); } else setOn((o) => (o.includes(i) ? o.filter((x) => x !== i) : [...o, i])); };
  return (
    <section className="bg-dim py-[clamp(4rem,9vw,7rem)]">
      <div className="mx-auto grid max-w-[90rem] items-center gap-12 px-[clamp(1.25rem,5vw,5rem)] lg:grid-cols-[1fr_1.1fr]">
        <Reveal>
          <Eyebrow>Try the what-if</Eyebrow><H2>Learn one skill, watch your score move</H2>
          <p className="mt-5 max-w-md text-lg leading-relaxed text-slate-500">A saved result for a sample resume. Tap a missing skill to mark it learned.</p>
          <div className="mt-8 flex items-center gap-4 text-sm text-slate-500"><span className="grid size-11 place-items-center rounded-full bg-ink font-bold text-surface">{r.jobs}</span>{r.role} jobs this score is measured against</div>
        </Reveal>
        <Reveal delay={120} className="rounded-[2rem] border border-ink/10 bg-surface p-[clamp(1.25rem,3vw,2.25rem)] shadow-[0_30px_80px_-40px_rgba(22,22,22,.45)]">
          <div className="flex flex-col items-center gap-8 sm:flex-row">
            <div className="relative size-44 shrink-0">
              <svg viewBox="0 0 120 120" className="size-full -rotate-90"><circle cx="60" cy="60" r="50" fill="none" stroke="#ebe5dc" strokeWidth="10" />
                <circle cx="60" cy="60" r="50" fill="none" stroke="#b98b6e" strokeWidth="10" strokeLinecap="round" pathLength="100" strokeDasharray={`${score} 100`} style={{ transition: "stroke-dasharray .6s cubic-bezier(.2,.7,.2,1)" }} /></svg>
              <div className="absolute inset-0 grid place-items-center text-center"><div><strong className="block text-5xl leading-none tracking-[-0.05em]">{score}</strong><span className="text-xs text-slate-500">% ready</span></div></div>
              <span className={`absolute -right-2 top-2 rounded-full bg-ink px-2.5 py-1 text-xs font-bold text-surface transition ${gain ? "opacity-100" : "opacity-0"}`}>+{gain}</span>
            </div>
            <div className="w-full min-w-0">
              <p className="text-xs font-bold uppercase tracking-[0.14em] text-slate-500">{r.role} · you have</p>
              <div className="mt-2 flex flex-wrap gap-1.5">{r.covered.map((s) => <span key={s} className="rounded-full bg-dim px-3 py-1.5 text-sm">✓ {s}</span>)}</div>
              <p className="mt-5 text-xs font-bold uppercase tracking-[0.14em] text-slate-500">Missing · tap a skill</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {r.missing.map((m, i) => (
                  <button key={m.skill} onClick={() => tap(i)} className={`rounded-full border px-3 py-1.5 text-sm transition ${on.includes(i) ? "border-ink bg-ink text-surface" : "border-dashed border-ink/25 hover:border-accent"}`}>
                    + {m.skill} <span className="text-accent">+{m.gain}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

export function Matches() {
  const items = sample.jobs.slice(0, 9).map((j) => ({
    ...j,
    why: `${j.matched.length ? `You have ${j.matched.slice(0, 3).join(", ")}.` : "Close match on meaning."} ${j.missing.length ? `Missing: ${j.missing.slice(0, 2).join(", ")}.` : "No big gaps."}`,
  }));
  const cols = [items, [...items.slice(3), ...items.slice(0, 3)], [...items.slice(6), ...items.slice(0, 6)]];
  return (
    <section id="matches" className="overflow-hidden bg-surface py-[clamp(4rem,9vw,7rem)]">
      <Reveal className="mx-auto max-w-2xl px-5 text-center"><Eyebrow>Sample matches</Eyebrow><H2>Real matches, real reasons</H2>
        <p className="mt-4 text-lg text-slate-500">Results for a sample data-analysis resume. Every card says why the job showed up.</p></Reveal>
      <div className="mx-auto mt-12 flex max-h-[680px] max-w-6xl justify-center gap-5 overflow-hidden px-5 [mask-image:linear-gradient(to_bottom,transparent,black_10%,black_90%,transparent)]">
        {cols.map((col, c) => (
          <div key={c} className={`w-full max-w-sm ${c ? "hidden md:block" : ""}`}>
            <div className="flex flex-col animate-[colup_40s_linear_infinite] hover:[animation-play-state:paused]" style={{ animationDuration: `${36 + c * 8}s` }}>
              {[0, 1].map((k) => (
                <div key={k} aria-hidden={k > 0} className="flex flex-col gap-5 pb-5">
                  {col.map((j, i) => (
                    <article key={i} className="rounded-[1.5rem] border border-ink/10 bg-surface p-6 shadow-sm">
                      <p className="leading-relaxed text-slate-600">{j.why} {j.note.split(";").pop().trim().replace(/^your/, "Your")}</p>
                      <footer className="mt-5 flex items-center gap-3">
                        <span className="grid size-11 shrink-0 place-items-center rounded-full bg-accent-l text-xs font-bold text-accent-d">{j.score}%</span>
                        <div className="min-w-0"><b className="block truncate text-ink">{j.title}</b><span className="block truncate text-sm text-slate-500">{j.company} · {j.remote ? "Remote" : j.location}</span></div>
                      </footer>
                    </article>
                  ))}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

// Before / after: drag the handle (or watch it move) to compare job hunting
// without and with CareerAI. Numbers on the right are the sample resume's.
export function BeforeAfter() {
  const [x, setX] = useState(50);
  const [auto, setAuto] = useState(true);
  const box = useRef(null);
  useEffect(() => {
    if (!auto || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let raf, t0 = performance.now();
    const step = (t) => { setX(50 + 28 * Math.sin((t - t0) / 1400)); raf = requestAnimationFrame(step); };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [auto]);
  const move = (clientX) => {
    const r = box.current.getBoundingClientRect();
    setAuto(false);
    setX(Math.min(96, Math.max(4, ((clientX - r.left) / r.width) * 100)));
  };
  const r = sample.readiness, w = sample.whatif?.data_analysis;
  const before = [["11,000+ job posts", "to scroll through, one by one"], ["No idea", "which posts you actually fit"], ["Random tutorials", "with no order and broken links"], ["Guessing", "what to put on your resume"]];
  const after = [[`${sample.jobs.length} matches`, "ranked for you, each with reasons"], [`${r.score}% ready`, `for ${r.role}, from ${r.jobs} real jobs`], [`${r.missing.length} skills, in order`, "with free, checked learning links"], [w ? `${w.now} → ${w.after}` : "More matches", "good-match jobs after your roadmap"]];
  const Panel = ({ dark, title, rows }) => (
    <div className={`absolute inset-0 flex flex-col justify-center gap-5 p-[clamp(1.25rem,4vw,3.5rem)] ${dark ? "keep-light bg-ink text-surface items-end text-right" : "bg-dim2 text-ink"}`}>
      <p className={`text-xs font-bold uppercase tracking-[0.18em] ${dark ? "text-accent" : "text-slate-500"}`}>{title}</p>
      {rows.map(([big, small]) => (
        <div key={big}>
          <p className={`text-[clamp(1.4rem,2.6vw,2.3rem)] font-bold leading-none tracking-[-0.05em] ${dark ? "" : "text-slate-500 line-through decoration-accent/60 decoration-2"}`}>{big}</p>
          <p className={`mt-1 text-sm ${dark ? "text-surface/65" : "text-slate-500"}`}>{small}</p>
        </div>
      ))}
    </div>
  );
  return (
    <section className="bg-surface py-[clamp(4rem,9vw,7rem)]">
      <div className="mx-auto max-w-[90rem] px-[clamp(1.25rem,5vw,5rem)]">
        <Reveal className="mb-10 flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div><Eyebrow>Before and after</Eyebrow><H2>Job hunting, without and with CareerAI</H2></div>
          <p className="max-w-md text-slate-500">Drag the handle to compare. The numbers on the right are real results for our sample resume.</p>
        </Reveal>
        <Reveal>
          <div ref={box} className="relative h-[clamp(26rem,42vw,32rem)] cursor-ew-resize select-none overflow-hidden rounded-[2rem] touch-none"
            onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); move(e.clientX); }}
            onPointerMove={(e) => e.buttons && move(e.clientX)}>
            <Panel title="Without CareerAI" rows={before} />
            <div className="absolute inset-0" style={{ clipPath: `inset(0 0 0 ${x}%)` }}>
              <img src="/img/feat-dashboard@1080.webp" alt="" className="absolute inset-0 size-full object-cover opacity-20" />
              <Panel dark title="With CareerAI" rows={after} />
            </div>
            <div className="pointer-events-none absolute inset-y-0 w-0.5 bg-accent" style={{ left: `${x}%` }}>
              <span className="absolute left-1/2 top-1/2 grid size-12 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-accent text-ink shadow-[0_0_0_8px_rgba(185,139,110,.25)]">
                <ArrowLeftRight className="size-5" />
              </span>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
