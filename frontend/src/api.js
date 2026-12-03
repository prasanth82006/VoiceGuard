const API_BASE = import.meta.env.VITE_API_BASE || '';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  getHealth: () => request('/api/v1/health'),
  getSummary: () => request('/api/v1/analytics/summary'),
  getAudits: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    const query = qs.toString();
    return request(`/api/v1/audits${query ? `?${query}` : ''}`);
  },
  getAuditDetail: (callId) => request(`/api/v1/audits/${encodeURIComponent(callId)}`),
  getCallDetail: (callId) => request(`/api/v1/calls/${encodeURIComponent(callId)}`),
  getPolicies: (includeHistory = false) =>
    request(`/api/v1/policies?include_history=${includeHistory}`),
  createPolicy: (payload) =>
    request('/api/v1/policies', { method: 'POST', body: JSON.stringify(payload) }),
  updatePolicy: (policyId, payload) =>
    request(`/api/v1/policies/${encodeURIComponent(policyId)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
};
