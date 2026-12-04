// Team, FAQ and footer.
import { useState } from "react";
import { ArrowRight, Minus, Plus } from "lucide-react";
import { go } from "../store.jsx";
import { FAQ, IMG, TEAM } from "./content.js";
import { H2, Pill, Reveal } from "./shared.jsx";

export function Team() {
  return (
    <section className="bg-surface py-[clamp(4rem,9vw,7rem)]">
      <div className="mx-auto grid max-w-[90rem] items-center gap-12 px-[clamp(1.25rem,5vw,5rem)] md:grid-cols-2">
        <Reveal className="overflow-hidden rounded-[1.75rem]"><img src={`${IMG}team.webp`} alt="Students working together around a table" className="h-[clamp(18rem,36vw,30rem)] w-full object-cover transition duration-700 hover:scale-105" /></Reveal>
        <Reveal delay={120}>
          <H2>Built by five students, for students</H2>
          <p className="mt-5 text-lg leading-relaxed text-slate-500">CareerAI started as our course project. We wanted honest answers: which jobs fit me today, and what should I learn next. Every score in the app can be traced back to real job posts.</p>
          <div className="mt-6 flex items-center gap-4">
            <div className="flex -space-x-2">{TEAM.map(([i, n]) => <span key={i} title={n} className="grid size-11 place-items-center rounded-full border-2 border-surface bg-accent-l text-xs font-bold text-accent-d">{i}</span>)}</div>
            <span><b className="text-2xl">5</b> <span className="text-slate-500">students on the team</span></span>
          </div>
          <ul className="mt-6 grid gap-3">
            {["Real job data, no made-up numbers", "Explains every match in plain words", "Free learning links, checked by hand"].map((c) => (
              <li key={c} className="flex items-center gap-3"><span className="grid size-8 place-items-center rounded-full bg-accent text-ink"><ArrowRight className="size-4" /></span>{c}</li>
            ))}
          </ul>
          <Pill dark className="mt-8" onClick={() => go("upload")}>Start with your resume</Pill>
        </Reveal>
      </div>
    </section>
  );
}

export function Faq() {
  const [open, setOpen] = useState(0);
  return (
    <section id="faq" className="bg-surface py-[clamp(4rem,9vw,7rem)]">
      <div className="mx-auto max-w-3xl px-5">
        <Reveal className="text-center"><H2>Questions students ask</H2><p className="mt-4 text-lg text-slate-500">Short answers about how CareerAI reads your resume and ranks jobs.</p></Reveal>
        <div className="mt-12 grid gap-3">
          {FAQ.map(([q, a], i) => (
            <Reveal key={q} delay={i * 60} className="rounded-[1.25rem] border border-ink/10 bg-surface">
              <button onClick={() => setOpen(open === i ? -1 : i)} className="flex w-full items-center justify-between gap-4 px-6 py-5 text-left font-medium">
                {q}<span className="grid size-8 shrink-0 place-items-center rounded-full border border-ink/15">{open === i ? <Minus className="size-4" /> : <Plus className="size-4" />}</span>
              </button>
              <div className={`grid transition-[grid-template-rows] duration-500 ${open === i ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}>
                <p className="overflow-hidden px-6 text-slate-500"><span className="block pb-5">{a}</span></p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="keep-light relative overflow-hidden rounded-t-[2rem] bg-ink text-surface">
      <img src={`${IMG}cta-mountains.webp`} alt="" className="absolute inset-0 size-full object-cover animate-kb" />
      <div className="absolute inset-0 bg-ink/60" />
      <div className="relative mx-auto grid max-w-[80rem] gap-10 px-5 pb-8 pt-20">
        <div className="mx-auto max-w-5xl text-center">
          <p className="flex items-center justify-center gap-4 text-xs font-bold uppercase tracking-[0.14em] text-accent"><span className="h-px w-10 bg-accent/70" />Your first role is closer than it looks<span className="h-px w-10 bg-accent/70" /></p>
          <h2 className="mt-4 text-[clamp(2.5rem,7vw,5.5rem)] font-bold leading-[0.95] tracking-[-0.06em]">Start with your resume</h2>
          <p className="mx-auto mt-6 max-w-xl text-lg text-surface/80">It takes about a minute. You get matches, a readiness score and a plan you can follow.</p>
          <div className="mt-10 flex flex-col justify-center gap-3 sm:flex-row">
            <button onClick={() => go("upload")} className="rounded-full bg-accent px-7 py-3.5 font-bold text-ink transition hover:-translate-y-0.5">Upload your resume</button>
            <button onClick={() => go("market")} className="rounded-full border border-surface/50 px-7 py-3.5 font-bold transition hover:border-surface">Explore the job market</button>
          </div>
        </div>
        <div className="flex flex-col justify-between gap-3 border-t border-surface/20 pt-6 text-sm text-surface/70 sm:flex-row">
          <span>CareerAI · student project, 2026. <a href="/img/CREDITS.md" className="underline">Photo credits</a></span>
          <span>Theme based on Nova by <a href="https://webscale.pl" className="underline" target="_blank" rel="noreferrer">WebScale</a></span>
        </div>
      </div>
    </footer>
  );
}
