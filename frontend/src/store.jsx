// App-wide state: current resume, logged-in user, chosen role, grader mode.
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, saved } from "./api.js";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [resume, setResumeState] = useState(saved.resume);
  const [user, setUser] = useState(null);
  const [family, setFamily] = useState("");
  const [grader, setGraderState] = useState(saved.grader);
  const [authOpen, setAuthOpen] = useState(false);
  // job_id -> status for the logged-in user's application tracker
  const [applied, setApplied] = useState({});

  const setResume = useCallback((r) => {
    setResumeState(r);
    saved.setResume(r);
  }, []);

  const setGrader = useCallback((g) => {
    setGraderState(g);
    saved.setGrader(g);
  }, []);

  const logout = useCallback(() => {
    saved.setToken(null);
    setUser(null);
    // A resume saved to the account is private, so forget it on this device.
    setResumeState((r) => {
      if (r?.owned) {
        saved.setResume(null);
        return null;
      }
      return r;
    });
  }, []);

  const loginWith = useCallback(async (data) => {
    saved.setToken(data.token);
    // With no resume open on this device, open the newest one saved to the account.
    if (!saved.resume()) {
      try {
        const mine = await api.myResumes();
        if (mine.length) setResume(await api.resume(mine[0].id));
      } catch {
        // no saved resumes: the user lands on Upload
      }
    }
    setUser(data.user);
    setAuthOpen(false);
  }, [setResume]);

  // Restore the session, and open "?resume=12" links.
  useEffect(() => {
    const dropPrivateResume = () => {
      // A resume saved to an account is private: without a valid login, forget it here.
      if (saved.resume()?.owned) setResume(null);
    };
    if (saved.token()) {
      api.me().then(setUser).catch(() => {
        saved.setToken(null);
        dropPrivateResume();
      });
    } else {
      dropPrivateResume();
    }
    // Resumes saved on this device before keys existed cannot be opened any more.
    const kept = saved.resume();
    if (kept && !kept.owned && !kept.access_key) setResume(null);
    // Share links: ?resume=12&key=... (the key is needed for resumes without an account).
    const q = new URLSearchParams(window.location.search);
    const id = q.get("resume");
    if (id) {
      const key = q.get("key");
      if (key) saved.setResume({ id: Number(id), access_key: key, owned: false, skills: [], sections: [], warnings: [] });
      api.resume(id).then(setResume).catch(() => {});
    }
  }, [setResume]);

  // Load the tracker whenever the user changes.
  useEffect(() => {
    if (!user) return setApplied({});
    api.applications().then((r) => setApplied(Object.fromEntries(r.items.map((a) => [a.job_id, a.status])))).catch(() => {});
  }, [user]);

  const trackJob = useCallback(async (jobId, status) => {
    if (status) await api.saveApplication(jobId, { status });
    else await api.removeApplication(jobId);
    setApplied((m) => {
      const next = { ...m };
      if (status) next[jobId] = status;
      else delete next[jobId];
      return next;
    });
  }, []);

  // Refresh the stored resume (it may have been claimed or changed).
  const refreshResume = useCallback(async () => {
    if (resume) setResume(await api.resume(resume.id));
  }, [resume, setResume]);

  const value = {
    resume, setResume, refreshResume,
    user, loginWith, logout,
    family, setFamily,
    applied, trackJob,
    grader, setGrader,
    authOpen, openAuth: () => setAuthOpen(true), closeAuth: () => setAuthOpen(false),
  };
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export const useApp = () => useContext(AppContext);

export function go(page) {
  window.location.hash = `#/${page}`;
}

// Small data-loading hook: { data, error, loading, reload }.
export function useLoad(fn, deps) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    Promise.resolve()
      .then(fn)
      .then((data) => alive && setState({ data, error: null, loading: false }))
      .catch((error) => alive && setState({ data: null, error, loading: false }));
    return () => {
      alive = false;
    };
  }, [...deps, tick]);
  return { ...state, reload: () => setTick((t) => t + 1) };
}
