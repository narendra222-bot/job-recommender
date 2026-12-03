import { useEffect } from "react";
import { CheckCircle2, FileText, Lock, TrendingUp, Undo2 } from "lucide-react";
import { api } from "../api.js";
import { Button, Card, Empty, ErrorBox, PageHeader, Ring, SectionTitle, Skeleton, Stat } from "../components.jsx";
import { useFamilies } from "../hooks.js";
import { go, useApp, useLoad } from "../store.jsx";

// Readiness over time: one point per uploaded resume, plus "now" (with learned skills).
function Timeline({ points, now }) {
  const all = [...points.map((p) => ({ label: new Date(p.date).toLocaleDateString(undefined, { month: "short", day: "numeric" }), score: p.score, name: p.filename })),
    { label: "Now", score: now, name: "Latest resume + skills you marked as learned", now: true }];
  const W = 1000, H = 260, P = 36;
  const x = (i) => (all.length === 1 ? W / 2 : P + (i * (W - 2 * P)) / (all.length - 1));
  const y = (s) => H - P - (s / 100) * (H - 2 * P);
  const path = all.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p.score)}`).join(" ");
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Readiness over time">
      {[0, 25, 50, 75, 100].map((g) => (
        <g key={g}>
          <line x1={P} x2={W - P} y1={y(g)} y2={y(g)} stroke="#eef2f7" />
          <text x={P - 8} y={y(g) + 4} textAnchor="end" fontSize="10" fill="#94a3b8">{g}</text>
        </g>
      ))}
      <path d={path} fill="none" stroke="#2753e0" strokeWidth="2.5" strokeLinejoin="round" />
      {all.map((p, i) => (
        <g key={i}>
          <circle cx={x(i)} cy={y(p.score)} r={p.now ? 6 : 4.5} fill={p.now ? "#059669" : "#2753e0"} stroke="white" strokeWidth="2">
            <title>{`${p.name}: ${p.score}%`}</title>
          </circle>
          <text x={x(i)} y={y(p.score) - 12} textAnchor="middle" fontSize="11" fontWeight="600" fill="#334155">{p.score}%</text>
          <text x={x(i)} y={H - 8} textAnchor="middle" fontSize="10" fill="#64748b">{p.label}</text>
        </g>
      ))}
    </svg>
  );
}

export default function ProgressPage() {
  const { user, openAuth, resume, setResume, family, setFamily, refreshResume } = useApp();
  const families = useFamilies();
  const ready = useLoad(() => (user && resume ? api.readiness(resume.id) : null), [user?.id, resume?.id]);
  useEffect(() => {
    if (!family && ready.data?.best_fit) setFamily(ready.data.best_fit);
  }, [family, ready.data, setFamily]);
  const fam = family || families[0]?.id;

  const timeline = useLoad(() => (user && fam ? api.timeline(fam) : null), [user?.id, fam, resume?.id]);
  const learned = useLoad(() => (user ? api.progress() : null), [user?.id]);
  const history = useLoad(() => (user ? api.myResumes() : null), [user?.id, resume?.id]);

  if (!user) {
    return <Empty icon={Lock} title="Log in to track your progress"
      text="Save your resumes, mark roadmap skills as learned, and watch your readiness grow over time."
      action={<Button onClick={openAuth}>Log in or sign up</Button>} />;
  }

  async function unlearn(skillId) {
    await api.setProgress(skillId, false);
    learned.reload();
    timeline.reload();
  }

  const t = timeline.data;
  const first = t?.points?.[0]?.score;
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Progress" title="Your progress" subtitle="Readiness for a role across your resumes, plus the skills you marked as learned."
        actions={
          <select value={fam || ""} onChange={(e) => setFamily(e.target.value)} className="rounded-xl border border-slate-300 bg-surface px-3 py-2 text-sm">
            {families.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
        } />
      <ErrorBox error={timeline.error} />

      {resume && !resume.owned && (
        <Card className="flex flex-wrap items-center justify-between gap-3 border-brand-100 bg-brand-50/50">
          <p className="text-sm text-slate-700">Your current resume ({resume.filename}) is not saved to your account yet.</p>
          <Button size="sm" onClick={async () => { await api.claim(resume.id); await refreshResume(); history.reload(); timeline.reload(); }}>Save it</Button>
        </Card>
      )}

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="flex items-center gap-4 p-4">
          {t ? <Ring score={t.now} size={92} label="now" /> : <Skeleton className="h-20 w-20 rounded-full" />}
          <div>
            <p className="text-xs font-medium text-slate-500">Readiness now</p>
            <p className="text-sm text-slate-700">{families.find((f) => f.id === fam)?.name}</p>
          </div>
        </Card>
        <Stat icon={TrendingUp} label="Change since first resume" value={t && first !== undefined ? `${t.now - first >= 0 ? "+" : ""}${t.now - first}` : "–"} hint="points" />
        <Stat icon={CheckCircle2} label="Skills marked as learned" value={t ? t.learned : "–"} hint="from your roadmaps" />
      </div>

      <Card>
        <SectionTitle hint="Each dot is a resume you uploaded. The green dot adds the skills you marked as learned.">Readiness over time</SectionTitle>
        {!t && <Skeleton className="h-52" />}
        {t && (t.points.length === 0 ? <p className="py-8 text-center text-sm text-slate-500">Upload a resume while logged in to start your timeline.</p> : <Timeline points={t.points} now={t.now} />)}
        {t?.missing?.length > 0 && (
          <p className="mt-2 text-sm text-slate-600">Next most useful: <b>{t.missing.slice(0, 3).join(", ")}</b>.{" "}
            <button onClick={() => go("roadmap")} className="font-medium text-brand-600 hover:underline">Open roadmap</button></p>
        )}
      </Card>

      <div className="grid gap-5 [&>*]:min-w-0 md:grid-cols-2">
        <Card>
          <SectionTitle hint="Unmark a skill if you marked it by mistake.">Skills you learned</SectionTitle>
          {!learned.data && <Skeleton className="h-24" />}
          {learned.data?.length === 0 && <p className="text-sm text-slate-500">Nothing yet. Mark steps on your roadmap as you learn them.</p>}
          <ul className="divide-y divide-slate-100">
            {learned.data?.map((p) => (
              <li key={p.skill_id} className="flex items-center justify-between py-2">
                <span className="flex items-center gap-2 text-sm font-medium text-slate-700"><CheckCircle2 className="h-4 w-4 text-emerald-500" />{p.skill}</span>
                <span className="flex items-center gap-3 text-xs text-slate-400">
                  {new Date(p.done_at).toLocaleDateString()}
                  <button onClick={() => unlearn(p.skill_id)} title="Unmark" className="text-slate-300 hover:text-slate-600"><Undo2 className="h-3.5 w-3.5" /></button>
                </span>
              </li>
            ))}
          </ul>
        </Card>
        <Card>
          <SectionTitle hint="Upload a new version after you add skills or projects.">Your resumes</SectionTitle>
          {!history.data && <Skeleton className="h-24" />}
          <ul className="divide-y divide-slate-100">
            {history.data?.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-3 py-2">
                <span className="flex min-w-0 items-center gap-2 text-sm text-slate-700">
                  <FileText className="h-4 w-4 shrink-0 text-slate-400" /><span className="truncate">{r.filename}</span>
                </span>
                <span className="flex shrink-0 items-center gap-3 text-xs text-slate-400">
                  {new Date(r.uploaded_at).toLocaleDateString()} · {r.skills} skills
                  {resume?.id === r.id ? <span className="font-medium text-brand-600">current</span> : (
                    <button onClick={async () => setResume(await api.resume(r.id))} className="font-medium text-brand-600 hover:underline">Use</button>
                  )}
                </span>
              </li>
            ))}
          </ul>
          <Button variant="ghost" size="sm" className="mt-3" onClick={() => go("upload")}>Upload a new version</Button>
        </Card>
      </div>
    </div>
  );
}
