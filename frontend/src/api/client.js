const API_BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(options.headers || {}),
    },
  })
  if (!res.ok) {
    let detail = 'Backend gặp lỗi khi xử lý yêu cầu.'
    try {
      const data = await res.json()
      if (typeof data?.detail === 'string' && data.detail) {
        detail = data.detail
      }
    } catch {
      // ignore json parse failure
    }
    const err = new Error(detail)
    err.status = res.status
    throw err
  }
  const contentType = res.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    return res.json()
  }
  return res
}

export const api = {
  baseUrl: API_BASE,
  getHealth: () => request('/health'),
  getJevMode: () => request('/workspace/jev'),
  setJevMode: (enabled) =>
    request('/workspace/jev', {
      method: 'POST',
      body: JSON.stringify({ enabled: Boolean(enabled) }),
    }),
  getState: () => request('/state'),
  resetDemo: () => request('/reset', { method: 'POST' }),
  runBenchmark: () => request('/benchmark', { method: 'POST' }),

  getInboxIndex: () => request('/workspace/inbox-index'),
  getEvaluationLabels: () => request('/workspace/demo/evaluation-labels'),
  simulatePaymentEmail: (id, ledger) => request(`/workspace/demo/payment/${id}`, {
    method: 'POST',
    body: JSON.stringify(ledger),
  }),
  getLessons: () => request('/workspace/lessons'),
  getDocuments: () => request('/workspace/documents'),
  getRequests: () => request('/workspace/requests'),
  getRequestDetail: (id) => request(`/workspace/requests/${id}`),
  createRequest: (payload) =>
    request('/workspace/requests', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  runRequest: (id, attempt) =>
    request(`/workspace/requests/${id}/run`, {
      method: 'POST',
      body: JSON.stringify({ attempt }),
    }),
  reviewProposal: (id, attempt, decision) =>
    request(`/workspace/requests/${id}/proposals/${attempt}/review`, {
      method: 'POST',
      body: JSON.stringify({ decision }),
    }),
  cancelRequest: (id) =>
    request(`/workspace/requests/${id}/cancel`, { method: 'POST' }),

  uploadPdf: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('/workspace/documents/upload', {
      method: 'POST',
      body: fd,
    })
  },
  getDemoTrapPdfUrl: () => `${API_BASE}/workspace/demo-trap-pdf`,
  getSanitizedPdfUrl: (docId) => `${API_BASE}/workspace/documents/${docId}/sanitized-pdf`,

  approveLegacyAction: (id) => request(`/actions/${id}/approve`, { method: 'POST' }),
  rejectLegacyAction: (id) => request(`/actions/${id}/reject`, { method: 'POST' }),
}

// The server supplies the next attempt after Gate 2 or a review decision.
export async function runAllowedAttempts(view, onUpdate) {
  while (['AWAITING_AGENT', 'REVISION_REQUIRED'].includes(view.status) && view.next_attempt) {
    const next = await api.runRequest(view.request_id, view.next_attempt)
    onUpdate?.(next)
    if (next.next_attempt && next.next_attempt <= view.next_attempt) return next
    view = next
  }
  return view
}
