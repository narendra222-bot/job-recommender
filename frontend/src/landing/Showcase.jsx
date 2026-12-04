// "From one resume to a clear next step" pictures and the moving role cards.
import { ArrowRight, ArrowUpRight } from "lucide-react";
import { go } from "../store.jsx";
import { IMG } from "./content.js";
import { Eyebrow, H2, Reveal, fmt } from "./shared.jsx";

export function Pictures() {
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

export function Roles({ roles }) {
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
                  className="keep-light group/card relative h-[19rem] w-[20rem] shrink-0 overflow-hidden rounded-[1.5rem] bg-ink text-left text-surface">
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
