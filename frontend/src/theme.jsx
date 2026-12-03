// Light / dark theme. The choice is kept in localStorage and set on <html
// data-theme> (index.html applies it before React loads, so no flash).
import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

const KEY = "careerai.theme";

export function currentTheme() {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem(KEY, t); } catch { /* storage blocked */ }
  window.dispatchEvent(new Event("careerai-theme"));
}

export function ThemeToggle({ className = "" }) {
  const [t, setT] = useState(currentTheme);
  useEffect(() => {
    const f = () => setT(currentTheme());
    window.addEventListener("careerai-theme", f);
    return () => window.removeEventListener("careerai-theme", f);
  }, []);
  const next = t === "dark" ? "light" : "dark";
  const swap = () => {
    if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const v = document.startViewTransition(() => setTheme(next));
      v.ready.catch(() => {}); v.finished.catch(() => {});
    } else setTheme(next);
  };
  return (
    <button onClick={swap} title={`Switch to ${next} mode`} aria-label={`Switch to ${next} mode`}
      className={`relative grid size-9 place-items-center overflow-hidden rounded-full border border-ink/15 text-ink transition hover:border-accent ${className}`}>
      <Sun className={`absolute size-4 transition duration-500 ${t === "dark" ? "rotate-90 scale-0 opacity-0" : "rotate-0 scale-100 opacity-100"}`} />
      <Moon className={`absolute size-4 transition duration-500 ${t === "dark" ? "rotate-0 scale-100 opacity-100" : "-rotate-90 scale-0 opacity-0"}`} />
    </button>
  );
}
