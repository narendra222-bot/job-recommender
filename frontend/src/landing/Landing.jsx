// Public home page in the Nova style. Role counts, top skills and link
// numbers come live from the API; the hero cards, what-if demo and sample
// matches use a saved result for one sample resume (sample.json).
import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useApp } from "../store.jsx";
import sample from "./sample.json";
import { Faq, Footer, Team } from "./About.jsx";
import { Hero, Nav } from "./Hero.jsx";
import { BeforeAfter, Matches, WhatIf } from "./Proof.jsx";
import { Features, Steps } from "./ScrollRing.jsx";
import { Pictures, Roles } from "./Showcase.jsx";

export default function Landing() {
  const { user } = useApp();
  // Live numbers from the API; the saved sample is the fallback.
  const [roles, setRoles] = useState(sample.families);
  const [links, setLinks] = useState(sample.stats.links_ok);
  useEffect(() => {
    window.scrollTo(0, 0);
    api.families().then(async (fams) => {
      const withTop = await Promise.all(fams.map((f) => api.market(f.id).then((m) => ({
        ...f, top: m.skills.filter((s) => s.type !== "soft").slice(0, 3).map((s) => ({ skill: s.skill, pct: Math.round(s.share * 100) })),
      })).catch(() => ({ ...f, top: [] }))));
      setRoles(withTop);
    }).catch(() => {});
    fetch("/api/catalogue/stats").then((r) => r.json()).then((s) => s.verified_links && setLinks(s.verified_links)).catch(() => {});
  }, []);
  const stats = { jobs: roles.reduce((a, f) => a + f.jobs, 0), roles: roles.length, links };
  return (
    <div className="bg-surface">
      <Nav user={user} />
      <Hero stats={stats} />
      <Steps />
      <Pictures />
      <Roles roles={roles} />
      <Features />
      <WhatIf />
      <Matches />
      <BeforeAfter />
      <Team />
      <Faq />
      <Footer />
    </div>
  );
}
