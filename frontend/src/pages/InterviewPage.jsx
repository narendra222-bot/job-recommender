// Interview practice: flip cards (say your answer out loud, then flip to
// check the key points) or a plain list. Marks stay on this device.
import { useEffect, useMemo, useState } from "react";
import { Check, ChevronLeft, ChevronRight, List, MessageSquareText, RotateCcw, Shuffle, Timer, Layers } from "lucide-react";
import { api } from "../api.js";
import { Button, Empty, ErrorBox, PageHeader, Skeleton } from "../components.jsx";
import { useFamilies } from "../hooks.js";
import { go, useApp, useLoad } from "../store.jsx";

const KEY = "careerai.interview";
const loadMarks = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };

function Countdown({ running, onDone }) {
  const [left, setLeft] = useState(60);
  useEffect(() => { setLeft(60); }, [running]);
  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => setLeft((s) => { if (s <= 1) { clearInterval(t); onDone(); return 0; } return s - 1; }), 1000);
    return () => clearInterval(t);
  }, [running, onDone]);
  if (!running) return null;
  return (
    <span className="relative grid size-11 place-items-center">
      <svg viewBox="0 0 36 36" className="absolute inset-0 -rotate-90"><circle cx="18" cy="18" r="15.5" fill="none" stroke="currentColor" strokeWidth="3" className="text-dim2" />
        <circle cx="18" cy="18" r="15.5" fill="none" stroke="#b98b6e" strokeWidth="3" strokeLinecap="round" pathLength="60" strokeDasharray={`${left} 60`} style={{ transition: "stroke-dasharray 1s linear" }} /></svg>
      <span className="text-xs font-bold tabular-nums">{left}</span>
    </span>
  );
}

function Flashcards({ deck, marks, mark }) {
  const [i, setI] = useState(0);
  const [flip, setFlip] = useState(false);
  const [timer, setTimer] = useState(false);
  useEffect(() => { setI(0); setFlip(false); setTimer(false); }, [deck]);
  const q = deck[i];
  if (!q) return <Empty icon={Layers} title="No questions here" text="Pick another set above." />;
  const go2 = (d) => { setFlip(false); setTimer(false); setI((x) => (x + d + deck.length) % deck.length); };
  const set = (v) => { mark(q.id, v); go2(1); };
  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-3 flex items-center justify-between text-sm text-slate-500">
        <span>Card {i + 1} of {deck.length}</span>
        <div className="flex items-center gap-2">
          <Countdown running={timer} onDone={() => setFlip(true)} />
          <button onClick={() => setTimer((t) => !t)} className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-bold ring-1 ${timer ? "bg-ink text-surface ring-ink" : "ring-ink/15 hover:ring-accent"}`}>
            <Timer className="size-3.5" /> {timer ? "Stop" : "60 s answer"}
          </button>
        </div>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-dim2"><div className="h-full rounded-full bg-accent transition-[width] duration-500" style={{ width: `${((i + 1) / deck.length) * 100}%` }} /></div>

      <button onClick={() => { setFlip((f) => !f); setTimer(false); }} aria-label={flip ? "Show question" : "Show answer points"}
        className="group mt-5 block h-[22rem] w-full [perspective:1400px]">
        <div className={`relative size-full transition-transform duration-700 [transform-style:preserve-3d] ${flip ? "[transform:rotateY(180deg)]" : ""}`}>
          <div className="keep-light absolute inset-0 flex flex-col justify-between rounded-[2rem] bg-ink p-8 text-left text-surface [backface-visibility:hidden]">
            <div className="flex items-center justify-between">
              <span className="rounded-full bg-white/10 px-3 py-1 text-xs font-bold text-accent">{q.skill}</span>
              <span className="text-xs uppercase tracking-[0.16em] text-surface/50">{q.level}{q.source === "general" ? " · general" : ""}</span>
            </div>
            <p className="text-[clamp(1.5rem,3vw,2.1rem)] font-bold leading-tight tracking-[-0.04em]">{q.q}</p>
            <p className="text-sm text-surface/50">Say your answer out loud, then tap to see the key points.</p>
          </div>
          <div className="absolute inset-0 flex flex-col rounded-[2rem] border border-accent bg-surface p-8 text-left [backface-visibility:hidden] [transform:rotateY(180deg)]">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-accent-d">A good answer mentions</p>
            <ul className="mt-4 space-y-3">
              {q.points.map((p) => (
                <li key={p} className="flex items-start gap-3 text-[15px] text-ink">
                  <span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-accent-l text-accent-d"><Check className="size-3.5" /></span>{p}
                </li>
              ))}
            </ul>
            <p className="mt-auto text-sm text-slate-500">{q.q}</p>
          </div>
        </div>
      </button>

      <div className="mt-5 flex items-center justify-between gap-2">
        <button onClick={() => go2(-1)} className="grid size-11 place-items-center rounded-full ring-1 ring-ink/15 hover:ring-accent" aria-label="Previous"><ChevronLeft className="size-5" /></button>
        <div className="flex gap-2">
          <button onClick={() => set("practice")} className={`rounded-full px-5 py-2.5 text-sm font-bold ring-1 transition ${marks[q.id] === "practice" ? "bg-rose-50 text-rose-700 ring-rose-200" : "ring-ink/15 hover:ring-accent"}`}>Need practice</button>
          <button onClick={() => set("knew")} className={`rounded-full px-5 py-2.5 text-sm font-bold transition ${marks[q.id] === "knew" ? "bg-emerald-600 text-white" : "bg-ink text-surface hover:-translate-y-0.5"}`}>I knew it</button>
        </div>
        <button onClick={() => go2(1)} className="grid size-11 place-items-center rounded-full ring-1 ring-ink/15 hover:ring-accent" aria-label="Next"><ChevronRight className="size-5" /></button>
      </div>
    </div>
  );
}

export default function InterviewPage() {
  const { resume, family, setFamily, user } = useApp();
  const families = useFamilies();
  const ready = useLoad(() => (resume ? api.readiness(resume.id) : null), [resume?.id, user?.id]);
  useEffect(() => { if (!family && ready.data?.best_fit) setFamily(ready.data.best_fit); }, [family, ready.data, setFamily]);
  const data = useLoad(() => (resume && family ? api.interview(resume.id, family) : null), [resume?.id, family, user?.id]);
  const [tab, setTab] = useState("all");
  const [view, setView] = useState("cards");
  const [onlyPractice, setOnlyPractice] = useState(false);
  const [order, setOrder] = useState(0); // bump to reshuffle
  const [marks, setMarks] = useState(loadMarks);
  const mark = (id, v) => setMarks((m) => { const n = { ...m, [id]: v }; try { localStorage.setItem(KEY, JSON.stringify(n)); } catch { /* ignore */ } return n; });
  const reset = () => { setMarks({}); try { localStorage.removeItem(KEY); } catch { /* ignore */ } };

  const sections = data.data?.sections || [];
  const all = sections.flatMap((s) => s.questions.map((q) => ({ ...q, kind: s.kind })));
  const deck = useMemo(() => {
    let d = tab === "all" ? all : all.filter((q) => q.kind === tab);
    if (onlyPractice) d = d.filter((q) => marks[q.id] === "practice");
    if (order) d = shuffle(d, order);
    return d;
  }, [data.data, tab, onlyPractice, order]); // eslint-disable-line react-hooks/exhaustive-deps
  const knew = all.filter((q) => marks[q.id] === "knew").length;
  const practice = all.filter((q) => marks[q.id] === "practice").length;

  if (!resume) {
    return <Empty icon={MessageSquareText} title="No resume yet" text="Upload your resume to get interview questions for your skills."
      action={<Button onClick={() => go("upload")}>Upload resume</Button>} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Interview prep" title="Practise for the interview"
        subtitle="Questions on the skills you have, the ones you are learning, and HR questions every fresher gets."
        actions={
          <select value={family} onChange={(e) => setFamily(e.target.value)} className="rounded-full border border-ink/15 bg-surface px-4 py-2 text-sm">
            {!family && <option value="">Choosing a role...</option>}
            {families.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
        } />
      <ErrorBox error={data.error} />

      <div className="grid grid-cols-3 gap-3">
        {[["Questions", all.length, "bg-ink text-surface keep-light", "text-accent"], ["I knew it", knew, "bg-surface border border-ink/[.08]", "text-emerald-700"], ["Need practice", practice, "bg-surface border border-ink/[.08]", "text-rose-600"]].map(([l, v, box, num]) => (
          <div key={l} className={`rounded-2xl p-4 ${box}`}>
            <p className="text-xs font-bold opacity-60">{l}</p>
            <p className={`mt-1 text-3xl font-bold tracking-[-0.04em] ${num}`}>{v}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <div className="inline-flex flex-wrap rounded-full bg-dim2/70 p-1 text-sm font-bold">
          {[["all", "All"], ...sections.map((s) => [s.kind, s.title])].map(([k, l]) => (
            <button key={k} onClick={() => setTab(k)} className={`rounded-full px-4 py-1.5 transition ${tab === k ? "bg-ink text-surface" : "text-slate-500 hover:text-ink"}`}>{l}</button>
          ))}
        </div>
        <label className="ml-1 flex items-center gap-2 text-sm text-slate-600"><input type="checkbox" checked={onlyPractice} onChange={(e) => setOnlyPractice(e.target.checked)} className="accent-[#b98b6e]" /> Only "need practice"</label>
        <div className="ml-auto flex items-center gap-2">
          <button onClick={() => setOrder((o) => o + 1)} title="Shuffle" className="grid size-9 place-items-center rounded-full ring-1 ring-ink/15 hover:ring-accent"><Shuffle className="size-4" /></button>
          <button onClick={reset} title="Clear my marks" className="grid size-9 place-items-center rounded-full ring-1 ring-ink/15 hover:ring-accent"><RotateCcw className="size-4" /></button>
          <div className="inline-flex rounded-full bg-dim p-1">
            {[["cards", Layers], ["list", List]].map(([v, Icon]) => (
              <button key={v} onClick={() => setView(v)} aria-pressed={view === v} title={v === "cards" ? "Flashcards" : "List"}
                className={`rounded-full p-1.5 ${view === v ? "bg-ink text-surface" : "text-slate-500"}`}><Icon className="size-4" /></button>
            ))}
          </div>
        </div>
      </div>
      {tab !== "all" && <p className="-mt-3 text-sm text-slate-500">{sections.find((s) => s.kind === tab)?.hint}</p>}

      {data.loading && !data.data && <Skeleton className="h-96 rounded-[2rem]" />}
      {data.data && view === "cards" && <Flashcards deck={deck} marks={marks} mark={mark} />}
      {data.data && view === "list" && (
        <div className="grid gap-3">
          {deck.map((q, k) => (
            <details key={q.id} className="group rounded-2xl border border-ink/[.08] bg-surface p-5 animate-rise" style={{ animationDelay: `${Math.min(k, 10) * 40}ms` }}>
              <summary className="flex cursor-pointer list-none items-start gap-3">
                <span className="mt-0.5 shrink-0 rounded-full bg-dim px-2.5 py-0.5 text-xs font-bold text-slate-600">{q.skill}</span>
                <span className="flex-1 font-bold text-ink">{q.q}</span>
                {marks[q.id] && <span className={`text-xs font-bold ${marks[q.id] === "knew" ? "text-emerald-700" : "text-rose-600"}`}>{marks[q.id] === "knew" ? "Knew it" : "Practise"}</span>}
              </summary>
              <ul className="mt-3 list-disc space-y-1 pl-6 text-sm text-slate-600">{q.points.map((p) => <li key={p}>{p}</li>)}</ul>
              <div className="mt-3 flex gap-2 pl-1">
                <button onClick={() => mark(q.id, "practice")} className="rounded-full px-3 py-1 text-xs font-bold ring-1 ring-ink/15">Need practice</button>
                <button onClick={() => mark(q.id, "knew")} className="rounded-full bg-ink px-3 py-1 text-xs font-bold text-surface">I knew it</button>
              </div>
            </details>
          ))}
          {!deck.length && <Empty icon={List} title="No questions here" text="Pick another set above." />}
        </div>
      )}
    </div>
  );
}

// Fisher-Yates with a small seeded generator, so a shuffle is stable until the next click.
function shuffle(list, seed) {
  const out = [...list];
  let x = seed * 2654435761 % 4294967296 || 1;
  const rand = () => ((x = (x * 1664525 + 1013904223) % 4294967296) / 4294967296);
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
