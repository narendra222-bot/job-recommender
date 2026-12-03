import { useEffect, useState } from "react";
import { api } from "./api.js";

let familiesCache = null;

// Role families with job counts (cached for the session).
export function useFamilies() {
  const [families, setFamilies] = useState(familiesCache || []);
  useEffect(() => {
    if (familiesCache) return;
    api.families().then((f) => {
      familiesCache = f;
      setFamilies(f);
    }).catch(() => {});
  }, []);
  return families;
}

export const familyName = (families, id) => families.find((f) => f.id === id)?.name || id;

// Total jobs in the data (sum over role families), formatted, e.g. "11,116".
export function useJobCount() {
  const families = useFamilies();
  const n = families.reduce((a, f) => a + f.jobs, 0);
  return n ? n.toLocaleString("en-US") : "";
}
