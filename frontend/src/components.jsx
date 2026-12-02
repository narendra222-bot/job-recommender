import { AlertCircle, Loader2 } from "lucide-react";

export function Card({ className = "", children }) {
  return <div className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>{children}</div>;
}

const CHIP = {
  have: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  missing: "bg-rose-50 text-rose-700 ring-rose-200",
  neutral: "bg-slate-100 text-slate-700 ring-slate-200",
  soft: "bg-amber-50 text-amber-800 ring-amber-200",
};

export function Chip({ kind = "neutral", children, title }) {
  return (
    <span title={title} className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${CHIP[kind]}`}>
      {kind === "have" && "✓"}
      {kind === "missing" && "✕"}
      {children}
    </span>
  );
}

export function Badge({ children, className = "" }) {
  return <span className={`rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600 ${className}`}>{children}</span>;
}

export function Spinner({ label = "Loading..." }) {
  return (
    <div className="flex items-center gap-2 py-8 text-sm text-slate-500">
      <Loader2 className="h-4 w-4 animate-spin" /> {label}
    </div>
  );
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return (
    <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" /> <span>{String(error.message || error)}</span>
    </div>
  );
}

export function Empty({ title, text, action }) {
  return (
    <Card className="py-12 text-center">
      <p className="font-semibold text-slate-700">{title}</p>
      {text && <p className="mt-1 text-sm text-slate-500">{text}</p>}
      {action && <div className="mt-4">{action}</div>}
    </Card>
  );
}

export function Button({ variant = "primary", className = "", ...props }) {
  const styles = {
    primary: "bg-brand-600 text-white hover:bg-brand-700 disabled:bg-slate-300",
    ghost: "bg-white text-slate-700 ring-1 ring-inset ring-slate-300 hover:bg-slate-50",
  };
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${styles[variant]} ${className}`}
      {...props}
    />
  );
}

// Share as a small bar, e.g. "asked in 54% of jobs".
export function ShareBar({ value }) {
  const pct = Math.round((value || 0) * 100);
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-24 overflow-hidden rounded-full bg-slate-100">
        <div className="h-full rounded-full bg-brand-500" style={{ width: `${Math.min(pct, 100)}%` }} />
      </div>
      <span className="w-9 text-xs tabular-nums text-slate-500">{pct}%</span>
    </div>
  );
}

export const LEVEL_STYLE = {
  entry: "bg-emerald-50 text-emerald-700",
  mid: "bg-sky-50 text-sky-700",
  senior: "bg-violet-50 text-violet-700",
};
