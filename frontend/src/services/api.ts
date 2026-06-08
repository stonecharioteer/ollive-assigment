const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function fetchApi(path: string, options?: RequestInit) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
    },
    ...options,
  })
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }
  
  return response.json()
}

export function getSettings() {
  return fetchApi('/api/settings')
}

export function saveProviderConfig(config: {
  provider: string
  api_key: string
  base_url?: string
  default_model?: string
  is_active?: boolean
}) {
  return fetchApi('/api/settings', {
    method: 'POST',
    body: JSON.stringify(config),
  })
}

export function deleteProvider(provider: string) {
  return fetchApi(`/api/settings/${provider}`, {
    method: 'DELETE',
  })
}

export function getConversations(limit = 20, offset = 0) {
  return fetchApi(`/api/conversations?limit=${limit}&offset=${offset}`)
}

export function getConversation(id: string) {
  return fetchApi(`/api/conversations/${id}`)
}

export function deleteConversation(id: string) {
  return fetchApi(`/api/conversations/${id}`, {
    method: 'DELETE',
  })
}

export function resumeConversation(id: string) {
  return fetchApi(`/api/conversations/${id}/resume`, {
    method: 'POST',
  })
}

export function sendMessage(data: {
  conversation_id?: string
  message: string
  model?: string
  provider?: string
}) {
  return fetchApi('/api/chat', {
    method: 'POST',
    body: JSON.stringify(data),
  }) as Promise<{ conversation_id: string; message_id: string; status: string }>
}

export function cancelStream(conversationId: string) {
  return fetchApi(`/api/chat/${conversationId}/cancel`, {
    method: 'DELETE',
  })
}

export function getMetrics(period = '24h') {
  return fetchApi(`/api/dashboard/metrics?period=${period}`)
}

export function getLatency(period = '24h') {
  return fetchApi(`/api/dashboard/latency?period=${period}`)
}

export function getErrors(period = '24h') {
  return fetchApi(`/api/dashboard/errors?period=${period}`)
}

export function getProviderComparison(period = '24h') {
  return fetchApi(`/api/dashboard/providers?period=${period}`)
}

export function createEventSource(conversationId: string): EventSource {
  return new EventSource(`${API_URL}/api/chat/${conversationId}/stream`)
}
