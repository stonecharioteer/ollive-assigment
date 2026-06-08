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

/**
 * Fetches the current application settings.
 */
export function getSettings() {
  return fetchApi('/api/settings')
}

/**
 * Saves a provider configuration to the server.
 * @param config - The provider configuration to save.
 */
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

/**
 * Deletes a provider configuration by name.
 * @param provider - The provider to delete.
 */
export function deleteProvider(provider: string) {
  return fetchApi(`/api/settings/${provider}`, {
    method: 'DELETE',
  })
}

/**
 * Fetches a paginated list of conversations.
 * @param limit - Maximum number of conversations to fetch.
 * @param offset - Number of conversations to skip.
 */
export function getConversations(limit = 20, offset = 0) {
  return fetchApi(`/api/conversations?limit=${limit}&offset=${offset}`)
}

/**
 * Fetches a single conversation by ID.
 * @param id - The conversation ID.
 */
export function getConversation(id: string) {
  return fetchApi(`/api/conversations/${id}`)
}

/**
 * Deletes a conversation by ID.
 * @param id - The conversation ID to delete.
 */
export function deleteConversation(id: string) {
  return fetchApi(`/api/conversations/${id}`, {
    method: 'DELETE',
  })
}

/**
 * Resumes a previously paused conversation.
 * @param id - The conversation ID to resume.
 */
export function resumeConversation(id: string) {
  return fetchApi(`/api/conversations/${id}/resume`, {
    method: 'POST',
  })
}

/**
 * Sends a chat message to the server.
 * @param data - The chat message data.
 */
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

/**
 * Cancels the active stream for a conversation.
 * @param conversationId - The conversation ID whose stream should be cancelled.
 */
export function cancelStream(conversationId: string) {
  return fetchApi(`/api/chat/${conversationId}/cancel`, {
    method: 'DELETE',
  })
}

/**
 * Fetches dashboard metrics for a given period.
 * @param period - The time period for metrics (e.g., '24h').
 */
export function getMetrics(period = '24h') {
  return fetchApi(`/api/dashboard/metrics?period=${period}`)
}

/**
 * Fetches latency data for a given period.
 * @param period - The time period for latency data (e.g., '24h').
 */
export function getLatency(period = '24h') {
  return fetchApi(`/api/dashboard/latency?period=${period}`)
}

/**
 * Fetches error breakdown data for a given period.
 * @param period - The time period for error data (e.g., '24h').
 */
export function getErrors(period = '24h') {
  return fetchApi(`/api/dashboard/errors?period=${period}`)
}

/**
 * Fetches provider comparison statistics for a given period.
 * @param period - The time period for comparison data (e.g., '24h').
 */
export function getProviderComparison(period = '24h') {
  return fetchApi(`/api/dashboard/providers?period=${period}`)
}

/**
 * Creates an EventSource to stream chat tokens for a conversation.
 * @param conversationId - The conversation ID to stream.
 * @returns An EventSource connected to the chat stream endpoint.
 */
export function createEventSource(conversationId: string): EventSource {
  return new EventSource(`${API_URL}/api/chat/${conversationId}/stream`)
}
