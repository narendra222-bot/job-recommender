import { useEffect, useState } from "react";
import { BarChart3, Briefcase, KanbanSquare, ClipboardCheck, FileUp, LayoutDashboard, LogIn, LogOut, Map, TrendingUp, X } from "lucide-react";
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
import ApplicationsPage from "./pages/ApplicationsPage.jsx";
import Landing from "./landing/Landing.jsx";
import LoginPage from "./LoginPage.jsx";
import sample from "./landing/sample.json";

const NAV = [
  { group: "Your career", items: [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "jobs", label: "Matching jobs", icon: Briefcase },
    { id: "roadmap", label: "Skill roadmap", icon: Map },
    { id: "progress", label: "Progress", icon: TrendingUp },
    { id: "applications", label: "Applications", icon: KanbanSquare },
  ] },
  { group: "Explore", items: [
    { id: "market", label: "Job market", icon: BarChart3 },
    { id: "upload", label: "Upload resume", icon: FileUp },
  ] },
  { group: "Team tools", items: [
    { id: "evaluation", label: "Evaluation", icon: ClipboardCheck },
  ] },
];
const PAGES = { dashboard: DashboardPage, upload: UploadPage, jobs: JobsPage, roadmap: RoadmapPage, progress: ProgressPage, market: MarketPage, evaluation: EvaluationPage, applications: ApplicationsPage };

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
      <div className="flex items-center gap-2 rounded-full bg-accent-l px-3 py-1.5 text-xs font-bold text-accent-d">
        <ClipboardCheck className="h-3.5 w-3.5" /> Grading as {grader}
        <button onClick={() => setGrader("")} className="text-amber-600 hover:text-amber-900" title="Stop grading"><X className="h-3.5 w-3.5" /></button>
      </div>
    );
  }
  return (
    <>
      <button onClick={() => setOpen(true)} className="rounded-full px-3 py-1.5 text-xs font-medium text-slate-500 hover:bg-dim2">
        Grader mode
      </button>
      {open && <GraderModal onClose={() => setOpen(false)} />}
    </>
  );
}

const TICKER = sample.jobs.slice(0, 6);

function SideCard() {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((x) => (x + 1) % TICKER.length), 2600);
    return () => clearInterval(t);
  }, []);
  return (
    <div className="relative mt-4 h-44 overflow-hidden rounded-[1.25rem]">
      <img src="/img/hero@480.webp" alt="" className="absolute inset-0 size-full object-cover animate-kb" />
      <div className="absolute inset-0 bg-gradient-to-t from-ink/90 to-transparent" />
      <div className="absolute inset-x-2.5 bottom-2.5 rounded-2xl bg-surface/95 px-3 py-2.5 text-ink animate-bob">
        <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-accent-d">Jobs in the data</span>
        <div className="relative h-5">
          {TICKER.map((j, k) => (
            <b key={k} className={`absolute inset-0 truncate text-sm transition duration-500 ${k === i ? "opacity-100" : "translate-y-2 opacity-0"}`}>{j.title}</b>
          ))}
        </div>
      </div>
    </div>
  );
}

function Shell({ page }) {
  const { resume, setResume, user, logout, authOpen } = useApp();
  const Page = PAGES[page];
  const initials = user?.name?.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();

  return (
    <div className="flex min-h-screen bg-dim">
      <aside className="sticky top-0 hidden h-screen w-[17rem] shrink-0 p-3 md:flex">
        <div className="flex flex-1 flex-col overflow-y-auto rounded-[1.75rem] bg-ink px-4 py-6 text-surface">
          <button onClick={() => go("")} className="px-3 text-left text-sm font-bold uppercase tracking-[0.24em]">Career<span className="text-accent">AI</span></button>
          <nav className="mt-8 space-y-6">
            {NAV.map((g) => (
              <div key={g.group}>
                <p className="mb-2 px-3 text-[11px] font-bold uppercase tracking-[0.16em] text-surface/40">{g.group}</p>
                <div className="space-y-1">
                  {g.items.map((p) => (
                    <button key={p.id} onClick={() => go(p.id)}
                      className={`flex w-full items-center gap-3 rounded-full px-4 py-2.5 text-sm font-medium transition ${
                        page === p.id ? "bg-surface text-ink" : "text-surface/65 hover:bg-white/[.07] hover:text-surface"}`}>
                      <p.icon className={`size-4 ${page === p.id ? "text-accent-d" : ""}`} /> {p.label}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </nav>
          <div className="mt-auto pt-6">
            {resume && (
              <div className="rounded-[1.25rem] border border-white/10 p-3 text-xs">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-bold text-surface">Current resume</p>
                    <p className="truncate text-surface/60" title={resume.filename}>{resume.filename}</p>
                    <p className="text-surface/40">{resume.skills.length} skills · {resume.owned ? "saved to account" : "not saved"}</p>
                  </div>
                  <button onClick={() => setResume(null)} title="Forget this resume on this device" className="text-surface/40 hover:text-surface">
                    <X className="size-4" />
                  </button>
                </div>
              </div>
            )}
            <SideCard />
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="sticky top-0 z-30 flex items-center justify-between gap-3 bg-dim/85 px-4 py-3 backdrop-blur md:px-10">
          <div className="flex gap-1 overflow-x-auto md:hidden">
            <button onClick={() => go("")} className="shrink-0 px-2 text-xs font-bold uppercase tracking-[0.2em]">C<span className="text-accent">AI</span></button>
            {NAV.flatMap((g) => g.items).map((p) => (
              <button key={p.id} onClick={() => go(p.id)} className={`shrink-0 rounded-full px-3 py-1.5 text-xs font-medium ${page === p.id ? "bg-ink text-surface" : "text-slate-600"}`}>
                {p.label}
              </button>
            ))}
          </div>
          <div className="hidden text-sm text-slate-500 md:block">Built on 5,116 real tech job postings</div>
          <div className="flex shrink-0 items-center gap-2">
            <GraderToggle />
            {user ? (
              <div className="flex items-center gap-2">
                <div className="grid size-9 place-items-center rounded-full bg-accent-l text-xs font-bold text-accent-d" title={user.email}>{initials}</div>
                <span className="hidden text-sm font-bold text-ink sm:block">{user.name}</span>
                <button onClick={() => { logout(); go(""); }} className="ml-1 rounded-full border border-ink/15 px-3.5 py-1.5 text-xs font-bold hover:border-accent" title="Log out">
                  <LogOut className="mr-1 inline size-3.5" />Log out
                </button>
              </div>
            ) : (
              <button onClick={() => go("login")} className="inline-flex items-center gap-1.5 rounded-full bg-ink px-4 py-2 text-xs font-bold text-surface">
                <LogIn className="size-3.5" /> Log in
              </button>
            )}
          </div>
        </div>
        <main key={page} className="mx-auto w-full max-w-6xl flex-1 px-4 pb-16 pt-6 md:px-10">
          <Page />
        </main>
      </div>
      {authOpen && <AuthModal />}
    </div>
  );
}

function Router() {
  const read = () => window.location.hash.replace(/^#\/?/, "");
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const onHash = () => {
      const next = read();
      const swap = () => { setRoute(next); window.scrollTo(0, 0); };
      if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
        const t = document.startViewTransition(swap);
        t.ready.catch(() => {}); t.finished.catch(() => {});
      } else swap();
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  if (route === "login" || route === "signup") return <LoginPage mode={route} />;
  if (PAGES[route]) return <Shell page={route} />;
  return <Landing />;
}

export default function App() {
  return (
    <AppProvider>
      <Router />
    </AppProvider>
  );
}
