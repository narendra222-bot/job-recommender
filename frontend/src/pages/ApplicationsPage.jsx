// Application tracker: a board of saved jobs. Drag a card to another column
// (or use its menu) to change the status. Notes save when you leave the box.
import { useEffect, useState } from "react";
import { Briefcase, ExternalLink, GripVertical, MapPin, Trash2 } from "lucide-react";
import { api } from "../api.js";
import { Button, Empty, ErrorBox, PageHeader, Skeleton } from "../components.jsx";
import { JobDrawer } from "../MatchDrawer.jsx";
import { go, useApp, useLoad } from "../store.jsx";

const COLUMNS = [
  { id: "saved", label: "Saved", hint: "Jobs to look at" },
  { id: "applied", label: "Applied", hint: "Waiting to hear back" },
  { id: "interview", label: "Interview", hint: "Getting ready" },
  { id: "offer", label: "Offer", hint: "Well done" },
  { id: "rejected", label: "Closed", hint: "Not this time" },
];

function Card({ item, onMove, onRemove, onNote, onOpen, onDragStart }) {
  const [note, setNote] = useState(item.note);
  useEffect(() => setNote(item.note), [item.note]);
  const j = item.job;
  return (
    <article draggable onDragStart={(e) => onDragStart(e, item.job_id)}
      className="group cursor-grab rounded-[1.1rem] border border-ink/[.08] bg-surface p-3.5 shadow-[0_10px_24px_-20px_rgba(22,22,22,.5)] transition hover:-translate-y-0.5 hover:shadow-[0_18px_36px_-24px_rgba(22,22,22,.5)] active:cursor-grabbing">
      <div className="flex items-start gap-2">
        <GripVertical className="mt-0.5 size-4 shrink-0 text-slate-300" />
        <div className="min-w-0 flex-1">
          <button onClick={onOpen} className="block w-full text-left text-sm font-bold leading-snug text-ink hover:text-accent-d">{j.title}</button>
          <p className="mt-0.5 truncate text-xs text-slate-500">{j.company}</p>
          <p className="flex items-center gap-1 truncate text-xs text-slate-400"><MapPin className="size-3" />{j.remote ? "Remote" : j.location || "—"}</p>
          {j.salary && <p className="mt-1 text-xs font-bold text-emerald-700">{j.salary}</p>}
        </div>
      </div>
      <textarea value={note} onChange={(e) => setNote(e.target.value)} onBlur={(e) => e.target.value !== item.note && onNote(e.target.value)} rows={note ? 2 : 1}
        placeholder="Add a note…" maxLength={1000}
        className="mt-2.5 w-full resize-none rounded-lg bg-dim px-2.5 py-1.5 text-xs outline-none placeholder:text-slate-400 focus:ring-2 focus:ring-accent/30" />
      <div className="mt-2 flex items-center justify-between gap-2">
        <select value={item.status} onChange={(e) => onMove(e.target.value)} aria-label="Move to"
          className="rounded-full border border-ink/10 bg-surface px-2.5 py-1 text-xs font-medium outline-none">
          {COLUMNS.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
        </select>
        <div className="flex items-center gap-1 opacity-60 transition group-hover:opacity-100">
          {j.url && <a href={j.url} target="_blank" rel="noreferrer" title="Company site" className="rounded-full p-1.5 hover:bg-dim"><ExternalLink className="size-3.5" /></a>}
          <button onClick={onRemove} title="Remove" className="rounded-full p-1.5 hover:bg-rose-50 hover:text-rose-600"><Trash2 className="size-3.5" /></button>
        </div>
      </div>
    </article>
  );
}

export default function ApplicationsPage() {
  const { user, openAuth, trackJob } = useApp();
  const { data, error, loading, reload } = useLoad(() => (user ? api.applications() : null), [user]);
  const [items, setItems] = useState([]);
  const [over, setOver] = useState(null);
  const [openId, setOpenId] = useState(null);
  const [err, setErr] = useState(null);
  useEffect(() => { if (data) setItems(data.items); }, [data]);

  if (!user) {
    return (
      <div>
        <PageHeader eyebrow="Applications" title="Track your applications" subtitle="Save jobs, then move them from Saved to Applied, Interview and Offer." />
        <Empty icon={Briefcase} title="Log in to use the tracker" text="Your list is saved to your account so you can open it on any device."
          action={<Button onClick={openAuth}>Log in or sign up</Button>} />
      </div>
    );
  }

  async function move(jobId, status) {
    const before = items;
    setItems((xs) => xs.map((x) => (x.job_id === jobId ? { ...x, status } : x)));
    try { await trackJob(jobId, status); } catch (e) { setItems(before); setErr(e); }
  }
  async function remove(jobId) {
    const before = items;
    setItems((xs) => xs.filter((x) => x.job_id !== jobId));
    try { await trackJob(jobId, null); } catch (e) { setItems(before); setErr(e); }
  }
  async function saveNote(item, note) {
    try {
      const out = await api.saveApplication(item.job_id, { status: item.status, note });
      setItems((xs) => xs.map((x) => (x.job_id === item.job_id ? out : x)));
    } catch (e) { setErr(e); }
  }
  const onDragStart = (e, jobId) => { e.dataTransfer.setData("text/plain", String(jobId)); e.dataTransfer.effectAllowed = "move"; };
  const onDrop = (e, status) => {
    e.preventDefault();
    setOver(null);
    const id = Number(e.dataTransfer.getData("text/plain"));
    const item = items.find((x) => x.job_id === id);
    if (item && item.status !== status) move(id, status);
  };

  const counts = Object.fromEntries(COLUMNS.map((c) => [c.id, items.filter((x) => x.status === c.id).length]));
  const active = items.length - counts.rejected;
  return (
    <div>
      <PageHeader eyebrow="Applications" title="Track your applications"
        subtitle="Drag a card to move it. Notes save when you click outside the box."
        actions={<Button variant="ghost" onClick={() => go("jobs")}>Find more jobs</Button>} />
      <ErrorBox error={error || err} />

      <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[["Active", active], ["Applied or further", counts.applied + counts.interview + counts.offer], ["Interviews", counts.interview], ["Offers", counts.offer]].map(([l, v], i) => (
          <div key={l} className={`rounded-2xl p-4 ${i === 0 ? "bg-ink text-surface" : "border border-ink/[.08] bg-surface"}`}>
            <p className={`text-xs font-bold ${i === 0 ? "text-surface/60" : "text-slate-500"}`}>{l}</p>
            <p className={`mt-1 text-3xl font-bold tracking-[-0.04em] ${i === 0 ? "text-accent" : "text-ink"}`}>{v}</p>
          </div>
        ))}
      </div>

      {loading && !data ? (
        <Skeleton className="h-72" />
      ) : items.length === 0 ? (
        <Empty icon={Briefcase} title="No saved jobs yet" text="Press Save on any job in Matching jobs and it shows up here."
          action={<Button onClick={() => go("jobs")}>Open matching jobs</Button>} />
      ) : (
        <div className="-mx-4 overflow-x-auto px-4 pb-2">
          <div className="grid min-w-[60rem] grid-cols-5 gap-3">
            {COLUMNS.map((c) => (
              <section key={c.id} onDragOver={(e) => { e.preventDefault(); setOver(c.id); }} onDragLeave={() => setOver((o) => (o === c.id ? null : o))} onDrop={(e) => onDrop(e, c.id)}
                className={`flex min-h-[22rem] flex-col rounded-[1.4rem] p-2.5 transition ${over === c.id ? "bg-accent-l ring-2 ring-accent" : "bg-dim2/60"}`}>
                <header className="flex items-center justify-between px-1.5 pb-2.5 pt-1">
                  <div><h2 className="text-sm font-bold text-ink">{c.label}</h2><p className="text-[11px] text-slate-500">{c.hint}</p></div>
                  <span className={`grid size-7 place-items-center rounded-full text-xs font-bold ${counts[c.id] ? "bg-ink text-surface" : "bg-surface text-slate-400"}`}>{counts[c.id]}</span>
                </header>
                <div className="flex flex-1 flex-col gap-2.5">
                  {items.filter((x) => x.status === c.id).map((x) => (
                    <Card key={x.job_id} item={x} onDragStart={onDragStart} onOpen={() => setOpenId(x.job_id)}
                      onMove={(s) => move(x.job_id, s)} onRemove={() => remove(x.job_id)} onNote={(n) => saveNote(x, n)} />
                  ))}
                  {!counts[c.id] && <p className="mt-6 text-center text-xs text-slate-400">Drop a card here</p>}
                </div>
              </section>
            ))}
          </div>
        </div>
      )}
      {openId && <JobDrawer id={openId} onClose={() => { setOpenId(null); reload(); }} />}
    </div>
  );
}
