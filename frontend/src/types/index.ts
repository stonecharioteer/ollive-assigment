export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  token_usage?: number
  latency_ms?: number
  model?: string
  provider?: string
  status?: string
  created_at: string
}

export interface Conversation {
  id: string
  title: string
  model: string
  provider: string
  status: string
  message_count: number
  created_at: string
  updated_at: string
  messages?: Message[]
}

export interface ProviderSetting {
  id: string
  provider: string
  base_url: string | null
  default_model: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface SettingsResponse {
  providers: ProviderSetting[]
  active_provider: string | null
}

export interface ChatRequest {
  conversation_id?: string
  message: string
  model?: string
  provider?: string
}

export interface ChatResponse {
  conversation_id: string
  message_id: string
  status: string
}

export interface Metrics {
  period: string
  total_requests: number
  total_tokens: number
  avg_latency_ms: number
  p95_latency_ms: number
  p99_latency_ms: number
  error_rate: number
  cancelled_rate: number
  requests_per_minute: number
  tokens_per_minute: number
}

export interface LatencyDataPoint {
  timestamp: string
  avg_latency_ms: number
  p95_latency_ms: number
  request_count: number
}

export interface ErrorBreakdown {
  error_type: string
  count: number
  percentage: number
}

export interface ProviderComparison {
  provider: string
  model: string
  request_count: number
  avg_latency_ms: number
  avg_tokens_per_request: number
  error_rate: number
}
