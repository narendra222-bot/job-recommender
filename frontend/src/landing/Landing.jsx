// Public home page in the Nova style. Role counts, top skills and link
// numbers come live from the API; the hero cards, what-if demo and sample
// matches use a saved result for one sample resume (sample.json).
import { useEffect, useRef, useState } from "react";
import { ArrowRight, ArrowUpRight, Check, FileUp, Gauge, Map, Menu, Minus, Plus, Route, ScanSearch, SlidersHorizontal, Trophy, X } from "lucide-react";
import { api } from "../api.js";
import { go, useApp } from "../store.jsx";
import sample from "./sample.json";

const IMG = "/img/";
const TEAM = [["GN", "Guvvala Venkata Narendra"], ["PK", "Pramod Kashyap"], ["HV", "Amminigari Harsha Vardhan"], ["DS", "Devang Singh"], ["RJ", "Rajveer Jain"]];
const SKILLS = ["Python", "SQL", "React", "Power BI", "Docker", "AWS", "Figma", "Java", "Tableau", "Kubernetes", "TypeScript", "Excel", "pandas", "Node.js"];
const STEPS = [
  { icon: FileUp, title: "Upload", text: "Drop your resume once. That is the only input we need.", img: "feat-desk",
    points: ["PDF, DOCX or TXT, up to 5 MB", "Two-column layouts are read in the right order", "Saved privately to your account"] },
  { icon: ScanSearch, title: "Read skills", text: "We read every section and pick out the skills you have, the way you wrote them.", img: "login",
    points: ["7,636 known skills with their other names", "Common words are filtered out, so \"Excel\" in a sentence is not a skill", "Finds skills in projects and experience, not only the Skills list"] },
  { icon: Trophy, title: "Rank jobs", text: "5,116 real tech jobs are scored against your profile, and every score shows its reasons.", img: "feat-dashboard",
    points: ["Meaning 45% · Skills 35% · Level 15% · Date 5%", "An AI model re-checks the top jobs", "Fresher-friendly jobs are not pushed down"] },
  { icon: Route, title: "Plan", text: "The skills you are missing, in the order you should learn them, with free links.", img: "cta-mountains",
    points: ["Basics first, using a prerequisite map", "See how many more jobs each skill opens", "67 learning links checked by a script and by hand"] },
];
const FEATURES = [
  { icon: Gauge, title: "Readiness score", text: "One number per career path. How much of what employers ask for you already have.", to: "dashboard" },
  { icon: SlidersHorizontal, title: "What-if skills", text: "Pick a skill and see how many more jobs become a good match if you learn it.", to: "roadmap" },
  { icon: ScanSearch, title: "Resume checker", text: "Open any job and see which skills match, which are missing and what to fix first.", to: "jobs" },
  { icon: Map, title: "Learning roadmap", text: "Missing skills in the right order, with free resources checked by a script and by hand.", to: "roadmap" },
];
const FAQ = [
  ["Which resume formats work?", "PDF and DOCX. Two-column resumes work too, because the reader finds the column gap before reading the text."],
  ["Where do the jobs come from?", "From two public job-post datasets (CC BY 4.0), cleaned down to 5,116 tech jobs across nine career paths."],
  ["How is the match score made?", "It mixes meaning (how close your resume is to the job text), skill overlap, job level and how recent the post is. Each part is shown, so you can see why a job ranks high."],
  ["Is my resume private?", "Yes. Resumes saved to your account are only visible to you. Nothing is shared with employers."],
  ["Are the learning links really free?", "Most of them. We check every link with a script and by hand, and remove the ones that break."],
];

const fmt = (n) => Number(n).toLocaleString("en-US");

function useCycle(n, ms) {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (n < 2) return;
    const t = setInterval(() => setI((x) => (x + 1) % n), ms);
    return () => clearInterval(t);
  }, [n, ms]);
  return i;
}

function useCount(to, ms = 1400) {
  const [v, setV] = useState(0);
  useEffect(() => {
    let raf;
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / ms);
      setV(Math.round(to * (1 - Math.pow(1 - k, 3))));
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [to, ms]);
  return v;
}

// Fade + rise when a block scrolls into view.
function Reveal({ as: Tag = "div", className = "", delay = 0, children, ...rest }) {
  const ref = useRef(null);
  const [on, setOn] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => e.isIntersecting && (setOn(true), io.disconnect()), { threshold: 0.15 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return (
    <Tag ref={ref} style={{ transitionDelay: `${delay}ms` }}
      className={`transition-[opacity,transform] duration-700 ease-[cubic-bezier(.2,.7,.2,1)] ${on ? "translate-y-0 opacity-100" : "translate-y-5 opacity-0"} ${className}`} {...rest}>
      {children}
    </Tag>
  );
}

const Eyebrow = ({ children, className = "" }) => <p className={`mb-3 text-xs font-bold uppercase tracking-[0.18em] text-accent ${className}`}>{children}</p>;
const H2 = ({ children, className = "" }) => <h2 className={`m-0 text-[clamp(2.2rem,4.5vw,3.5rem)] font-bold leading-[1.02] tracking-[-0.05em] text-ink ${className}`}>{children}</h2>;
const Pill = ({ dark, className = "", ...p }) => (
  <button {...p} className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-6 py-3 font-bold transition ${dark ? "bg-ink text-surface shadow-[0_14px_30px_-14px_rgba(22,22,22,.7)] hover:-translate-y-0.5" : "border border-ink/15 text-ink hover:border-accent"} ${className}`} />
);

function Nav({ user }) {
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

function Hero({ stats }) {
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

      <div className="mx-auto mt-6 grid max-w-[90rem] grid-cols-2 rounded-t-[2rem] bg-ink px-6 py-8 text-surface md:grid-cols-4">
        {[[stats.jobs, "Real tech jobs ranked"], [stats.roles, "Career paths"], [7636, "Skills it can read"], [stats.links, "Checked learning links"]].map(([v, l], i) => (
          <div key={l} className={`flex flex-col items-center gap-1 px-4 py-3 text-center ${i ? "md:border-l md:border-white/15" : ""}`}>
            <strong className="text-[clamp(2rem,3.6vw,3.2rem)] font-bold leading-none tracking-[-0.05em] text-accent">{fmt(v)}</strong>
            <span className="text-sm text-surface/80">{l}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

// "How it works": the section sticks while you scroll. On the right, the steps
// sit on a half ring that turns, bringing each step to the front in turn;
// on the left, the details of the step at the front.
function Steps() {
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
  const n = STEPS.length;
  // Each step rests at the front for a while, then the ring turns to the next.
  const raw = p * (n - 1);
  const k = Math.min(Math.floor(raw), n - 2);
  const f = raw - k;
  const t = Math.min(1, Math.max(0, (f - 0.35) / 0.3));
  const pos = k + t * t * (3 - 2 * t); // 0 .. 3 with pauses
  const active = Math.round(pos);
  const step = STEPS[active];
  const GAP = 42; // degrees between steps on the ring
  const jump = (i) => {
    const el = ref.current;
    if (!el) return;
    const top = el.getBoundingClientRect().top + window.scrollY;
    window.scrollTo({ top: top + (i / (n - 1)) * (el.offsetHeight - window.innerHeight) + 2, behavior: "smooth" });
  };

  return (
    <section id="how" className="bg-surface">
      {/* phones: a simple list */}
      <div className="px-5 py-16 md:hidden">
        <Eyebrow>How it works</Eyebrow><H2>Four steps, about one minute</H2>
        <ol className="mt-8 grid gap-4">
          {STEPS.map((s, i) => (
            <li key={s.title} className="rounded-[1.25rem] border border-ink/10 p-5">
              <div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-full bg-ink text-surface"><s.icon className="size-5" /></span>
                <h3 className="text-lg font-bold"><span className="mr-2 text-accent">0{i + 1}</span>{s.title}</h3></div>
              <p className="mt-3 text-sm text-slate-500">{s.text}</p>
            </li>
          ))}
        </ol>
      </div>

      {/* tablets and up: sticky half ring */}
      <div ref={ref} className="relative hidden md:block" style={{ height: `${n * 85 + 40}vh` }}>
        <div className="sticky top-0 grid h-screen grid-cols-[1fr_1fr] overflow-hidden">
          <div className="flex flex-col justify-center pl-[clamp(1.25rem,5vw,5rem)] pr-6">
            <Eyebrow>How it works</Eyebrow>
            <h2 className="text-[clamp(1.8rem,3vw,2.6rem)] font-bold leading-[1.02] tracking-[-0.05em] text-slate-400">Four steps, about one minute</h2>

            <div key={active} className="mt-10 max-w-xl">
              <div className="flex items-end gap-4 animate-rise">
                <span className="text-[clamp(4.5rem,9vw,8rem)] font-bold leading-[0.8] tracking-[-0.07em] text-accent">0{active + 1}</span>
                <span className="pb-2 text-sm font-bold uppercase tracking-[0.16em] text-slate-400">of 0{n}</span>
              </div>
              <h3 className="mt-6 text-[clamp(2.2rem,4vw,3.6rem)] font-bold leading-none tracking-[-0.055em] text-ink animate-rise [animation-delay:.06s]">{step.title}</h3>
              <p className="mt-4 text-lg leading-relaxed text-slate-500 animate-rise [animation-delay:.12s]">{step.text}</p>
              <ul className="mt-6 grid gap-2.5">
                {step.points.map((t, i) => (
                  <li key={t} className="flex items-start gap-3 animate-rise" style={{ animationDelay: `${0.18 + i * 0.07}s` }}>
                    <span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-accent-l text-accent-d"><Check className="size-3.5" /></span>
                    <span className="text-ink/80">{t}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="mt-10 flex items-center gap-2">
              {STEPS.map((s, i) => (
                <button key={s.title} onClick={() => jump(i)} aria-label={`Step ${i + 1}: ${s.title}`}
                  className={`h-1.5 rounded-full transition-all duration-500 ${i === active ? "w-12 bg-ink" : "w-6 bg-ink/15 hover:bg-ink/30"}`} />
              ))}
              <span className="ml-3 text-xs text-slate-400">Scroll to turn the ring</span>
            </div>
          </div>

          {/* the ring: its centre sits on the right edge, so only the left half shows */}
          <div className="relative">
            <div className="absolute left-full top-1/2 [--R:clamp(15rem,30vw,25rem)]">
              {/* photo of the step, inside the ring */}
              <div className="absolute size-[calc(var(--R)*1.3)] -translate-x-1/2 -translate-y-1/2 overflow-hidden rounded-full bg-ink">
                {STEPS.map((s, i) => (
                  <img key={s.img} src={`/img/${s.img}@1080.webp`} alt="" className={`absolute inset-0 size-full object-cover transition duration-700 ${i === active ? "scale-100 opacity-70" : "scale-110 opacity-0"}`} />
                ))}
                <div className="absolute inset-0 bg-gradient-to-r from-ink/40 to-transparent" />
              </div>
              {/* track, progress arc and a slow dashed loop */}
              <svg className="absolute -translate-x-1/2 -translate-y-1/2 overflow-visible" style={{ width: "calc(var(--R)*2)", height: "calc(var(--R)*2)" }} viewBox="0 0 200 200">
                <circle cx="100" cy="100" r="100" fill="none" stroke="#161616" strokeOpacity=".08" strokeWidth="1.2" vectorEffect="non-scaling-stroke" />
                <circle cx="100" cy="100" r="100" fill="none" stroke="#b98b6e" strokeWidth="3" vectorEffect="non-scaling-stroke" strokeLinecap="round"
                  pathLength="360" strokeDasharray={`${pos * GAP + 1} 360`} transform="translate(200 0) scale(-1 1)" />
                <g className="origin-center animate-[spin_60s_linear_infinite]">
                  <circle cx="100" cy="100" r="80" fill="none" stroke="#b98b6e" strokeOpacity=".5" strokeWidth="1" strokeDasharray="2 6" vectorEffect="non-scaling-stroke" />
                </g>
              </svg>
              {/* the steps on the ring */}
              <div className="absolute" style={{ transform: `rotate(${-pos * GAP}deg)` }}>
                {STEPS.map((s, i) => {
                  const on = i === active;
                  const a = i * GAP;
                  return (
                    <button key={s.title} onClick={() => jump(i)} aria-label={`Step ${i + 1}: ${s.title}`}
                      className="absolute left-0 top-0" style={{ transform: `rotate(${a}deg) translateX(calc(var(--R) * -1)) rotate(${pos * GAP - a}deg)` }}>
                      <span className={`relative grid -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full border transition-all duration-500 ${
                        on ? "size-24 border-accent bg-ink text-accent shadow-[0_0_0_10px_rgba(185,139,110,.18),0_24px_50px_-20px_rgba(22,22,22,.6)]"
                          : "size-16 border-ink/10 bg-surface text-ink/60 shadow-[0_12px_30px_-18px_rgba(22,22,22,.4)] hover:text-ink"}`}>
                        <s.icon className={on ? "size-9" : "size-6"} />
                        <span className={`absolute -right-1 -top-1 grid size-7 place-items-center rounded-full text-[11px] font-bold ${on ? "bg-accent text-ink" : "bg-ink text-surface"}`}>{i + 1}</span>
                        {on && <span className="absolute inset-[-14px] rounded-full border border-accent/40 animate-[ping_2.4s_cubic-bezier(0,0,.2,1)_infinite]" />}
                      </span>
                      <span className={`absolute right-[calc(100%+2.5rem)] top-0 -translate-y-1/2 whitespace-nowrap text-sm font-bold transition duration-500 ${on ? "opacity-0" : "text-slate-400 opacity-100"}`}>{s.title}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function Pictures() {
  const items = [["Step 1 · Read", "Your resume, turned into a skill list", "feat-desk"], ["Step 2 · Match", "Jobs ranked by how well you fit", "feat-dashboard"]];
  return (
    <section className="bg-surface pb-[clamp(4rem,9vw,7rem)]">
      <div className="mx-auto max-w-[90rem] px-[clamp(1.25rem,5vw,5rem)]">
        <Reveal className="mb-10 flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <H2 className="max-w-xl">From one resume to a clear next step</H2>
          <div className="max-w-md md:text-right"><p className="text-lg text-slate-500">No long forms. Your resume is the only input, and every result explains itself in plain words.</p>
            <button onClick={() => go("upload")} className="mt-3 inline-flex items-center gap-2 font-medium">Try it now <ArrowRight className="size-4" /></button></div>
        </Reveal>
        <div className="grid gap-5 md:grid-cols-[1.4fr_1fr]">
          {items.map(([cat, title, img], i) => (
            <Reveal key={img} delay={i * 120}>
              <button onClick={() => go("upload")} className="group relative block h-[clamp(18rem,34vw,30rem)] w-full overflow-hidden rounded-[1.75rem] text-left">
                <img src={`${IMG}${img}.webp`} alt="" className="absolute inset-0 size-full object-cover transition duration-700 group-hover:scale-105" />
                <div className="absolute inset-0 bg-gradient-to-t from-ink/85 via-ink/10 to-transparent" />
                <div className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-4 p-6 text-surface">
                  <div><span className="text-xs font-bold uppercase tracking-[0.16em] text-accent">{cat}</span><h3 className="mt-1 text-2xl font-bold">{title}</h3></div>
                  <span className="grid size-11 shrink-0 place-items-center rounded-full bg-accent text-ink transition group-hover:rotate-45"><ArrowUpRight className="size-5" /></span>
                </div>
              </button>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

function Roles({ roles }) {
  const sorted = [...roles].sort((a, b) => b.jobs - a.jobs);
  const rows = [sorted.slice(0, 5), sorted.slice(5).concat(sorted.slice(0, 1))];
  return (
    <section id="roles" className="overflow-hidden bg-dim py-[clamp(4rem,9vw,7rem)]">
      <Reveal className="mx-auto flex max-w-[90rem] flex-col gap-4 px-[clamp(1.25rem,5vw,5rem)] md:flex-row md:items-end md:justify-between">
        <div><Eyebrow>Career paths</Eyebrow><H2>{roles.length} roles, real demand</H2></div>
        <p className="max-w-md text-slate-500">Each card shows how many jobs we have for the role and the tools employers ask for most. Hover to pause.</p>
      </Reveal>
      <div className="mt-12 flex flex-col gap-5 [mask-image:linear-gradient(to_right,transparent,black_6%,black_94%,transparent)]">
        {rows.map((row, r) => (
          <div key={r} className="group overflow-hidden">
            <div className="flex w-max gap-5 animate-marquee group-hover:[animation-play-state:paused]" style={{ animationDuration: r ? "52s" : "46s", animationDirection: r ? "reverse" : "normal" }}>
              {[0, 1].map((c) => row.map((f) => (
                <button key={c + f.id} aria-hidden={c > 0} tabIndex={c > 0 ? -1 : 0} onClick={() => go("upload")}
                  className="group/card relative h-[19rem] w-[20rem] shrink-0 overflow-hidden rounded-[1.5rem] bg-ink text-left text-surface">
                  <img src={`${IMG}role-${f.id}@640.webp`} alt="" loading="lazy" className="absolute inset-0 size-full object-cover opacity-80 transition duration-700 group-hover/card:scale-105" />
                  <div className="absolute inset-0 bg-gradient-to-t from-ink via-ink/50 to-transparent" />
                  <span className="absolute right-4 top-4 rounded-full bg-surface/90 px-3 py-1 text-xs font-bold text-ink">{fmt(f.jobs)} jobs</span>
                  <div className="absolute inset-x-0 bottom-0 p-5">
                    <h3 className="text-xl font-bold">{f.name}</h3>
                    <ul className="mt-3 grid gap-1.5">
                      {(f.top || []).slice(0, 3).map((s) => (
                        <li key={s.skill} className="flex items-center gap-2 text-xs text-surface/85">
                          <span className="w-20 truncate">{s.skill}</span>
                          <span className="relative h-1 flex-1 overflow-hidden rounded-full bg-white/15"><span className="absolute inset-y-0 left-0 rounded-full bg-accent" style={{ width: `${s.pct}%` }} /></span>
                          <span className="w-8 text-right tabular-nums">{s.pct}%</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </button>
              )))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

function Features() {
  return (
    <section id="features" className="bg-surface py-[clamp(4rem,9vw,7rem)]">
      <div className="mx-auto max-w-[90rem] px-[clamp(1.25rem,5vw,5rem)]">
        <Reveal className="mb-10 flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <H2>What you get</H2><p className="max-w-md text-slate-500">Four tools that answer the questions students actually ask about jobs.</p>
        </Reveal>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((f, i) => (
            <Reveal key={f.title} delay={i * 90}>
              <button onClick={() => go(f.to)} className="group flex h-full w-full flex-col rounded-[1.5rem] border border-ink/10 bg-surface p-6 text-left transition hover:-translate-y-1 hover:shadow-[0_24px_50px_-30px_rgba(22,22,22,.45)]">
                <div className="flex items-center justify-between">
                  <span className="grid size-12 place-items-center rounded-full border border-ink/10 transition group-hover:border-accent group-hover:bg-accent"><f.icon className="size-5" /></span>
                  <span className="grid size-8 place-items-center rounded-full border border-ink/10 transition group-hover:rotate-45"><ArrowUpRight className="size-4" /></span>
                </div>
                <h3 className="mt-6 text-lg font-bold"><span className="mr-2 font-normal text-slate-400">0{i + 1}.</span>{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-500">{f.text}</p>
              </button>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

function WhatIf() {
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

function Matches() {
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

function Team() {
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

function Faq() {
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

function Footer() {
  return (
    <footer className="relative overflow-hidden rounded-t-[2rem] bg-ink text-surface">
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

export default function Landing() {
  const { user } = useApp();
  // Live numbers from the API; the saved sample is the fallback.
  const [roles, setRoles] = useState(sample.families);
  const [links, setLinks] = useState(sample.stats.links_ok);
  useEffect(() => {
    window.scrollTo(0, 0);
    api.families().then(async (fams) => {
      const withTop = await Promise.all(fams.map((f) => api.market(f.id).then((m) => ({
        ...f, top: m.skills.filter((s) => s.type !== "soft").slice(0, 3).map((s) => ({ skill: s.skill, pct: Math.round(s.share * 100) })),
      })).catch(() => ({ ...f, top: [] }))));
      setRoles(withTop);
    }).catch(() => {});
    fetch("/api/catalogue/stats").then((r) => r.json()).then((s) => s.verified_links && setLinks(s.verified_links)).catch(() => {});
  }, []);
  const stats = { jobs: roles.reduce((a, f) => a + f.jobs, 0), roles: roles.length, links };
  return (
    <div className="bg-surface">
      <Nav user={user} />
      <Hero stats={stats} />
      <Steps />
      <Pictures />
      <Roles roles={roles} />
      <Features />
      <WhatIf />
      <Matches />
      <Team />
      <Faq />
      <Footer />
    </div>
  );
}
