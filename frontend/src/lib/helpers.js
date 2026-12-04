// Small pure helpers used by pages (kept here so they can be unit-tested).

// Two letters for a company "logo": first letters of the first two words.
export function companyInitials(name = "") {
  const words = name.replace(/[^\p{L}\p{N} ]/gu, " ").trim().split(/\s+/).filter(Boolean);
  return (words.length > 1 ? words[0][0] + words[1][0] : (words[0] || "?").slice(0, 2)).toUpperCase();
}

// Same name -> same colour index.
export function nameHash(name = "") {
  let h = 0;
  for (const c of name) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return h;
}

// Fisher-Yates with a small seeded generator, so a shuffle is stable until the next click.
export function shuffle(list, seed) {
  const out = [...list];
  let x = (seed * 2654435761) % 4294967296 || 1;
  const rand = () => (x = (x * 1664525 + 1013904223) % 4294967296) / 4294967296;
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

// "2026-11-30" -> "20261201": the next day, in plain date arithmetic (no time zones,
// so it is right in India too, where local midnight is the previous day in UTC).
export function nextDay(iso) {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + 1);
  return d.toISOString().slice(0, 10).replace(/-/g, "");
}

// A study plan as an iCalendar file: one all-day event per week.
export function planToIcs(plan, roleName, now = new Date()) {
  const stamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
  const esc = (t) => t.replace(/([,;\\])/g, "\\$1").replace(/\n/g, "\\n");
  const events = plan.weeks.map((w) => {
    const desc = w.items.map((i) => `${i.skill} (${i.hours} h${i.parts > 1 ? `, part ${i.part} of ${i.parts}` : ""})\n- ${i.tasks.join("\n- ")}`).join("\n\n");
    return ["BEGIN:VEVENT", `UID:careerai-${plan.family}-w${w.week}-${w.starts}@careerai.local`, `DTSTAMP:${stamp}`,
      `DTSTART;VALUE=DATE:${w.starts.replace(/-/g, "")}`, `DTEND;VALUE=DATE:${nextDay(w.starts)}`,
      `SUMMARY:${esc(`CareerAI week ${w.week}: ${[...new Set(w.items.map((i) => i.skill))].join(", ")}`)}`,
      `DESCRIPTION:${esc(`${roleName} study plan, ${w.hours} hours this week.\n\n${desc}`)}`, "END:VEVENT"].join("\r\n");
  });
  return ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CareerAI//Study plan//EN", "CALSCALE:GREGORIAN", ...events, "END:VCALENDAR"].join("\r\n");
}
