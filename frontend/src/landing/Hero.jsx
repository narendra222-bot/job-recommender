// Top bar and hero (with the floating cards and stats band).
import { useEffect, useState } from "react";
import { ArrowRight, Menu, X } from "lucide-react";
import { go } from "../store.jsx";
import sample from "./sample.json";
import { ThemeToggle } from "../theme.jsx";
import { IMG, SKILLS } from "./content.js";
import { Eyebrow, Pill, fmt, useCount, useCycle } from "./shared.jsx";

export function Nav({ user }) {
  const [solid, setSolid] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const f = () => setSolid(window.scrollY > 30);
    f();
    window.addEventListener("scroll", f, { passive: true });
    return () => window.removeEventListener("scroll", f);
  }, []);
  const links = [["How it works", "how"], ["Roles", "roles"], ["Features", "features"], ["Matches", "matches"], ["FAQ", "faq"]];
  const jump = (id) => { setOpen(false); document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }); };
  return (
    <header className={`fixed inset-x-0 top-0 z-40 transition ${solid ? "bg-surface/85 shadow-[0_10px_30px_-24px_rgba(22,22,22,.5)] backdrop-blur" : ""}`}>
      <div className="mx-auto flex max-w-[90rem] items-center justify-between px-[clamp(1.25rem,5vw,5rem)] py-4">
        <button onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })} className="text-sm font-bold uppercase tracking-[0.24em] text-ink">Career<span className="text-accent">AI</span></button>
        <nav className="hidden gap-7 text-[15px] font-medium text-slate-600 lg:flex">
          {links.map(([l, id]) => <button key={id} onClick={() => jump(id)} className="transition hover:text-ink">{l}</button>)}
        </nav>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <button onClick={() => go(user ? "dashboard" : "login")} className="rounded-full bg-ink px-5 py-2.5 text-sm font-bold text-surface shadow-[0_14px_30px_-14px_rgba(22,22,22,.7)] transition hover:-translate-y-0.5">
            {user ? "Open app" : "Log in"}
          </button>
          <button onClick={() => setOpen(!open)} className="grid size-10 place-items-center rounded-full lg:hidden" aria-label="Menu">{open ? <X className="size-5" /> : <Menu className="size-5" />}</button>
        </div>
      </div>
      {open && (
        <div className="mx-4 mb-3 grid gap-1 rounded-2xl bg-surface p-3 shadow-xl lg:hidden">
          {links.map(([l, id]) => <button key={id} onClick={() => jump(id)} className="rounded-xl px-4 py-3 text-left font-medium hover:bg-dim">{l}</button>)}
        </div>
      )}
    </header>
  );
}

export function Hero({ stats }) {
  const jobs = sample.jobs.slice(0, 6);
  const j = useCycle(jobs.length, 2600);
  const score = useCount(sample.readiness.score);
  return (
    <section className="overflow-hidden pt-24">
      <div className="mx-auto grid max-w-[90rem] items-center gap-6 px-[clamp(1.25rem,5vw,5rem)] md:grid-cols-2">
        <div className="flex min-w-0 flex-col gap-6 py-10 animate-rise">
          <Eyebrow className="mb-0">Resume / Skills / Roadmap</Eyebrow>
          <h1 className="m-0 max-w-[40rem] text-[clamp(2.6rem,5.2vw,4.75rem)] font-bold leading-[0.96] tracking-[-0.065em] text-ink">
            Find the jobs your resume is <span className="text-accent">already ready for</span>
          </h1>
          <p className="m-0 max-w-[36rem] text-[clamp(1.05rem,1.4vw,1.3rem)] leading-relaxed text-slate-500">
            Upload your resume once. CareerAI reads your skills, ranks real tech jobs for you and shows the few skills that open the most doors next.
          </p>
          <div className="flex flex-wrap gap-3">
            <Pill dark onClick={() => go("upload")}>Upload your resume <ArrowRight className="size-4" /></Pill>
            <Pill onClick={() => document.getElementById("how")?.scrollIntoView({ behavior: "smooth" })}>See how it works</Pill>
          </div>
          <div className="flex min-w-0 items-center gap-4 pt-4 text-slate-400">
            <span className="shrink-0 text-sm font-medium">Reads skills like</span>
            <div className="min-w-0 flex-1 overflow-hidden [mask-image:linear-gradient(to_right,transparent,black_8%,black_92%,transparent)]">
              <div className="flex w-max gap-8 animate-marquee hover:[animation-play-state:paused]" style={{ animationDuration: "28s" }}>
                {[0, 1].map((c) => SKILLS.map((s) => <span key={c + s} aria-hidden={c > 0} className="whitespace-nowrap font-bold tracking-[0.02em] text-slate-500/80">{s}</span>))}
              </div>
            </div>
          </div>
        </div>

        <div className="relative h-[clamp(24rem,46vw,44rem)] animate-rise [animation-delay:.12s]">
          <svg className="absolute size-0" aria-hidden="true"><defs><clipPath id="blob" clipPathUnits="objectBoundingBox">
            <path d="M .22 .08 C .38 .02 .64 0 .84 .05 C .98 .09 1.02 .2 .98 .38 C .96 .52 .86 .58 .74 .66 C .62 .74 .57 .9 .43 .97 C .29 1.04 .15 .93 .1 .78 C .05 .62 .02 .48 .1 .34 C .14 .26 .16 .16 .22 .08 Z" />
          </clipPath></defs></svg>
          <div className="absolute inset-0 overflow-hidden [clip-path:url(#blob)]">
            <img src={`${IMG}hero.webp`} alt="Student working on a laptop" className="size-full object-cover animate-kb" />
          </div>
          <div className="absolute bottom-[12%] left-[2%] hidden w-56 rounded-[1.25rem] border border-ink/10 bg-surface/95 p-4 shadow-[0_18px_40px_-18px_rgba(22,22,22,.4)] backdrop-blur animate-bob sm:block">
            <div className="flex items-center gap-3">
              <svg viewBox="0 0 44 44" className="size-14 -rotate-90"><circle cx="22" cy="22" r="18" fill="none" stroke="#ebe5dc" strokeWidth="5" />
                <circle cx="22" cy="22" r="18" fill="none" stroke="#b98b6e" strokeWidth="5" strokeLinecap="round" pathLength="100" strokeDasharray={`${score} 100`} /></svg>
              <div><strong className="block text-2xl leading-none tracking-[-0.04em]">{score}%</strong><span className="text-xs text-slate-500">{sample.readiness.role} readiness</span></div>
            </div>
          </div>
          <div className="absolute right-[4%] top-[9%] hidden h-[5.5rem] w-64 animate-bob [animation-delay:-2s] sm:block">
            {jobs.map((job, i) => (
              <div key={i} className={`absolute inset-0 rounded-[1.25rem] border border-ink/10 bg-surface/95 p-4 shadow-[0_18px_40px_-18px_rgba(22,22,22,.4)] backdrop-blur transition duration-500 ${i === j ? "translate-y-0 scale-100 opacity-100" : "translate-y-3 scale-[.97] opacity-0"}`}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0"><span className="text-[0.65rem] font-bold uppercase tracking-[0.14em] text-accent">New match</span>
                    <strong className="block truncate">{job.title}</strong><span className="block truncate text-xs text-slate-500">{job.company}</span></div>
                  <span className="shrink-0 rounded-full bg-ink px-2.5 py-1 text-xs font-bold text-surface">{job.score}%</span>
                </div>
              </div>
            ))}
          </div>
          <div className="absolute left-[-2%] top-[30%] hidden max-w-[13rem] rounded-[1.25rem] border border-ink/10 bg-surface/95 p-3 shadow-[0_18px_40px_-18px_rgba(22,22,22,.4)] backdrop-blur animate-bob [animation-delay:-4s] lg:block">
            <span className="mb-2 block text-[0.65rem] font-bold uppercase tracking-[0.14em] text-slate-500">Skills found</span>
            <div className="flex flex-wrap gap-1.5">
              {sample.readiness.covered.map((s, i) => <span key={s} className="rounded-full bg-dim px-2.5 py-1 text-xs font-medium animate-[chip_3.6s_ease-in-out_infinite]" style={{ animationDelay: `${i * 0.45}s` }}>{s}</span>)}
            </div>
          </div>
        </div>
      </div>

      <div className="keep-light mx-auto mt-6 grid max-w-[90rem] grid-cols-2 rounded-t-[2rem] bg-ink px-6 py-8 text-surface md:grid-cols-4">
        {[[stats.jobs, "Real tech jobs ranked"], [stats.roles, "Career paths"], [7613, "Skills it can read"], [stats.links, "Checked learning links"]].map(([v, l], i) => (
          <div key={l} className={`flex flex-col items-center gap-1 px-4 py-3 text-center ${i ? "md:border-l md:border-white/15" : ""}`}>
            <strong className="text-[clamp(2rem,3.6vw,3.2rem)] font-bold leading-none tracking-[-0.05em] text-accent">{fmt(v)}</strong>
            <span className="text-sm text-surface/80">{l}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
