import { useEffect, useRef, useState } from "react";
import { ArrowRight, Check } from "lucide-react";
import { go } from "../store.jsx";
import sample from "./sample.json";
import { FEATURES, STEPS } from "./content.js";
import { Eyebrow, H2, Pill } from "./shared.jsx";

// A section that sticks while you scroll. Items sit on a half ring at one
// side; scrolling turns the ring so each item rests at the front in turn,
// and the item at the front is described on the other side.
export function ScrollRing({ id, eyebrow, title, items, side = "right", center, action }) {
  const ref = useRef(null);
  const [p, setP] = useState(0); // 0..1 scroll progress through the section
  useEffect(() => {
    const onScroll = () => {
      const el = ref.current;
      if (!el) return;
      const r = el.getBoundingClientRect();
      const total = r.height - window.innerHeight;
      setP(total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 0);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => { window.removeEventListener("scroll", onScroll); window.removeEventListener("resize", onScroll); };
  }, []);
  const n = items.length;
  // Each item rests at the front for a while, then the ring turns to the next.
  const raw = p * (n - 1);
  const k = Math.min(Math.floor(raw), n - 2);
  const t = Math.min(1, Math.max(0, (raw - k - 0.35) / 0.3));
  const pos = k + t * t * (3 - 2 * t);
  const active = Math.round(pos);
  const item = items[active];
  const GAP = 42; // degrees between items
  const right = side === "right";
  const s = right ? -1 : 1; // CSS rotation that moves the front point downward: next items come up from below, like the page scroll
  const jump = (i) => {
    const el = ref.current;
    if (!el) return;
    const top = el.getBoundingClientRect().top + window.scrollY;
    window.scrollTo({ top: top + (i / (n - 1)) * (el.offsetHeight - window.innerHeight) + 2, behavior: "smooth" });
  };
  // Progress arc: from the front point upward, over the steps already passed.
  const pt = (deg) => `${100 + 100 * Math.cos((deg * Math.PI) / 180)} ${100 + 100 * Math.sin((deg * Math.PI) / 180)}`;
  const from = right ? 180 : 0;
  const to = from + (right ? 1 : -1) * Math.max(0.5, pos * GAP);
  const arc = `M ${pt(from)} A 100 100 0 0 ${right ? 1 : 0} ${pt(to)}`;

  const details = (
    <div className={`flex flex-col justify-center ${right ? "pl-[clamp(1.25rem,5vw,5rem)] pr-6" : "pl-6 pr-[clamp(1.25rem,5vw,5rem)]"}`}>
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2 className="text-[clamp(1.8rem,3vw,2.6rem)] font-bold leading-[1.02] tracking-[-0.05em] text-slate-400">{title}</h2>
      <div key={active} className="mt-10 max-w-xl">
        <div className="flex items-end gap-4 animate-rise">
          <span className="text-[clamp(4.5rem,9vw,8rem)] font-bold leading-[0.8] tracking-[-0.07em] text-accent">0{active + 1}</span>
          <span className="pb-2 text-sm font-bold uppercase tracking-[0.16em] text-slate-400">of 0{n}</span>
        </div>
        <h3 className="mt-6 text-[clamp(2.2rem,4vw,3.6rem)] font-bold leading-none tracking-[-0.055em] text-ink animate-rise [animation-delay:.06s]">{item.title}</h3>
        <p className="mt-4 text-lg leading-relaxed text-slate-500 animate-rise [animation-delay:.12s]">{item.text}</p>
        <ul className="mt-6 grid gap-2.5">
          {item.points.map((x, i) => (
            <li key={x} className="flex items-start gap-3 animate-rise" style={{ animationDelay: `${0.18 + i * 0.07}s` }}>
              <span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-accent-l text-accent-d"><Check className="size-3.5" /></span>
              <span className="text-ink/80">{x}</span>
            </li>
          ))}
        </ul>
        {action && <div className="mt-8 animate-rise [animation-delay:.4s]">{action(item)}</div>}
      </div>
      <div className="mt-10 flex items-center gap-2">
        {items.map((x, i) => (
          <button key={x.title} onClick={() => jump(i)} aria-label={`${i + 1}: ${x.title}`}
            className={`h-1.5 rounded-full transition-all duration-500 ${i === active ? "w-12 bg-ink" : "w-6 bg-ink/15 hover:bg-ink/30"}`} />
        ))}
        <span className="ml-3 text-xs text-slate-400">Scroll to turn the ring</span>
      </div>
    </div>
  );

  const ringCol = (
    <div className="relative">
      {/* the centre sits on the outer edge, so only half the ring shows */}
      <div className={`absolute top-1/2 [--R:clamp(15rem,30vw,25rem)] ${right ? "left-full" : "left-0"}`}>
        <div className="keep-light absolute size-[calc(var(--R)*1.3)] -translate-x-1/2 -translate-y-1/2 overflow-hidden rounded-full bg-ink">
          {center(active)}
        </div>
        <svg className="absolute -translate-x-1/2 -translate-y-1/2 overflow-visible" style={{ width: "calc(var(--R)*2)", height: "calc(var(--R)*2)" }} viewBox="0 0 200 200">
          <circle cx="100" cy="100" r="100" fill="none" stroke="#161616" strokeOpacity=".08" strokeWidth="1.2" vectorEffect="non-scaling-stroke" />
          <path d={arc} fill="none" stroke="#b98b6e" strokeWidth="3" vectorEffect="non-scaling-stroke" strokeLinecap="round" />
          <g className="origin-center animate-[spin_60s_linear_infinite]">
            <circle cx="100" cy="100" r="80" fill="none" stroke="#b98b6e" strokeOpacity=".5" strokeWidth="1" strokeDasharray="2 6" vectorEffect="non-scaling-stroke" />
          </g>
        </svg>
        {items.map((x, i) => {
          const on = i === active;
          const a = s * (i - pos) * GAP;
          return (
            <button key={x.title} onClick={() => jump(i)} aria-label={`${i + 1}: ${x.title}`}
              className="absolute left-0 top-0" style={{ transform: `rotate(${a}deg) translateX(calc(var(--R) * ${right ? -1 : 1})) rotate(${-a}deg)` }}>
              <span className={`relative grid -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full border transition-all duration-500 ${
                on ? "size-24 border-accent bg-ink text-accent shadow-[0_0_0_10px_rgba(185,139,110,.18),0_24px_50px_-20px_rgba(22,22,22,.6)]"
                  : "size-16 border-ink/10 bg-surface text-ink/60 shadow-[0_12px_30px_-18px_rgba(22,22,22,.4)] hover:text-ink"}`}>
                <x.icon className={on ? "size-9" : "size-6"} />
                <span className={`absolute -top-1 grid size-7 place-items-center rounded-full text-[11px] font-bold ${right ? "-right-1" : "-left-1"} ${on ? "bg-accent text-ink" : "bg-ink text-surface"}`}>{i + 1}</span>
                {on && <span className="absolute inset-[-14px] rounded-full border border-accent/40 animate-[ping_2.4s_cubic-bezier(0,0,.2,1)_infinite]" />}
              </span>
              <span className={`absolute top-0 -translate-y-1/2 whitespace-nowrap text-sm font-bold transition duration-500 ${right ? "right-[calc(100%+2.5rem)]" : "left-[calc(100%+2.5rem)]"} ${on ? "opacity-0" : "text-slate-400 opacity-100"}`}>{x.title}</span>
            </button>
          );
        })}
      </div>
    </div>
  );

  return (
    <section id={id} className="bg-surface">
      {/* phones: a simple list */}
      <div className="px-5 py-16 md:hidden">
        <Eyebrow>{eyebrow}</Eyebrow><H2>{title}</H2>
        <ol className="mt-8 grid gap-4">
          {items.map((x, i) => (
            <li key={x.title} className="rounded-[1.25rem] border border-ink/10 p-5">
              <div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-full bg-ink text-surface"><x.icon className="size-5" /></span>
                <h3 className="text-lg font-bold"><span className="mr-2 text-accent">0{i + 1}</span>{x.title}</h3></div>
              <p className="mt-3 text-sm text-slate-500">{x.text}</p>
              {action && <div className="mt-4">{action(x)}</div>}
            </li>
          ))}
        </ol>
      </div>
      {/* tablets and up */}
      <div ref={ref} className="ring-track relative hidden md:block" style={{ height: `${n * 85 + 40}vh` }}>
        <div className="sticky top-0 grid h-screen grid-cols-2 overflow-hidden">
          {right ? <>{details}{ringCol}</> : <>{ringCol}{details}</>}
        </div>
      </div>
    </section>
  );
}

export function Steps() {
  return (
    <ScrollRing id="how" eyebrow="How it works" title="Four steps, about one minute" items={STEPS} side="right"
      center={(active) => (<>
        {STEPS.map((x, i) => (
          <img key={x.img} src={`/img/${x.img}@1080.webp`} alt="" className={`absolute inset-0 size-full object-cover transition duration-700 ${i === active ? "scale-100 opacity-70" : "scale-110 opacity-0"}`} />
        ))}
        <div className="absolute inset-0 bg-gradient-to-r from-ink/40 to-transparent" />
      </>)} />
  );
}

// Small previews shown inside the ring for each feature (sample resume data).
export function FeaturePreview({ i }) {
  const r = sample.readiness;
  const w = sample.whatif?.data_analysis;
  const top = sample.jobs[0];
  const box = "w-[calc(var(--R)*0.5)] text-surface";
  if (i === 0) return (
    <div className={box}>
      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">{r.role}</p>
      <p className="mt-1 text-6xl font-bold leading-none tracking-[-0.06em]">{r.score}<span className="text-2xl text-surface/50">%</span></p>
      <div className="mt-3 h-1.5 rounded-full bg-white/10"><div className="h-full rounded-full bg-accent transition-[width] duration-1000" style={{ width: `${r.score}%` }} /></div>
      <p className="mt-2 text-xs text-surface/60">ready, from {r.jobs} jobs</p>
    </div>
  );
  if (i === 1) return (
    <div className={box}>
      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">If you learn</p>
      <ul className="mt-2 grid gap-1.5">
        {(w?.skills || []).slice(0, 4).map((x, k) => (
          <li key={x.skill} className="flex items-center justify-between gap-2 text-sm animate-rise" style={{ animationDelay: `${k * 0.08}s` }}>
            <span className="truncate">{x.skill}</span><b className="text-accent">+{x.more}</b>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-surface/60">more good-match jobs</p>
    </div>
  );
  if (i === 2) return (
    <div className={box}>
      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Check my fit</p>
      <p className="mt-1 truncate text-sm font-bold">{top.title}</p>
      <div className="mt-2 flex flex-wrap gap-1">
        {top.matched.slice(0, 3).map((x) => <span key={x} className="rounded-full bg-white/10 px-2 py-0.5 text-[11px]">✓ {x}</span>)}
        {top.missing.slice(0, 1).map((x) => <span key={x} className="rounded-full border border-dashed border-accent px-2 py-0.5 text-[11px] text-accent">+ {x}</span>)}
      </div>
      <p className="mt-2 text-3xl font-bold tracking-[-0.05em]">{top.score}%<span className="ml-1 text-xs font-normal text-surface/60">match</span></p>
    </div>
  );
  return (
    <div className={box}>
      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Your path</p>
      <ol className="mt-2 grid gap-1.5">
        {r.missing.slice(0, 4).map((x, k) => (
          <li key={x.skill} className="flex items-center gap-2 text-sm animate-rise" style={{ animationDelay: `${k * 0.08}s` }}>
            <span className={`grid size-5 shrink-0 place-items-center rounded-full text-[10px] font-bold ${k === 0 ? "bg-accent text-ink" : "bg-white/10"}`}>{k + 1}</span>
            <span className="truncate">{x.skill}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function Features() {
  return (
    <ScrollRing id="features" eyebrow="What you get" title="Four tools for the questions students ask" items={FEATURES} side="left"
      action={(f) => <Pill dark onClick={() => go(f.to)}>{f.cta} <ArrowRight className="size-4" /></Pill>}
      center={(active) => (<>
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_75%_50%,rgba(185,139,110,.28),transparent_60%)]" />
        <div key={active} className="absolute inset-y-0 left-1/2 flex items-center pl-[calc(var(--R)*0.12)] animate-rise">
          <FeaturePreview i={active} />
        </div>
      </>)} />
  );
}
