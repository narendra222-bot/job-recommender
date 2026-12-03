// "Skills on the rise": skill shares across equal-size periods of dated job
// posts. Each period shows how many posts it has, so changes can be judged.
import { useState } from "react";
import { TrendingDown, TrendingUp } from "lucide-react";
import { api } from "../api.js";
import { Card, SectionTitle, Skeleton } from "../components.jsx";
import { useLoad } from "../store.jsx";

const pct = (x) => Math.round(x * 100);

function Spark({ values, up }) {
  const max = Math.max(...values, 0.01), w = 72, h = 26;
  const pts = values.map((v, i) => `${(i / (values.length - 1)) * w},${h - 3 - (v / max) * (h - 6)}`).join(" ");
  return (
    <svg width={w} height={h} className="overflow-visible">
      <polyline points={pts} fill="none" stroke={up ? "#657a4a" : "#a9523b"} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="spark" />
      {values.map((v, i) => <circle key={i} cx={(i / (values.length - 1)) * w} cy={h - 3 - (v / max) * (h - 6)} r="2.2" fill={up ? "#657a4a" : "#a9523b"} />)}
    </svg>
  );
}

function Row({ r, up }) {
  return (
    <li className="grid grid-cols-[1fr_auto_auto] items-center gap-3 py-2">
      <span className="min-w-0"><b className="block truncate text-sm text-ink">{r.skill}</b><span className="text-xs text-slate-500">{r.shares.map(pct).join("% → ")}% of posts</span></span>
      <Spark values={r.shares} up={up} />
      <span className={`w-14 text-right text-sm font-bold tabular-nums ${up ? "text-emerald-700" : "text-rose-600"}`}>{up ? "+" : ""}{pct(r.change)} pts</span>
    </li>
  );
}

export default function Trends({ family, familyName }) {
  const [scope, setScope] = useState("all");
  const fam = scope === "role" ? family : null;
  const { data, loading } = useLoad(() => api.trends(fam), [fam]);
  const rising = (data?.skills || []).filter((r) => r.change > 0.005).slice(0, 6);
  const falling = (data?.skills || []).filter((r) => r.change < -0.005).slice(-6).reverse();
  return (
    <Card className="mt-6">
      <SectionTitle hint={data?.periods?.length ? `Dated job posts only (${data.dated_jobs.toLocaleString("en-US")}), split into ${data.periods.length} periods with the same number of posts.` : "Dated job posts only."}
        right={
          <div className="inline-flex rounded-full bg-dim p-1 text-xs font-bold">
            {[["all", "All tech jobs"], ["role", familyName || "This role"]].map(([k, l]) => (
              <button key={k} onClick={() => setScope(k)} className={`rounded-full px-3 py-1.5 ${scope === k ? "bg-ink text-surface" : "text-slate-500"}`}>{l}</button>
            ))}
          </div>
        }>Skills on the rise</SectionTitle>
      {loading && !data && <Skeleton className="h-48" />}
      {data && !data.periods.length && <p className="rounded-xl bg-dim p-4 text-sm text-slate-600">{data.note} Only {data.dated_jobs} posts for this role have a date. Try "All tech jobs".</p>}
      {data && data.periods.length > 0 && (<>
        <div className="mb-4 flex flex-wrap gap-2">
          {data.periods.map((p, i) => (
            <span key={p.label} className="rounded-full bg-dim px-3 py-1 text-xs text-slate-600"><b className="text-ink">{i + 1}.</b> {p.label} · {p.jobs} posts</span>
          ))}
        </div>
        <div className="grid gap-6 [&>*]:min-w-0 md:grid-cols-2">
          <div><p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.14em] text-emerald-700"><TrendingUp className="size-4" /> Asked for more</p>
            <ul className="mt-1 divide-y divide-ink/[.06]">{rising.map((r) => <Row key={r.skill_id} r={r} up />)}</ul></div>
          <div><p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.14em] text-rose-600"><TrendingDown className="size-4" /> Asked for less</p>
            <ul className="mt-1 divide-y divide-ink/[.06]">{falling.map((r) => <Row key={r.skill_id} r={r} />)}</ul></div>
        </div>
        <p className="mt-4 text-xs text-slate-500">pts = percentage points between the first and last period. Small changes can be chance; treat them as hints, not facts.</p>
      </>)}
    </Card>
  );
}
