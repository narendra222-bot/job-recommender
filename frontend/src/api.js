// Calls to the FastAPI backend. Errors carry the backend's message.
// The login token (if any) is sent as "Authorization: Bearer ...".

const TOKEN_KEY = "careerai.token";

function store(key, value) {
  try {
    if (value === null || value === undefined) localStorage.removeItem(key);
    else localStorage.setItem(key, typeof value === "string" ? value : JSON.stringify(value));
  } catch {
    // storage blocked: the app still works for this visit
  }
}

function read(key, json = true) {
  try {
    const v = localStorage.getItem(key);
    return v && json ? JSON.parse(v) : v;
  } catch {
    return null;
  }
}

export const saved = {
  token: () => read(TOKEN_KEY, false),
  setToken: (t) => store(TOKEN_KEY, t),
  resume: () => read("careerai.resume"),
  setResume: (r) => store("careerai.resume", r),
  grader: () => read("careerai.grader", false) || "",
  setGrader: (g) => store("careerai.grader", g || null),
  teamKey: () => read("careerai.teamKey", false) || "",
  setTeamKey: (k) => store("careerai.teamKey", k || null),
};

async function request(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = saved.token();
  if (token) headers.Authorization = `Bearer ${token}`;
  // A resume uploaded without an account opens only with its secret key.
  const key = saved.resume()?.access_key;
  if (key) headers["X-Resume-Key"] = key;
  // Team password for the evaluation tools (only sent once a grader entered it).
  const team = saved.teamKey();
  if (team) headers["X-Team-Key"] = team;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const res = await fetch(path, { method, headers, body: payload });
  let data = null;
  try {
    data = await res.json();
  } catch {
    // no JSON body
  }
  if (!res.ok) {
    const detail = data && data.detail;
    const msg = typeof detail === "string" ? detail : Array.isArray(detail) ? detail[0]?.msg : `Request failed (${res.status})`;
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }
  return data;
}

const qs = (params) =>
  new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")).toString();

export const api = {
  families: () => request("/api/families"),
  uploadResume: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/resumes", { method: "POST", form });
  },
  resume: (id) => request(`/api/resumes/${id}`),
  recommendations: (id, params) => request(`/api/resumes/${id}/recommendations?${qs(params)}`),
  roadmap: (id, family, maxSteps = 8) => request(`/api/resumes/${id}/roadmap?${qs({ family, max_steps: maxSteps })}`),
  readiness: (id) => request(`/api/resumes/${id}/readiness`),
  interview: (id, family) => request(`/api/resumes/${id}/interview?${qs({ family })}`),
  plan: (id, family, hours) => request(`/api/resumes/${id}/plan?${qs({ family, hours })}`),
  whatIf: (id, family, skills) => request(`/api/resumes/${id}/whatif?${qs({ family, skills, top: 8 })}`),
  match: (id, jobId) => request(`/api/resumes/${id}/match/${jobId}`),
  explain: (id, jobId) => request(`/api/resumes/${id}/explain/${jobId}`),
  job: (id) => request(`/api/jobs/${id}`),
  trends: (family) => request(`/api/market/trends?${qs({ family })}`),
  market: (family) => request(`/api/market?${qs({ family, top: 20 })}`),
  feedback: (id, grader) => request(`/api/resumes/${id}/feedback?${qs({ grader })}`),
  sendFeedback: (body) => request("/api/feedback", { method: "POST", body }),
  register: (body) => request("/api/auth/register", { method: "POST", body }),
  login: (body) => request("/api/auth/login", { method: "POST", body }),
  me: () => request("/api/auth/me"),
  myResumes: () => request("/api/me/resumes"),
  claim: (id) => request(`/api/me/resumes/${id}/claim`, { method: "POST" }),
  progress: () => request("/api/me/progress"),
  setProgress: (skill, done, family) => request("/api/me/progress", { method: "PUT", body: { skill, done, family } }),
  timeline: (family) => request(`/api/me/timeline?${qs({ family })}`),
  evalProfiles: (grader) => request(`/api/eval/profiles?${qs({ grader })}`),
  addEvalProfile: (id) => request(`/api/eval/profiles/${id}`, { method: "POST" }),
  removeEvalProfile: (id) => request(`/api/eval/profiles/${id}`, { method: "DELETE" }),
  evalPool: (id, grader) => request(`/api/eval/profiles/${id}/pool?${qs({ grader })}`),
  evalSkills: (id, annotator) => request(`/api/eval/profiles/${id}/skills?${qs({ annotator })}`),
  setSkillLabel: (body) => request("/api/eval/skill-labels", { method: "PUT", body }),
  checkTeam: (key) => fetch("/api/eval/check", { headers: key ? { "X-Team-Key": key } : {} }).then((r) => r.ok),
  searchSkills: (q) => request(`/api/skills/search?${qs({ q })}`),
  applications: () => request("/api/me/applications"),
  saveApplication: (jobId, body) => request(`/api/me/applications/${jobId}`, { method: "PUT", body }),
  removeApplication: (jobId) => request(`/api/me/applications/${jobId}`, { method: "DELETE" }),
  deleteResume: (id) => request(`/api/resumes/${id}`, { method: "DELETE" }),
  deleteAccount: (password) => request("/api/auth/me", { method: "DELETE", body: { password } }),
};
