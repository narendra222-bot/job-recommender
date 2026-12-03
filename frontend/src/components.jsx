import { AlertCircle, Loader2, X } from "lucide-react";

export function Card({ className = "", children, ...rest }) {
  return (
    <div className={`rounded-2xl border border-ink/[.08] bg-surface p-5 transition-[box-shadow,transform] duration-300 hover:shadow-[0_24px_50px_-36px_rgba(22,22,22,.45)] ${className}`} {...rest}>
      {children}
    </div>
  );
}

export function PageHeader({ title, subtitle, actions, eyebrow }) {
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div>
        {eyebrow && <p className="mb-2 text-xs font-bold uppercase tracking-[0.18em] text-accent-d">{eyebrow}</p>}
        <h1 className="text-[clamp(2rem,3.6vw,3.2rem)] font-bold leading-[0.98] tracking-[-0.055em] text-ink">{title}</h1>
        {subtitle && <p className="mt-3 max-w-2xl text-base text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

export function SectionTitle({ children, hint, right }) {
  return (
    <div className="mb-3 flex items-end justify-between gap-3">
      <div>
        <h2 className="text-lg font-bold tracking-[-0.03em] text-ink">{children}</h2>
        {hint && <p className="text-xs text-slate-500">{hint}</p>}
      </div>
      {right}
    </div>
  );
}

const CHIP = {
  have: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  missing: "bg-rose-50 text-rose-700 ring-rose-200",
  neutral: "bg-slate-50 text-slate-700 ring-slate-200",
  soft: "bg-amber-50 text-amber-800 ring-amber-200",
  brand: "bg-brand-50 text-brand-700 ring-brand-100",
};

export function Chip({ kind = "neutral", children, title, onClick, active }) {
  const Tag = onClick ? "button" : "span";
  return (
    <Tag
      title={title}
      onClick={onClick}
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset transition ${
        active ? "bg-brand-600 text-white ring-brand-600" : CHIP[kind]
      } ${onClick ? "cursor-pointer hover:ring-brand-500" : ""}`}
    >
      {kind === "have" && !active && <span aria-hidden>✓</span>}
      {kind === "missing" && !active && <span aria-hidden>✕</span>}
      {children}
    </Tag>
  );
}

export function Badge({ children, className = "" }) {
  return <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ${className || "bg-slate-100 text-slate-600"}`}>{children}</span>;
}

export const LEVEL_STYLE = {
  entry: "bg-emerald-50 text-emerald-700",
  mid: "bg-sky-50 text-sky-700",
  senior: "bg-violet-50 text-violet-700",
};

export function Spinner({ label = "Loading..." }) {
  return (
    <div className="flex items-center gap-3 py-8 text-sm text-slate-500">
      <span className="relative grid size-8 place-items-center">
        <span className="absolute inset-0 rounded-full border-2 border-dim2" />
        <span className="absolute inset-0 animate-spin rounded-full border-2 border-transparent border-t-accent" />
        <span className="size-1.5 rounded-full bg-accent animate-pulse" />
      </span>
      {label}
    </div>
  );
}

export function Skeleton({ className = "h-24" }) {
  return <div className={`shimmer rounded-2xl ${className}`} />;
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return (
    <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" /> <span>{String(error.message || error)}</span>
    </div>
  );
}

export function Empty({ icon: Icon, title, text, action }) {
  return (
    <Card className="flex flex-col items-center py-14 text-center">
      {Icon && (
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
          <Icon className="h-6 w-6" />
        </div>
      )}
      <p className="font-semibold text-slate-800">{title}</p>
      {text && <p className="mt-1 max-w-md text-sm text-slate-500">{text}</p>}
      {action && <div className="mt-5">{action}</div>}
    </Card>
  );
}

export function Button({ variant = "primary", size = "md", className = "", ...props }) {
  const styles = {
    primary: "bg-ink text-surface shadow-[0_12px_26px_-14px_rgba(22,22,22,.7)] hover:-translate-y-0.5 disabled:bg-slate-300 disabled:shadow-none disabled:translate-y-0",
    ghost: "bg-transparent text-ink ring-1 ring-inset ring-ink/15 hover:ring-accent disabled:opacity-50",
    subtle: "bg-dim text-ink hover:bg-dim2",
    link: "text-accent-d hover:underline px-0",
  };
  const sizes = { sm: "px-3.5 py-1.5 text-xs", md: "px-5 py-2.5 text-sm" };
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-full font-bold transition disabled:cursor-not-allowed ${sizes[size]} ${styles[variant]} ${className}`}
      {...props}
    />
  );
}

// A horizontal percentage bar with its number.
export function ShareBar({ value, width = "w-24", color = "bg-brand-500" }) {
  const pct = Math.round((value || 0) * 100);
  return (
    <div className="flex items-center gap-2">
      <div className={`h-1.5 ${width} overflow-hidden rounded-full bg-slate-100`}>
        <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.min(pct, 100)}%` }} />
      </div>
      <span className="w-9 text-right text-xs tabular-nums text-slate-500">{pct}%</span>
    </div>
  );
}

export function scoreColor(score) {
  if (score >= 70) return { stroke: "#657a4a", text: "text-emerald-700", bg: "bg-emerald-600" };
  if (score >= 40) return { stroke: "#b98b6e", text: "text-accent-d", bg: "bg-brand-500" };
  return { stroke: "#c79d80", text: "text-accent-d", bg: "bg-brand-300" };
}

// Circular score (0-100).
export function Ring({ score, size = 120, label = "ready", track = "#ebe5dc", light = false }) {
  const r = (size - 14) / 2;
  const c = 2 * Math.PI * r;
  const col = scoreColor(score);
  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={track} strokeWidth="10" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={col.stroke} strokeWidth="10" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - Math.min(score, 100) / 100)} style={{ transition: "stroke-dashoffset 1.2s cubic-bezier(.2,.7,.2,1)" }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`${size < 100 ? "text-base" : size > 160 ? "text-5xl" : "text-2xl"} font-bold tracking-[-0.04em] tabular-nums ${light ? "text-surface" : col.text}`}>{score}%</span>
        <span className={`${size < 100 ? "text-[10px]" : "text-[11px]"} ${light ? "text-surface/60" : "text-slate-500"}`}>{label}</span>
      </div>
    </div>
  );
}

export function Stat({ label, value, hint, icon: Icon }) {
  return (
    <Card className="p-4">
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium text-slate-500">{label}</p>
        {Icon && <Icon className="h-4 w-4 text-slate-400" />}
      </div>
      <p className="mt-1 text-3xl font-bold tracking-[-0.04em] tabular-nums text-ink">{value}</p>
      {hint && <p className="text-xs text-slate-500">{hint}</p>}
    </Card>
  );
}

export function Drawer({ onClose, children, width = "max-w-2xl" }) {
  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-ink/40 backdrop-blur-[2px]" onClick={onClose}>
      <div className={`h-full w-full ${width} overflow-y-auto rounded-l-[2rem] bg-surface p-7 shadow-2xl animate-[drawer_.4s_cubic-bezier(.2,.7,.2,1)]`} onClick={(e) => e.stopPropagation()}>
        <button onClick={onClose} className="float-right rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700" aria-label="Close">
          <X className="h-5 w-5" />
        </button>
        {children}
      </div>
    </div>
  );
}

export function Modal({ onClose, children }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4" onClick={onClose}>
      <div className="w-full max-w-md rounded-3xl bg-surface p-7 shadow-2xl animate-rise" onClick={(e) => e.stopPropagation()}>
        {children}
      </div>
    </div>
  );
}

export const STATUS_STYLE = {
  good: { dot: "bg-emerald-500", text: "text-emerald-700", label: "Good" },
  warn: { dot: "bg-amber-500", text: "text-amber-700", label: "Improve" },
  bad: { dot: "bg-rose-500", text: "text-rose-700", label: "Fix" },
};
