// "Save" button for a job: adds it to the application tracker.
import { useState } from "react";
import { Bookmark, BookmarkCheck, Loader2 } from "lucide-react";
import { go, useApp } from "./store.jsx";

const LABEL = { saved: "Saved", applied: "Applied", interview: "Interview", offer: "Offer", rejected: "Closed" };

export default function SaveJob({ jobId, size = "sm" }) {
  const { user, applied, trackJob, openAuth } = useApp();
  const [busy, setBusy] = useState(false);
  const status = applied[jobId];
  async function click() {
    if (!user) return openAuth();
    setBusy(true);
    try {
      if (status) go("applications");
      else await trackJob(jobId, "saved");
    } finally {
      setBusy(false);
    }
  }
  const pad = size === "sm" ? "px-3.5 py-1.5 text-xs" : "px-5 py-2.5 text-sm";
  return (
    <button onClick={click} disabled={busy} title={status ? "Open your applications" : "Save to your applications"}
      className={`inline-flex items-center gap-1.5 rounded-full font-bold transition ${pad} ${
        status ? "bg-accent-l text-accent-d" : "ring-1 ring-inset ring-ink/15 hover:ring-accent"}`}>
      {busy ? <Loader2 className="size-3.5 animate-spin" /> : status ? <BookmarkCheck className="size-3.5" /> : <Bookmark className="size-3.5" />}
      {status ? LABEL[status] : "Save"}
    </button>
  );
}
