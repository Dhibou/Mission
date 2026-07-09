const BASE_URL = "http://127.0.0.1:8000";

function buildQuery(params) {
  const q = new URLSearchParams();
  for (const [key, value] of Object.entries(params || {})) {
    if (value === undefined || value === null || value === "") continue;
    if (Array.isArray(value)) {
      value.forEach((v) => q.append(key, v));
    } else {
      q.append(key, value);
    }
  }
  const s = q.toString();
  return s ? `?${s}` : "";
}

async function get(path, params) {
  const res = await fetch(`${BASE_URL}${path}${buildQuery(params)}`);
  if (!res.ok) throw new Error(`GET ${path} failed: ${res.status}`);
  return res.json();
}

async function post(path, body) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`POST ${path} failed: ${res.status}`);
  return res.json();
}

export const api = {
  health: () => get("/health"),
  departments: () => get("/meta/departments"),
  ageRange: () => get("/meta/age-range"),
  attritionRate: (filters) => get("/bi/attrition-rate", filters),
  byDepartment: (filters) => get("/bi/by-department", filters),
  byOvertime: (filters) => get("/bi/by-overtime", filters),
  byIncome: (filters) => get("/bi/by-income", filters),
  byJobSatisfaction: (filters) => get("/bi/by-job-satisfaction", filters),
  byDistance: (filters) => get("/bi/by-distance", filters),
  correlation: (filters) => get("/bi/correlation", filters),
  metrics: () => get("/metrics"),
  predict: (payload) => post("/predict", payload),
  predictCompare: (payload) => post("/predict/compare", payload),
  predictWhatIf: (payload, field) => post("/predict/whatif", { ...payload, field }),
  riskLeaderboard: (topN) => get("/predict/risk-leaderboard", { top_n: topN }),
  predictShap: (payload) => post("/predict/shap", payload),
  shapGlobalImportance: () => get("/predict/shap/global"),
};
