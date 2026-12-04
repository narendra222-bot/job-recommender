import { lazy, Suspense, useEffect, useState } from "react";
import { BarChart3, CalendarDays, FileDown, GitCompareArrows, MessageSquareText, Briefcase, KanbanSquare, ClipboardCheck, FileUp, LayoutDashboard, LogIn, LogOut, Map, MoreHorizontal, PanelLeftClose, PanelLeftOpen, TrendingUp, X } from "lucide-react";
import { ThemeToggle } from "./theme.jsx";
import { useJobCount } from "./hooks.js";
import AuthModal from "./AuthModal.jsx";
import { api, saved } from "./api.js";
import { Button, Modal } from "./components.jsx";
import { AppProvider, go, useApp } from "./store.jsx";
const DashboardPage = lazy(() => import("./pages/DashboardPage.jsx"));
const UploadPage = lazy(() => import("./pages/UploadPage.jsx"));
const JobsPage = lazy(() => import("./pages/JobsPage.jsx"));
const RoadmapPage = lazy(() => import("./pages/RoadmapPage.jsx"));
const ProgressPage = lazy(() => import("./pages/ProgressPage.jsx"));
const MarketPage = lazy(() => import("./pages/MarketPage.jsx"));
const EvaluationPage = lazy(() => import("./pages/EvaluationPage.jsx"));
const ApplicationsPage = lazy(() => import("./pages/ApplicationsPage.jsx"));
const PlanPage = lazy(() => import("./pages/PlanPage.jsx"));
const InterviewPage = lazy(() => import("./pages/InterviewPage.jsx"));
const ComparePage = lazy(() => import("./pages/ComparePage.jsx"));
const ReportPage = lazy(() => import("./pages/ReportPage.jsx"));
const Landing = lazy(() => import("./landing/Landing.jsx"));
const LoginPage = lazy(() => import("./LoginPage.jsx"));
import sample from "./landing/sample.json";

const NAV = [
  { group: "Your career", items: [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "jobs", label: "Matching jobs", icon: Briefcase },
    { id: "roadmap", label: "Skill roadmap", icon: Map },
    { id: "plan", label: "Study plan", icon: CalendarDays },
    { id: "interview", label: "Interview prep", icon: MessageSquareText },
    { id: "progress", label: "Progress", icon: TrendingUp },
    { id: "applications", label: "Applications", icon: KanbanSquare },
  ] },
  { group: "Explore", items: [
    { id: "market", label: "Job market", icon: BarChart3 },
    { id: "compare", label: "Compare roles", icon: GitCompareArrows },
    { id: "report", label: "PDF report", icon: FileDown },
    { id: "upload", label: "Upload resume", icon: FileUp },
  ] },
  { group: "Team tools", items: [
    { id: "evaluation", label: "Evaluation", icon: ClipboardCheck },
  ] },
];
const PAGES = { dashboard: DashboardPage, upload: UploadPage, jobs: JobsPage, roadmap: RoadmapPage, progress: ProgressPage, market: MarketPage, evaluation: EvaluationPage, applications: ApplicationsPage, plan: PlanPage, interview: InterviewPage, compare: ComparePage };

// Small account menu: who is logged in, and deleting the account (password again).
function AccountMenu({ user, initials, onLogout }) {
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function remove(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.deleteAccount(password);
      saved.setResume(null);
      onLogout();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="relative">
      <button onClick={() => setOpen((o) => !o)} aria-label="Account menu" aria-expanded={open}
        className="grid size-9 place-items-center rounded-full bg-accent-l text-xs font-bold text-accent-d ring-accent/40 hover:ring-2" title={user.email}>{initials}</button>
      {open && (
        <div className="absolute right-0 top-11 z-40 w-64 rounded-2xl border border-ink/10 bg-surface p-2 shadow-xl animate-rise">
          <p className="px-3 pt-2 text-sm font-bold text-ink">{user.name}</p>
          <p className="truncate px-3 pb-2 text-xs text-slate-500">{user.email}</p>
          <button onClick={() => { setOpen(false); setConfirm(true); }} className="w-full rounded-xl px-3 py-2 text-left text-sm text-rose-600 hover:bg-rose-50">Delete my account…</button>
        </div>
      )}
      {confirm && (
        <Modal onClose={() => setConfirm(false)}>
          <h2 className="text-lg font-bold text-ink">Delete your account?</h2>
          <p className="mt-1 text-sm text-slate-500">This deletes your account, your saved resumes, progress and applications. It cannot be undone.</p>
          <form onSubmit={remove} className="mt-4 space-y-3">
            <input type="password" autoFocus value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Your password" autoComplete="current-password"
              className="w-full rounded-xl border border-ink/15 bg-surface px-3 py-2 text-sm outline-none focus:border-accent" />
            {error && <p className="text-sm text-rose-600" role="alert">{error}</p>}
            <div className="flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={() => setConfirm(false)}>Cancel</Button>
              <button type="submit" disabled={!password || busy} className="rounded-full bg-rose-600 px-5 py-2 text-sm font-bold text-white disabled:opacity-50">{busy ? "Deleting…" : "Delete everything"}</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}

function GraderModal({ onClose }) {
  const { setGrader } = useApp();
  const [name, setName] = useState("");
  const [password, setPassword] = useState(saved.teamKey());
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function start(e) {
    e.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError("");
    // The server says yes when the password is right, or when no team password is set (local use).
    const ok = await api.checkTeam(password.trim()).catch(() => false);
    setBusy(false);
    if (!ok) return setError("Wrong team password. Ask your team lead for it.");
    saved.setTeamKey(password.trim());
    setGrader(name.trim());
    onClose();
    go("evaluation");
  }
  const input = "w-full rounded-xl border border-ink/15 bg-surface px-3 py-2 text-sm outline-none focus:border-accent focus:ring-4 focus:ring-accent/20";
  return (
    <Modal onClose={onClose}>
      <h2 className="text-lg font-bold text-ink">Grader mode</h2>
      <p className="mt-1 text-sm text-slate-500">
        For the evaluation team. You will grade jobs for each evaluation resume:
        0 unrelated, 1 nearby field, 2 possible match, 3 strong match.
      </p>
      <form className="mt-4 space-y-3" onSubmit={start}>
        <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" className={input} />
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Team password" autoComplete="current-password" className={input} />
        {error && <p className="text-sm text-[#b4452f]" role="alert">{error}</p>}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={!name.trim() || busy}>{busy ? "Checking…" : "Start grading"}</Button>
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

// Shown for the moment a page's code is loading (pages load on first visit).
function PageLoading({ full = false }) {
  return (
    <div className={`grid place-items-center ${full ? "min-h-dvh bg-surface" : "py-24"}`} aria-busy="true">
      <span className="relative grid size-10 place-items-center">
        <span className="absolute inset-0 rounded-full border-2 border-dim2" />
        <span className="absolute inset-0 animate-spin rounded-full border-2 border-transparent border-t-accent" />
      </span>
    </div>
  );
}

const MOBILE_TABS = ["dashboard", "jobs", "roadmap", "applications"];
const SHORT = { dashboard: "Home", jobs: "Jobs", roadmap: "Roadmap", applications: "Tracker" };

function Shell({ page }) {
  const { resume, setResume, user, logout, authOpen } = useApp();
  const jobCount = useJobCount();
  const Page = PAGES[page];
  const initials = user?.name?.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
  const [mini, setMini] = useState(() => { try { return localStorage.getItem("careerai.sidebar") === "mini"; } catch { return false; } });
  const [more, setMore] = useState(false);
  const toggleMini = () => setMini((m) => { try { localStorage.setItem("careerai.sidebar", m ? "full" : "mini"); } catch { /* ignore */ } return !m; });
  const items = NAV.flatMap((g) => g.items);
  const byId = Object.fromEntries(items.map((p) => [p.id, p]));
  useEffect(() => setMore(false), [page]);

  return (
    <div className="flex min-h-screen bg-dim">
      <aside className={`sticky top-0 hidden h-screen shrink-0 p-3 transition-[width] duration-300 md:flex ${mini ? "w-[5.75rem]" : "w-[17rem]"}`}>
        <div className="keep-light side-panel flex flex-1 flex-col overflow-y-auto overflow-x-hidden rounded-[1.75rem] bg-ink px-3 py-6 text-surface">
          <div className={`flex items-center ${mini ? "flex-col gap-4" : "justify-between px-2"}`}>
            <button onClick={() => go("")} className="text-sm font-bold uppercase tracking-[0.24em]" title="Home">{mini ? <>C<span className="text-accent">AI</span></> : <>Career<span className="text-accent">AI</span></>}</button>
            <button onClick={toggleMini} title={mini ? "Expand sidebar" : "Collapse sidebar"} aria-label={mini ? "Expand sidebar" : "Collapse sidebar"}
              className="grid size-8 place-items-center rounded-full text-surface/50 transition hover:bg-white/[.08] hover:text-surface">
              {mini ? <PanelLeftOpen className="size-4" /> : <PanelLeftClose className="size-4" />}
            </button>
          </div>
          <nav className="mt-8 space-y-6">
            {NAV.map((g) => (
              <div key={g.group}>
                {mini ? <div className="mx-auto mb-2 h-px w-6 bg-white/10" /> : <p className="mb-2 px-3 text-[11px] font-bold uppercase tracking-[0.16em] text-surface/40">{g.group}</p>}
                <div className="space-y-1">
                  {g.items.map((p) => (
                    <button key={p.id} onClick={() => go(p.id)} title={mini ? p.label : undefined}
                      className={`flex w-full items-center rounded-full text-sm font-medium transition ${mini ? "justify-center py-3" : "gap-3 px-4 py-2.5"} ${
                        page === p.id ? "bg-surface text-ink" : "text-surface/65 hover:bg-white/[.07] hover:text-surface"}`}>
                      <p.icon className={`size-4 shrink-0 ${page === p.id ? "text-accent-d" : ""}`} /> {!mini && p.label}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </nav>
          {!mini && (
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
          )}
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="sticky top-0 z-30 flex items-center justify-between gap-3 bg-dim/85 px-4 py-3 backdrop-blur md:px-10">
          <button onClick={() => go("")} className="text-sm font-bold uppercase tracking-[0.22em] md:hidden">Career<span className="text-accent">AI</span></button>
          <div className="hidden text-sm text-slate-500 md:block">{jobCount ? `Built on ${jobCount} real tech job postings` : "Built on real tech job postings"}</div>
          <div className="flex shrink-0 items-center gap-2">
            <span className="hidden sm:block"><GraderToggle /></span>
            <ThemeToggle />
            {user ? (
              <div className="flex items-center gap-2">
                <AccountMenu user={user} initials={initials} onLogout={() => { logout(); go(""); }} />
                <span className="hidden text-sm font-bold text-ink lg:block">{user.name}</span>
                <button onClick={() => { logout(); go(""); }} className="ml-1 rounded-full border border-ink/15 px-3.5 py-1.5 text-xs font-bold hover:border-accent" title="Log out">
                  <LogOut className="inline size-3.5 sm:mr-1" /><span className="hidden sm:inline">Log out</span>
                </button>
              </div>
            ) : (
              <button onClick={() => go("login")} className="inline-flex items-center gap-1.5 rounded-full bg-ink px-4 py-2 text-xs font-bold text-surface">
                <LogIn className="size-3.5" /> Log in
              </button>
            )}
          </div>
        </div>
        <main key={page} className="mx-auto w-full max-w-6xl flex-1 px-4 pb-28 pt-6 md:px-10 md:pb-16">
          <Suspense fallback={<PageLoading />}><Page /></Suspense>
        </main>
      </div>

      {/* phones: bottom tab bar */}
      <nav className="keep-light fixed inset-x-3 bottom-3 z-40 flex items-center justify-around rounded-full bg-ink/95 px-2 py-2 text-surface shadow-[0_20px_40px_-16px_rgba(22,22,22,.7)] backdrop-blur md:hidden">
        {MOBILE_TABS.map((id) => {
          const p = byId[id];
          const on = page === id;
          return (
            <button key={id} onClick={() => go(id)} className={`flex flex-col items-center gap-0.5 rounded-full px-3 py-1.5 text-[10px] font-bold transition ${on ? "bg-surface text-ink" : "text-surface/60"}`}>
              <p.icon className={`size-5 ${on ? "text-accent-d" : ""}`} />{SHORT[id]}
            </button>
          );
        })}
        <button onClick={() => setMore((m) => !m)} className={`flex flex-col items-center gap-0.5 rounded-full px-3 py-1.5 text-[10px] font-bold transition ${more || !MOBILE_TABS.includes(page) ? "bg-surface text-ink" : "text-surface/60"}`}>
          <MoreHorizontal className="size-5" />More
        </button>
      </nav>
      {more && (
        <div className="fixed inset-0 z-30 bg-ink/30 md:hidden" onClick={() => setMore(false)}>
          <div className="absolute inset-x-3 bottom-24 rounded-[1.5rem] bg-surface p-2 shadow-2xl animate-rise" onClick={(e) => e.stopPropagation()}>
            {items.filter((p) => !MOBILE_TABS.includes(p.id)).map((p) => (
              <button key={p.id} onClick={() => go(p.id)} className={`flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-left text-sm font-medium ${page === p.id ? "bg-dim text-ink" : "text-slate-600"}`}>
                <p.icon className="size-4" /> {p.label}
              </button>
            ))}
          </div>
        </div>
      )}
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
  if (route === "login" || route === "signup") return <Suspense fallback={<PageLoading full />}><LoginPage mode={route} /></Suspense>;
  if (route === "report") return <Suspense fallback={<PageLoading full />}><ReportPage /></Suspense>;
  if (PAGES[route]) return <Shell page={route} />;
  return <Suspense fallback={<PageLoading full />}><Landing /></Suspense>;
}

export default function App() {
  return (
    <AppProvider>
      <Router />
    </AppProvider>
  );
}
