// Small building blocks shared by the landing sections.
import { useEffect, useRef, useState } from "react";

export const fmt = (n) => Number(n).toLocaleString("en-US");

export function useCycle(n, ms) {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (n < 2) return;
    const t = setInterval(() => setI((x) => (x + 1) % n), ms);
    return () => clearInterval(t);
  }, [n, ms]);
  return i;
}

export function useCount(to, ms = 1400) {
  const [v, setV] = useState(0);
  useEffect(() => {
    let raf;
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / ms);
      setV(Math.round(to * (1 - Math.pow(1 - k, 3))));
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [to, ms]);
  return v;
}

// Fade + rise when a block scrolls into view.
export function Reveal({ as: Tag = "div", className = "", delay = 0, children, ...rest }) {
  const ref = useRef(null);
  const [on, setOn] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => e.isIntersecting && (setOn(true), io.disconnect()), { threshold: 0.15 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return (
    <Tag ref={ref} style={{ transitionDelay: `${delay}ms` }}
      className={`transition-[opacity,transform] duration-700 ease-[cubic-bezier(.2,.7,.2,1)] ${on ? "translate-y-0 opacity-100" : "translate-y-5 opacity-0"} ${className}`} {...rest}>
      {children}
    </Tag>
  );
}

export const Eyebrow = ({ children, className = "" }) => <p className={`mb-3 text-xs font-bold uppercase tracking-[0.18em] text-accent ${className}`}>{children}</p>;
export const H2 = ({ children, className = "" }) => <h2 className={`m-0 text-[clamp(2.2rem,4.5vw,3.5rem)] font-bold leading-[1.02] tracking-[-0.05em] text-ink ${className}`}>{children}</h2>;
export const Pill = ({ dark, className = "", ...p }) => (
  <button {...p} className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-6 py-3 font-bold transition ${dark ? "bg-ink text-surface shadow-[0_14px_30px_-14px_rgba(22,22,22,.7)] hover:-translate-y-0.5" : "border border-ink/15 text-ink hover:border-accent"} ${className}`} />
);
