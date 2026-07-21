const BASE = ''  // dev server proxies /api to the backend; set VITE_API_BASE for production

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(`API ${res.status}: ${text || res.statusText}`)
  }
  return res.json()
}

export const api = {
  // Dashboard
  overview: () => request('/api/dashboard/overview'),
  allNonConformances: () => request('/api/dashboard/non-conformances'),

  // Spec & Quality Compliance Agent
  specClauses: () => request('/api/spec-compliance/spec-clauses'),
  procurementItems: () => request('/api/spec-compliance/items'),
  createProcurementItem: (payload) => request('/api/spec-compliance/items', { method: 'POST', body: JSON.stringify(payload) }),
  evaluateItem: (id) => request(`/api/spec-compliance/items/${id}/evaluate`, { method: 'POST' }),
  complianceSummary: () => request('/api/spec-compliance/summary'),
  complianceNonConformances: () => request('/api/spec-compliance/non-conformances'),

  // Predictive Schedule Risk Engine
  scheduleAnalysis: () => request('/api/schedule-risk/analysis'),
  scheduleSummary: () => request('/api/schedule-risk/summary'),
  scheduleBriefing: () => request('/api/schedule-risk/briefing'),

  // Supply Chain Visibility & Risk Agent
  shipments: () => request('/api/supply-chain/shipments'),
  supplyChainAlerts: () => request('/api/supply-chain/alerts'),
  supplyChainSummary: () => request('/api/supply-chain/summary'),
  shipmentAlternatives: (id) => request(`/api/supply-chain/shipments/${id}/alternatives`),

  // Commissioning Quality Assurance Copilot
  commissioningSystems: () => request('/api/commissioning/systems'),
  commissioningSequence: (system) => request(`/api/commissioning/systems/${encodeURIComponent(system)}/sequence`),
  commissioningCoverage: () => request('/api/commissioning/coverage'),
  commissioningReport: (system) => request(`/api/commissioning/systems/${encodeURIComponent(system)}/report`),
  recordTestResult: (testId, payload) => request(`/api/commissioning/tests/${testId}/record-result`, { method: 'POST', body: JSON.stringify(payload) }),

  // Project Knowledge & RFI Intelligence Agent
  askRfi: (payload) => request('/api/rfi/ask', { method: 'POST', body: JSON.stringify(payload) }),
  submitRfi: (payload) => request('/api/rfi/submit', { method: 'POST', body: JSON.stringify(payload) }),
  listRfis: () => request('/api/rfi/list'),
}
