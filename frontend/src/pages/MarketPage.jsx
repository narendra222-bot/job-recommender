import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Card, ErrorBox, PageHeader, ShareBar, Spinner } from "../components.jsx";
import Trends from "./Trends.jsx";

export default function MarketPage() {
  const [overview, setOverview] = useState(null);
  const [family, setFamily] = useState("");
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api
      .market()
      .then((d) => {
        setOverview(d);
        if (d.length) setFamily(d[0].family);
      })
      .catch(setError);
  }, []);

  useEffect(() => {
    if (!family) return;
    setDetail(null);
    api.market(family).then(setDetail).catch(setError);
  }, [family]);

  const maxJobs = Math.max(1, ...(overview || []).map((f) => f.jobs));

  return (
    <div>
      <PageHeader eyebrow="Explore" title="Job market" subtitle="What employers ask for, from the tech job postings in our data (2026 snapshots)." />
      <ErrorBox error={error} />
      {!overview && !error && <Spinner />}

      {overview && (
        <div className="grid gap-6 md:grid-cols-[1fr_1.3fr]">
          <Card>
            <h2 className="mb-3 font-semibold text-slate-800">Jobs per role</h2>
            <div className="space-y-1">
              {overview.map((f) => (
                <button
                  key={f.family}
                  onClick={() => setFamily(f.family)}
                  className={`w-full rounded-xl p-2 text-left transition ${family === f.family ? "bg-brand-50" : "hover:bg-slate-50"}`}
                >
                  <div className="flex justify-between text-sm">
                    <span className="font-medium text-slate-700">{f.name}</span>
                    <span className="tabular-nums text-slate-500">{f.jobs}</span>
                  </div>
                  <div className="mt-1 h-1.5 rounded-full bg-slate-100">
                    <div className="h-full rounded-full bg-brand-500" style={{ width: `${(100 * f.jobs) / maxJobs}%` }} />
                  </div>
                </button>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="font-semibold text-slate-800">Top skills: {detail?.name || "..."}</h2>
            <p className="mb-4 text-xs text-slate-500">Share of {detail?.jobs ?? "..."} jobs that mention each skill.</p>
            {!detail && <Spinner />}
            <div className="space-y-2">
              {detail?.skills.map((s) => (
                <div key={s.skill} className="flex items-center justify-between gap-3 text-sm">
                  <span className={s.type === "soft" ? "text-amber-700" : "text-slate-700"}>{s.skill}</span>
                  <ShareBar value={s.share} />
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
      {family && <Trends family={family} familyName={overview?.find((f) => f.family === family)?.name} />}
    </div>
  );
}
