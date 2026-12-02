import { useEffect, useState } from "react";
import { BarChart3, Briefcase, FileUp, Map, X } from "lucide-react";
import { api, loadSavedResume, saveResume } from "./api.js";
import UploadPage from "./pages/UploadPage.jsx";
import JobsPage from "./pages/JobsPage.jsx";
import RoadmapPage from "./pages/RoadmapPage.jsx";
import MarketPage from "./pages/MarketPage.jsx";

const PAGES = [
  { id: "upload", label: "Upload resume", icon: FileUp },
  { id: "jobs", label: "Matching jobs", icon: Briefcase },
  { id: "roadmap", label: "Skill roadmap", icon: Map },
  { id: "market", label: "Market", icon: BarChart3 },
];

function pageFromHash() {
  const id = window.location.hash.replace("#/", "");
  return PAGES.some((p) => p.id === id) ? id : "upload";
}

export default function App() {
  const [page, setPage] = useState(pageFromHash);
  const [resume, setResume] = useState(loadSavedResume);
  // Family picked on the jobs page, so the roadmap opens on the same role.
  const [family, setFamily] = useState("");

  // A link like /?resume=12#/jobs opens that resume directly (handy for demos and grading).
  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("resume");
    if (id) api.resume(id).then(chooseResume).catch(() => {});
  }, []);

  useEffect(() => {
    const onHash = () => setPage(pageFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const go = (id) => {
    window.location.hash = `#/${id}`;
  };

  const chooseResume = (r) => {
    setResume(r);
    saveResume(r);
  };

  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-slate-200 bg-white p-4 md:flex">
        <div className="mb-8 flex items-center gap-2 px-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 font-bold text-white">C</div>
          <span className="text-lg font-bold text-slate-900">CareerAI</span>
        </div>
        <nav className="space-y-1">
          {PAGES.map((p) => (
            <button
              key={p.id}
              onClick={() => go(p.id)}
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                page === p.id ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-50"
              }`}
            >
              <p.icon className="h-4 w-4" /> {p.label}
            </button>
          ))}
        </nav>
        {resume && (
          <div className="mt-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="font-semibold text-slate-700">Current resume</p>
                <p className="truncate" title={resume.filename}>{resume.filename}</p>
                <p>{resume.skills.length} skills found</p>
              </div>
              <button onClick={() => chooseResume(null)} title="Forget this resume" className="text-slate-400 hover:text-slate-700">
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar for small screens */}
        <div className="flex gap-1 overflow-x-auto border-b border-slate-200 bg-white px-3 py-2 md:hidden">
          {PAGES.map((p) => (
            <button
              key={p.id}
              onClick={() => go(p.id)}
              className={`shrink-0 rounded-md px-3 py-1.5 text-sm ${page === p.id ? "bg-brand-50 text-brand-700" : "text-slate-600"}`}
            >
              {p.label}
            </button>
          ))}
        </div>
        <main className="mx-auto w-full max-w-5xl flex-1 p-4 md:p-8">
          {page === "upload" && <UploadPage resume={resume} onResume={chooseResume} go={go} />}
          {page === "jobs" && <JobsPage resume={resume} go={go} family={family} setFamily={setFamily} />}
          {page === "roadmap" && <RoadmapPage resume={resume} go={go} family={family} setFamily={setFamily} />}
          {page === "market" && <MarketPage />}
        </main>
      </div>
    </div>
  );
}
