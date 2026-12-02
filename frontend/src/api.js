// Small helpers around the FastAPI backend. Errors carry the backend's message.

async function request(path, options = {}) {
  const res = await fetch(path, options);
  let body = null;
  try {
    body = await res.json();
  } catch {
    // no JSON body
  }
  if (!res.ok) {
    const detail = body && body.detail;
    const msg = typeof detail === "string" ? detail : `Request failed (${res.status})`;
    throw new Error(msg);
  }
  return body;
}

const qs = (params) =>
  new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")).toString();

export const api = {
  health: () => request("/api/health"),
  families: () => request("/api/families"),
  uploadResume: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/resumes", { method: "POST", body: form });
  },
  resume: (id) => request(`/api/resumes/${id}`),
  recommendations: (id, params) => request(`/api/resumes/${id}/recommendations?${qs(params)}`),
  roadmap: (id, family, maxSteps = 8) => request(`/api/resumes/${id}/roadmap?${qs({ family, max_steps: maxSteps })}`),
  job: (id) => request(`/api/jobs/${id}`),
  market: (family) => request(`/api/market?${qs({ family, top: 20 })}`),
};

// The current resume is remembered in the browser so a refresh keeps it.
const KEY = "careerai.resume";
export function loadSavedResume() {
  try {
    return JSON.parse(localStorage.getItem(KEY));
  } catch {
    return null;
  }
}
export function saveResume(r) {
  try {
    if (r) localStorage.setItem(KEY, JSON.stringify(r));
    else localStorage.removeItem(KEY);
  } catch {
    // storage blocked: the app still works for this visit
  }
}
