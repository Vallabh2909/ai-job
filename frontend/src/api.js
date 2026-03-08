/**
 * API client for the FastAPI backend.
 */
const API_BASE = 'http://localhost:8000/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || 'Request failed');
  }

  return res.json();
}

// ── Stats ──────────────────────────────────────────────────────────────────
export const getStats = () => request('/stats');

// ── Sessions ───────────────────────────────────────────────────────────────
export const getSessions = () => request('/sessions');
export const getSession = (id) => request(`/sessions/${id}`);
export const deleteSession = (id) => request(`/sessions/${id}`, { method: 'DELETE' });
export const startSearch = (data) =>
  request('/search', { method: 'POST', body: JSON.stringify(data) });

// ── Jobs ───────────────────────────────────────────────────────────────────
export const getJobs = (params = {}) => {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') qs.append(k, v);
  });
  return request(`/jobs?${qs.toString()}`);
};

export const getJob = (id) => request(`/jobs/${id}`);
export const updateJob = (id, data) =>
  request(`/jobs/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
export const deleteJob = (id) => request(`/jobs/${id}`, { method: 'DELETE' });

// ── Import ─────────────────────────────────────────────────────────────────
export const importJobs = (data) =>
  request('/import', { method: 'POST', body: JSON.stringify(data) });
