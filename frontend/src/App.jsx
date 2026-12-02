import { useEffect, useState } from "react";
import { BarChart3, Briefcase, ClipboardCheck, FileUp, LayoutDashboard, LogIn, LogOut, Map, TrendingUp, X } from "lucide-react";
import AuthModal from "./AuthModal.jsx";
import { Button, Modal } from "./components.jsx";
import { AppProvider, go, useApp } from "./store.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import UploadPage from "./pages/UploadPage.jsx";
import JobsPage from "./pages/JobsPage.jsx";
import RoadmapPage from "./pages/RoadmapPage.jsx";
import ProgressPage from "./pages/ProgressPage.jsx";
import MarketPage from "./pages/MarketPage.jsx";
import EvaluationPage from "./pages/EvaluationPage.jsx";

const NAV = [
  { group: "Your career", items: [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "jobs", label: "Matching jobs", icon: Briefcase },
    { id: "roadmap", label: "Skill roadmap", icon: Map },
    { id: "progress", label: "Progress", icon: TrendingUp },
  ] },
  { group: "Explore", items: [
    { id: "market", label: "Job market", icon: BarChart3 },
    { id: "upload", label: "Upload resume", icon: FileUp },
  ] },
  { group: "Team tools", items: [
    { id: "evaluation", label: "Evaluation", icon: ClipboardCheck },
  ] },
];
const PAGES = { dashboard: DashboardPage, upload: UploadPage, jobs: JobsPage, roadmap: RoadmapPage, progress: ProgressPage, market: MarketPage, evaluation: EvaluationPage };

function pageFromHash() {
  const id = window.location.hash.replace("#/", "");
  return PAGES[id] ? id : null;
}

function GraderModal({ onClose }) {
  const { setGrader } = useApp();
  const [name, setName] = useState("");
  return (
    <Modal onClose={onClose}>
      <h2 className="text-lg font-semibold text-slate-900">Grader mode</h2>
      <p className="mt-1 text-sm text-slate-500">
        For the evaluation team. You will grade jobs for each evaluation resume:
        0 unrelated, 1 nearby field, 2 possible match, 3 strong match.
      </p>
      <form className="mt-4 space-y-3" onSubmit={(e) => { e.preventDefault(); if (name.trim()) { setGrader(name.trim()); onClose(); go("evaluation"); } }}>
        <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name"
          className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100" />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={!name.trim()}>Start grading</Button>
        </div>
      </form>
    </Modal>
  );
}

function GraderToggle() {
  const { grader, setGrader } = useApp();
  const [open, setOpen] = useState(false);
  if (grader) {
    return (
      <div className="flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 ring-1 ring-amber-200">
        <ClipboardCheck className="h-3.5 w-3.5" /> Grading as {grader}
        <button onClick={() => setGrader("")} className="text-amber-600 hover:text-amber-900" title="Stop grading"><X className="h-3.5 w-3.5" /></button>
      </div>
    );
  }
  return (
    <>
      <button onClick={() => setOpen(true)} className="rounded-xl px-3 py-1.5 text-xs font-medium text-slate-500 hover:bg-slate-100">
        Grader mode
      </button>
      {open && <GraderModal onClose={() => setOpen(false)} />}
    </>
  );
}

function Shell() {
  const { resume, setResume, user, logout, openAuth, authOpen } = useApp();
  const [page, setPage] = useState(() => pageFromHash() || (resume ? "dashboard" : "upload"));

  useEffect(() => {
    const onHash = () => setPage(pageFromHash() || "dashboard");
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const Page = PAGES[page];
  const initials = user?.name?.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();

  return (
    <div className="flex min-h-screen bg-[#f7f8fb]">
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-slate-200/80 bg-white px-4 py-5 md:flex">
        <button onClick={() => go("dashboard")} className="mb-8 flex items-center gap-2.5 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-brand-700 text-white shadow-sm">
            <Briefcase className="h-4.5 w-4.5" />
          </div>
          <div className="text-left leading-tight">
            <p className="text-[15px] font-semibold text-slate-900">CareerAI</p>
            <p className="text-[11px] text-slate-400">Jobs · Skills · Roadmaps</p>
          </div>
        </button>
        <nav className="space-y-6">
          {NAV.map((g) => (
            <div key={g.group}>
              <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">{g.group}</p>
              <div className="space-y-0.5">
                {g.items.map((p) => (
                  <button key={p.id} onClick={() => go(p.id)}
                    className={`flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition ${
                      page === p.id ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"}`}>
                    <p.icon className="h-4 w-4" /> {p.label}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </nav>
        {resume && (
          <div className="mt-auto rounded-xl border border-slate-200 p-3 text-xs">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="font-semibold text-slate-700">Current resume</p>
                <p className="truncate text-slate-500" title={resume.filename}>{resume.filename}</p>
                <p className="text-slate-400">{resume.skills.length} skills · {resume.owned ? "saved to account" : "not saved"}</p>
              </div>
              <button onClick={() => setResume(null)} title="Forget this resume on this device" className="text-slate-300 hover:text-slate-600">
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-slate-200/80 bg-white/85 px-4 py-2.5 backdrop-blur md:px-8">
          <div className="flex gap-1 overflow-x-auto md:hidden">
            {NAV.flatMap((g) => g.items).map((p) => (
              <button key={p.id} onClick={() => go(p.id)} className={`shrink-0 rounded-lg px-2.5 py-1 text-xs ${page === p.id ? "bg-brand-50 text-brand-700" : "text-slate-600"}`}>
                {p.label}
              </button>
            ))}
          </div>
          <div className="hidden text-sm text-slate-400 md:block">Built on 5,000+ real tech job postings</div>
          <div className="flex shrink-0 items-center gap-2">
            <GraderToggle />
            {user ? (
              <div className="flex items-center gap-2">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-100 text-xs font-semibold text-brand-700" title={user.email}>{initials}</div>
                <span className="hidden text-sm font-medium text-slate-700 sm:block">{user.name}</span>
                <button onClick={logout} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700" title="Log out">
                  <LogOut className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <button onClick={openAuth} className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700">
                <LogIn className="h-3.5 w-3.5" /> Log in
              </button>
            )}
          </div>
        </div>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 md:px-8">
          <Page />
        </main>
      </div>
      {authOpen && <AuthModal />}
    </div>
  );
}

export default function App() {
  return (
    <AppProvider>
      <Shell />
    </AppProvider>
  );
}
