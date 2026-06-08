# Ollive Assignment - Technical Specification

## 1. Architecture Overview

### 1.1 System Components

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Browser (User)                               │
└──────────────┬──────────────────────────────────────────────────────┘
               │
               │ HTTP/SSE
               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        Frontend (React + TS)                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐ │
│  │ Chat UI      │  │ Settings     │  │ Dashboards             │ │
│  │ - Stream     │  │ - API Key    │  │ - Latency              │ │
│  │ - Cancel     │  │ - Provider   │  │ - Throughput           │ │
│  │ - History    │  │              │  │ - Errors               │ │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘ │
└──────────────┬──────────────────────────────────────────────────────┘
               │ REST API / SSE
               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     Backend (FastAPI + Python)                       │
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐ │
│  │ Chat API     │  │ Settings API │  │ Ingestion API          │ │
│  │ /api/chat    │  │ /api/settings│  │ /api/ingest            │ │
│  │ /api/chat/{id│  │              │  │                        │ │
│  │ }/stream     │  │              │  │                        │ │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘ │
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐ │
│  │ LLM SDK      │  │ Event Bus    │  │ Dashboard API          │ │
│  │ - Wrapper    │  │ - Publisher  │  │ /api/dashboard         │ │
│  │ - Metadata   │  │ - Redis      │  │                        │ │
│  │ - Adapters   │  │   Pub/Sub    │  │                        │ │
│  │ - Providers  │  │              │  │                        │ │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘ │
│                                                                      │
│  ┌──────────────┐                                                    │
│  │ Conversation │  ┌──────────────┐  ┌──────────────────────────┐   │
│  │ API          │  │ Health Check │  │ Background Tasks       │   │
│  │ /api/convs   │  │ /health      │  │ (async DB writes)      │   │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
               │
               │ Redis Pub/Sub
               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     Ingestion Worker (Python)                         │
│  - Subscribes to Redis channels                                      │
│  - Validates/parses payloads                                       │
│  - Extracts metadata                                                 │
│  - Stores in PostgreSQL                                              │
└─────────────────────────────────────────────────────────────────────┘
               │
               │ SQL
               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      PostgreSQL 16                                   │
│  - conversations                                                     │
│  - messages                                                          │
│  - inference_logs                                                    │
│  - provider_settings                                                 │
└─────────────────────────────────────────────────────────────────────┘
```

### 1.2 Technology Stack

| Layer | Technology | Justification |
|-------|-----------|---------------|
| Frontend | React 18 + TypeScript + Vite | Modern, typed, fast dev server |
| Styling | Tailwind CSS | Utility-first, rapid UI development |
| HTTP Client | Native fetch + SSE EventSource | No extra deps, native streaming support |
| Backend | FastAPI + Python 3.11 | Async-native, automatic OpenAPI docs, SSE support |
| Database | PostgreSQL 16 + asyncpg | ACID transactions, JSONB for metadata, async driver |
| ORM | SQLAlchemy 2.0 + Alembic | Mature, async support, migrations |
| Cache/Events | Redis 7 | Pub/Sub for event-driven ingestion, lightweight |
| LLM Integration | Provider Adapter Layer (OpenRouter + direct providers) | Normalized interface for multi-provider support, streaming, and provider-specific metadata |
| Container | Docker + Docker Compose | One-command setup, reproducible environments |

### 1.3 Event Flow

```
User sends message
    │
    ▼
Frontend POST /api/chat
    │
    ▼
Backend creates conversation (if new)
    │
    ▼
Backend calls LLM SDK
    │
    ├── SDK wraps OpenRouter HTTP call
    ├── Captures: model, provider, start_time
    ├── Streams tokens back to backend
    └── On completion: captures latency, tokens, status
    │
    ▼
Backend publishes event to Redis
    │
    ├── Event type: "inference.completed"
    ├── Payload: metadata + message content
    └── Non-blocking, async
    │
    ▼
Backend streams tokens to frontend via SSE
    │
    ▼
Ingestion Worker (subscribed to Redis)
    │
    ├── Receives event from Redis channel
    ├── Validates schema
    ├── Extracts/enriches metadata
    ├── PII redaction (regex-based)
    └── Persists to PostgreSQL
    │
    ▼
User sees streaming response
```

### 1.4 Deployment Model

All services run via Docker Compose:
- `docker-compose up` starts all 5 services
- Backend hot-reloads on code changes (volume mount)
- Frontend dev server with HMR (volume mount)
- PostgreSQL persists data in named volume
- Redis is stateless (no persistence needed for events)

---

## 2. Database Schema

### 2.1 Entity Relationship Diagram

```
┌─────────────────────┐         ┌─────────────────────┐
│   conversations     │         │     messages        │
├─────────────────────┤         ├─────────────────────┤
│ id (PK, UUID)       │◄────────┤ id (PK, UUID)       │
│ title (str)         │  1:N    │ conversation_id(FK) │
│ model (str)         │         │ role (enum)         │
│ provider (str)      │         │ content (text)      │
│ status (enum)       │         │ token_usage (int)   │
│ created_at          │         │ latency_ms (int)    │
│ updated_at          │         │ model (str)         │
└─────────────────────┘         │ provider (str)      │
                                │ status (enum)     │
                                │ created_at          │
                                └─────────────────────┘
                                         │
                                         │ 1:1 or 1:N
                                         ▼
                                ┌─────────────────────┐
                                │   inference_logs    │
                                ├─────────────────────┤
                                │ id (PK, UUID)       │
                                │ message_id (FK)     │
                                │ conversation_id(FK) │
                                │ provider (str)      │
                                │ model (str)         │
                                │ latency_ms (int)    │
                                │ tokens_input (int)  │
                                │ tokens_output (int)  │
                                │ status (str)        │
                                │ error_message (text)│
                                │ request_preview(text)│
                                │ response_preview(text)│
                                │ metadata (JSONB)    │
                                │ created_at          │
                                └─────────────────────┘

┌─────────────────────┐
│  provider_settings  │
├─────────────────────┤
│ id (PK, UUID)       │
│ provider (str, uniq)│
│ api_key (encrypted) │
│ base_url (str)      │
│ default_model (str) │
│ is_active (bool)    │
│ created_at          │
│ updated_at          │
└─────────────────────┘
```

### 2.2 Table Definitions

#### `conversations`
```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL DEFAULT 'New Conversation',
    model VARCHAR(100) NOT NULL DEFAULT 'openai/gpt-4o-mini',
    provider VARCHAR(50) NOT NULL DEFAULT 'openrouter',
    status VARCHAR(20) NOT NULL DEFAULT 'active' 
        CHECK (status IN ('active', 'cancelled', 'completed', 'error')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Indexes:**
- `idx_conversations_status` on `status` (for filtering active conversations)
- `idx_conversations_created_at` on `created_at DESC` (for listing newest first)

#### `messages`
```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    token_usage INTEGER DEFAULT 0,
    latency_ms INTEGER,
    model VARCHAR(100),
    provider VARCHAR(50),
    status VARCHAR(20) DEFAULT 'complete' 
        CHECK (status IN ('pending', 'streaming', 'complete', 'cancelled', 'error')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Indexes:**
- `idx_messages_conversation_id` on `conversation_id` (for fetching conversation history)
- `idx_messages_created_at` on `created_at` (for ordering)

#### `inference_logs`
```sql
CREATE TABLE inference_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL,
    model VARCHAR(100) NOT NULL,
    latency_ms INTEGER NOT NULL,
    tokens_input INTEGER DEFAULT 0,
    tokens_output INTEGER DEFAULT 0,
    status VARCHAR(20) NOT NULL CHECK (status IN ('success', 'cancelled', 'error')),
    error_message TEXT,
    request_preview TEXT,
    response_preview TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Indexes:**
- `idx_inference_logs_conversation_id` on `conversation_id`
- `idx_inference_logs_created_at` on `created_at` (for time-series queries)
- `idx_inference_logs_status` on `status` (for error rate calculation)
- `idx_inference_logs_provider` on `provider` (for provider comparison)
- `GIN idx_inference_logs_metadata` on `metadata` (for JSONB queries)

#### `provider_settings`
```sql
CREATE TABLE provider_settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider VARCHAR(50) NOT NULL UNIQUE,
    api_key_encrypted TEXT NOT NULL,
    base_url VARCHAR(500),
    default_model VARCHAR(100),
    is_active BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### 2.3 Schema Design Decisions

1. **Separate `messages` and `inference_logs`**: 
   - Messages are user-facing (chat history)
   - Logs are observability-focused (metrics, debugging)
   - Allows logs to be purged independently of chat history
   - Logs can contain raw previews that are redacted differently from chat content

2. **UUID over auto-increment integers**: 
   - No predictable IDs exposed in URLs
   - Distributed-system safe if we ever shard
   - Minor overhead accepted for security

3. **JSONB metadata column in inference_logs**:
   - Flexible schema for provider-specific fields
   - GIN index allows querying nested properties
   - Examples: `{"temperature": 0.7, "top_p": 1.0, "headers": {...}}`

4. **Status enums as VARCHAR with CHECK constraints**:
   - Database-enforced valid values
   - Easier to add new statuses than native ENUM types
   - More portable across PostgreSQL versions

---

## 3. API Specification

### 3.1 Chat Endpoints

#### `POST /api/chat`
Start a new conversation or continue an existing one.

**Request:**
```json
{
  "conversation_id": "uuid-or-null",
  "message": "Hello, how are you?",
  "model": "openai/gpt-4o-mini",
  "provider": "openrouter"
}
```

**Response (201):**
```json
{
  "conversation_id": "uuid",
  "message_id": "uuid",
  "status": "created"
}
```

#### `GET /api/chat/{conversation_id}/stream`
Stream the assistant's response via Server-Sent Events.

**Headers:** `Accept: text/event-stream`

**SSE Events:**
```
event: token
data: {"token": "Hello"}

event: token
data: {"token": " there"}

event: metadata
data: {"model": "openai/gpt-4o-mini", "tokens_input": 10, "tokens_output": 2}

event: done
data: {"message_id": "uuid", "status": "complete"}

event: error
data: {"error": "Provider returned 500", "code": "PROVIDER_ERROR"}
```

#### `DELETE /api/chat/{conversation_id}/cancel`
Cancel an in-progress streaming response.

**Response (200):**
```json
{
  "status": "cancelled",
  "message_id": "uuid",
  "partial_content": "Hello there, I am..."
}
```

### 3.2 Conversation Endpoints

#### `GET /api/conversations`
List all conversations, newest first.

**Query Params:**
- `limit` (int, default 20)
- `offset` (int, default 0)
- `status` (string, optional filter)

**Response (200):**
```json
{
  "conversations": [
    {
      "id": "uuid",
      "title": "Conversation about Python",
      "model": "openai/gpt-4o-mini",
      "provider": "openrouter",
      "status": "active",
      "message_count": 5,
      "created_at": "2024-01-15T10:00:00Z",
      "updated_at": "2024-01-15T10:05:00Z"
    }
  ],
  "total": 42,
  "limit": 20,
  "offset": 0
}
```

#### `GET /api/conversations/{conversation_id}`
Get full conversation with message history.

**Response (200):**
```json
{
  "id": "uuid",
  "title": "Conversation about Python",
  "model": "openai/gpt-4o-mini",
  "provider": "openrouter",
  "status": "active",
  "messages": [
    {
      "id": "uuid",
      "role": "user",
      "content": "Hello",
      "created_at": "2024-01-15T10:00:00Z"
    },
    {
      "id": "uuid",
      "role": "assistant",
      "content": "Hello! How can I help?",
      "token_usage": 15,
      "latency_ms": 1200,
      "created_at": "2024-01-15T10:00:05Z"
    }
  ],
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:05:00Z"
}
```

#### `POST /api/conversations/{conversation_id}/resume`
Resume a previously ended conversation.

**Response (200):**
```json
{
  "id": "uuid",
  "status": "active",
  "message": "Conversation resumed"
}
```

#### `DELETE /api/conversations/{conversation_id}`
Delete a conversation and all associated messages/logs.

**Response (204):** No content

### 3.3 Settings Endpoints

#### `GET /api/settings`
Get current provider settings.

**Response (200):**
```json
{
  "providers": [
    {
      "provider": "openrouter",
      "base_url": "https://openrouter.ai/api/v1",
      "default_model": "openai/gpt-4o-mini",
      "is_active": true,
      "api_key_last_four": "xyz1",
      "created_at": "2024-01-15T10:00:00Z",
      "updated_at": "2024-01-15T10:00:00Z"
    }
  ],
  "active_provider": "openrouter"
}
```

#### `POST /api/settings`
Configure a provider.

**Request:**
```json
{
  "provider": "openrouter",
  "api_key": "sk-or-v1-...",
  "base_url": "https://openrouter.ai/api/v1",
  "default_model": "openai/gpt-4o-mini",
  "is_active": true
}
```

**Validation:** Backend tests the key with a lightweight ping to the provider before saving.

**Response (201):**
```json
{
  "provider": "openrouter",
  "is_active": true,
  "message": "Provider configured and verified successfully"
}
```

#### `DELETE /api/settings/{provider}`
Remove a provider configuration.

**Response (204):** No content

### 3.4 Dashboard Endpoints

#### `GET /api/dashboard/metrics`
Get aggregated metrics.

**Query Params:**
- `period` (string): `1h`, `24h`, `7d`, `30d` (default `24h`)

**Response (200):**
```json
{
  "period": "24h",
  "total_requests": 152,
  "total_tokens": 45200,
  "avg_latency_ms": 1450,
  "p95_latency_ms": 3200,
  "p99_latency_ms": 5100,
  "error_rate": 0.02,
  "cancelled_rate": 0.05,
  "requests_per_minute": 6.3,
  "tokens_per_minute": 1883
}
```

#### `GET /api/dashboard/latency`
Time-series latency data for charting.

**Query Params:**
- `period` (string): `1h`, `24h`, `7d`
- `granularity` (string): `1m`, `5m`, `1h`

**Response (200):**
```json
{
  "data": [
    {
      "timestamp": "2024-01-15T10:00:00Z",
      "avg_latency_ms": 1200,
      "p95_latency_ms": 2800,
      "request_count": 12
    }
  ]
}
```

#### `GET /api/dashboard/errors`
Error breakdown.

**Response (200):**
```json
{
  "total_errors": 5,
  "error_breakdown": [
    {
      "error_type": "PROVIDER_TIMEOUT",
      "count": 3,
      "percentage": 60.0
    },
    {
      "error_type": "RATE_LIMIT",
      "count": 2,
      "percentage": 40.0
    }
  ],
  "errors_over_time": [
    {
      "timestamp": "2024-01-15T10:00:00Z",
      "count": 1
    }
  ]
}
```

#### `GET /api/dashboard/providers`
Provider comparison.

**Response (200):**
```json
{
  "providers": [
    {
      "provider": "openrouter",
      "model": "openai/gpt-4o-mini",
      "request_count": 120,
      "avg_latency_ms": 1400,
      "avg_tokens_per_request": 298,
      "error_rate": 0.017
    }
  ]
}
```

### 3.5 Ingestion Endpoints (Internal)

#### `POST /api/ingest`
Receive logs from the SDK. Primarily used internally, but exposed for flexibility.

**Request:**
```json
{
  "conversation_id": "uuid",
  "message_id": "uuid",
  "provider": "openrouter",
  "model": "openai/gpt-4o-mini",
  "latency_ms": 1450,
  "tokens_input": 15,
  "tokens_output": 42,
  "status": "success",
  "request_preview": "Hello, how are you?",
  "response_preview": "Hello! I'm doing well...",
  "metadata": {
    "temperature": 0.7,
    "stream": true
  }
}
```

**Response (202):**
```json
{
  "status": "accepted",
  "log_id": "uuid"
}
```

#### `GET /api/health`
Health check endpoint.

**Response (200):**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "redis": "connected"
}
```

---

## 4. LLM SDK / Wrapper Design

### 4.1 Provider Interface

```python
class LlmProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        messages: list[dict],
        model: str,
        stream: bool = True,
        **kwargs
    ) -> AsyncIterator[str]:
        """Yield tokens or full response."""
        ...
    
    @abstractmethod
    async def validate_key(self) -> bool:
        """Test if the configured API key works."""
        ...
    
    @property
    @abstractmethod
    def name(self) -> str:
        ...
```

### 4.2 Initial Provider Implementations

The system supports multiple LLM providers through a shared adapter interface. Initial implementations should include **at least two working providers**.

Recommended combinations:
- OpenRouter + OpenAI
- OpenRouter + Anthropic

#### OpenRouter Provider
- Makes async HTTP requests to `https://openrouter.ai/api/v1/chat/completions`
- Supports streaming via `stream=True`
- Parses SSE responses from OpenRouter
- Normalizes metadata: extracts `usage.prompt_tokens`, `usage.completion_tokens`
- Handles OpenRouter-specific headers: `HTTP-Referer`, `X-Title`

#### Direct Provider Implementation (OpenAI or Anthropic)
- Uses the provider's native chat/messages API
- Supports streaming via the provider's native streaming protocol
- Maps provider-specific token usage and finish reasons into the shared schema
- Normalizes auth, base URL, and error formats into the common provider interface

### 4.3 Metadata Capture and Normalization

The SDK/wrapper normalizes provider responses into a shared metadata shape so dashboards, ingestion, and persistence do not depend on provider-specific response formats.

The SDK captures:
- `provider`: e.g., "openrouter"
- `model`: e.g., "openai/gpt-4o-mini"
- `latency_ms`: time from request start to last token (or error)
- `tokens_input`: from provider response or estimated
- `tokens_output`: from provider response or counted
- `timestamp_start`: ISO 8601
- `timestamp_end`: ISO 8601
- `status`: "success", "cancelled", "error"
- `error_message`: if applicable
- `request_preview`: first 200 chars of user message
- `response_preview`: first 500 chars of assistant response
- `conversation_id`: from context
- `session_id`: generated per-request

### 4.4 Provider-Normalized Behaviors

Each provider adapter should implement or normalize:
- `generate(...)` / streaming token iteration
- `validate_key()`
- token usage extraction
- finish reason mapping
- error normalization
- cancellation handling where supported

This keeps the rest of the backend provider-agnostic while still allowing provider-specific configuration and fallback behavior in the future.

### 4.5 PII Redaction

Before publishing to the event bus or persisting:
- Email addresses → `[EMAIL_REDACTED]`
- Phone numbers → `[PHONE_REDACTED]`
- Credit card numbers → `[CC_REDACTED]`
- SSN patterns → `[SSN_REDACTED]`

Applied in the **ingestion worker**, not the SDK, to show data flow separation.

---

## 5. Event-Based Ingestion Pipeline

### 5.1 Redis Channel Design

- **Channel:** `inference:events`
- **Message Format (JSON):**
```json
{
  "event_type": "inference.completed",
  "payload": { ...metadata... },
  "timestamp": "2024-01-15T10:00:00Z",
  "correlation_id": "uuid"
}
```

### 5.2 Publisher (FastAPI)

- Publishes events asynchronously (non-blocking)
- Uses `aioredis` for async Redis operations
- On completion or error of LLM call, publishes full metadata
- On cancellation, publishes partial metadata with status "cancelled"

### 5.3 Worker (Standalone Process)

- Subscribes to `inference:events`
- Processes messages sequentially (per-partition if we had Kafka)
- Validates payload against Pydantic schema
- Applies PII redaction
- Persists to PostgreSQL
- Logs errors to stderr (with structured JSON logging)
- Acknowledges processing completion

### 5.4 Why Redis Pub/Sub

| Alternative | Why Not Used |
|------------|-------------|
| Celery | Heavyweight, needs broker + backend |
| RabbitMQ | Great, but another service to manage |
| Kafka | Overkill for assignment scale |
| FastAPI BackgroundTasks | Not truly event-driven (blocks on process death) |

**Redis Pub/Sub**: Lightweight, already running for caching, sufficient for demo scale. In production, we'd swap for RabbitMQ or Kafka.

---

## 6. Frontend Specification

### 6.1 Routes / Pages

| Route | Component | Description |
|-------|-----------|-------------|
| `/` | `ChatPage` | Main chat interface |
| `/conversations` | `ConversationsPage` | List all conversations |
| `/conversations/:id` | `ChatPage` | Resume specific conversation |
| `/settings` | `SettingsPage` | Configure API keys |
| `/dashboard` | `DashboardPage` | Metrics and charts |

### 6.2 Components

#### `ChatPage`
- **State:** messages array, input text, isStreaming, currentConversationId
- **Features:**
  - Message list with user/assistant bubbles
  - Input box with send button
  - "Cancel" button (visible only during streaming)
  - Auto-scroll to bottom on new messages
  - Display loading state while waiting for first token
- **API Calls:**
  - `POST /api/chat` to start
  - `GET /api/chat/{id}/stream` for SSE
  - `DELETE /api/chat/{id}/cancel` to cancel

#### `ConversationSidebar` (or top nav)
- **Features:**
  - List conversations with title + last updated
  - "New Chat" button
  - Delete conversation (with confirmation)
  - Active conversation highlighting
- **API Calls:**
  - `GET /api/conversations`
  - `DELETE /api/conversations/{id}`

#### `SettingsPage`
- **Features:**
  - Provider selector dropdown (supporting multiple configured providers)
  - API key input (masked, show/hide toggle)
  - Base URL input (optional, defaults)
  - Default model input
  - "Test & Save" button (validates key before saving)
  - Status indicator per provider (configured, active, error)
  - Ability to switch the active provider without deleting saved provider configs
- **API Calls:**
  - `GET /api/settings`
  - `POST /api/settings`
  - `DELETE /api/settings/{provider}`

#### `DashboardPage`
- **Features:**
  - Summary cards (total requests, avg latency, error rate)
  - Latency time-series chart (line chart)
  - Throughput chart (requests/min over time)
  - Error breakdown (pie chart)
  - Provider comparison table
- **Libraries:** Recharts (React charting)
- **API Calls:**
  - `GET /api/dashboard/metrics`
  - `GET /api/dashboard/latency`
  - `GET /api/dashboard/errors`
  - `GET /api/dashboard/providers`
- **Auto-refresh:** Every 30 seconds

### 6.3 State Management

- **React Context** for global state (current conversation, settings)
- **Local state** for component-specific UI (input values, modals)
- **No Redux/Zustand** — assignment scope doesn't warrant it

### 6.4 Error Handling

- Global error boundary catches React crashes
- API errors show toast notifications
- SSE disconnects auto-retry (3 attempts)
- Network failures show offline indicator

---

## 7. Streaming & Cancellation Flow

### 7.1 Sequence Diagram: Normal Chat

```
User                Frontend            Backend             OpenRouter
 |                     |                    |                    |
 | Type "Hello"        |                    |                    |
 |-------------------->|                    |                    |
 |                     | POST /api/chat     |                    |
 |                     |------------------->|                    |
 |                     |                    | Create conv + msg    |
 |                     |                    |--------------------->|
 |                     |                    |  stream=True         |
 |                     |                    |<---------------------|
 |                     | GET /chat/{id}/stream                  |
 |                     |------------------>|                    |
 |                     |<--SSE: token-----|                    |
 |<--"Hello"----------|                    |<--token------------|
 |                     |<--SSE: token-----|                    |
 |<--" there"---------|                    |<--token------------|
 |                     |<--SSE: done------|                    |
 |<--[Display done]---|                    |                    |
 |                     |                    | Publish event        |
 |                     |                    |------------------->|
 |                     |                    |                    | Redis
```

### 7.2 Sequence Diagram: Cancellation

```
User                Frontend            Backend             OpenRouter
 |                     |                    |                    |
 | Click "Cancel"      |                    |                    |
 |-------------------->|                    |                    |
 |                     | DELETE /cancel     |                    |
 |                     |------------------->|                    |
 |                     |                    | Break SSE loop       |
 |                     |                    | Close HTTP to OpenRouter
 |                     |<--200 OK----------|                    |
 |                     |                    | Publish cancelled    |
 |                     |                    |------------------->|
 |<--[Show partial]---|                    |                    | Redis
```

### 7.3 Implementation Notes

- Backend uses `async for` loop over OpenRouter SSE stream
- Each token is immediately yielded to the FastAPI `StreamingResponse`
- Cancellation is detected by:
  1. Frontend closing the SSE connection
  2. Backend catching `asyncio.CancelledError` or checking `request.is_disconnected()`
- On cancellation, the partial message is saved to DB with status "cancelled"
- The ingestion event includes `status: "cancelled"` and `response_preview: partial_text`

---

## 8. Docker Compose Specification

### 8.1 Services

| Service | Image | Ports | Volumes | Depends On |
|---------|-------|-------|---------|------------|
| `db` | `postgres:16-alpine` | `5432` | `postgres_data` | - |
| `redis` | `redis:7-alpine` | `6379` | - | - |
| `backend` | Build from `backend/Dockerfile` | `8000` | `./backend:/app` | `db`, `redis` |
| `worker` | Build from `backend/Dockerfile` | - | `./backend:/app` | `db`, `redis` |
| `frontend` | Build from `frontend/Dockerfile` | `3000` | `./frontend:/app`, `/app/node_modules` | - |

### 8.2 Health Checks

- **db:** `pg_isready -U ollive`
- **redis:** `redis-cli ping`
- **backend:** HTTP `GET /api/health`
- **worker:** No HTTP health check, logs "Worker started" on startup
- **frontend:** TCP check on port 3000

### 8.3 Environment Variables

| Variable | Service | Description |
|----------|---------|-------------|
| `DATABASE_URL` | backend, worker | PostgreSQL connection string |
| `REDIS_URL` | backend, worker | Redis connection string |
| `APP_ENV` | backend, worker | `development` or `production` |
| `LOG_LEVEL` | backend, worker | `debug`, `info`, `warning`, `error` |
| `VITE_API_URL` | frontend | Backend URL for API calls |

---

## 9. Project Directory Structure

```
ollive-assignment/
├── docker-compose.yml
├── SPECIFICATION.md              # This document
├── README.md                     # Final README (after implementation)
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml           # Python dependencies
│   ├── alembic.ini              # Migration config
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/            # Auto-generated migrations
│   │
│   └── app/
│       ├── __init__.py
│       ├── main.py              # FastAPI app factory, lifespan events
│       ├── config.py            # Pydantic Settings, env var loading
│       ├── database.py          # SQLAlchemy async engine/session
│       ├── models.py            # SQLAlchemy ORM models
│       ├── schemas.py           # Pydantic request/response models
│       │
│       ├── api/
│       │   ├── __init__.py      # Router aggregation
│       │   ├── chat.py          # Chat endpoints (POST, stream, cancel)
│       │   ├── conversations.py # CRUD for conversations
│       │   ├── settings.py      # Provider configuration
│       │   ├── dashboard.py     # Metrics aggregation
│       │   ├── ingestion.py     # Ingestion endpoint (internal)
│       │   └── health.py        # Health check
│       │
│       ├── services/
│       │   ├── __init__.py
│       │   ├── llm_provider.py  # Abstract provider interface
│       │   ├── openrouter_provider.py # OpenRouter implementation
│       │   ├── openai_provider.py # OpenAI implementation
│       │   ├── anthropic_provider.py # Anthropic implementation (optional if OpenAI chosen as 2nd provider)
│       │   ├── llm_client.py    # SDK wrapper (metrics, event publishing)
│       │   ├── event_publisher.py # Redis pub helper
│       │   ├── ingestion_worker.py # Standalone subscriber process
│       │   └── pii_redaction.py # Regex-based redaction
│       │
│       └── core/
│           ├── __init__.py
│           └── logging_config.py # Structured JSON logging
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── index.html
│   │
│   └── src/
│       ├── main.tsx             # React entrypoint
│       ├── App.tsx              # Router + layout
│       ├── index.css            # Tailwind imports
│       │
│       ├── types/
│       │   └── index.ts         # Shared TypeScript interfaces
│       │
│       ├── services/
│       │   └── api.ts           # Fetch wrappers, SSE helpers
│       │
│       ├── hooks/
│       │   ├── useChat.ts        # Chat state + SSE logic
│       │   ├── useConversations.ts # Conversation list CRUD
│       │   ├── useSettings.ts    # Provider settings
│       │   └── useDashboard.ts   # Metrics polling
│       │
│       ├── components/
│       │   ├── Chat.tsx          # Main chat interface
│       │   ├── ChatMessage.tsx   # Individual message bubble
│       │   ├── ChatInput.tsx     # Input + send/cancel buttons
│       │   ├── ConversationList.tsx # Sidebar conversation list
│       │   ├── ConversationItem.tsx # Single conversation row
│       │   ├── SettingsForm.tsx  # API key configuration form
│       │   ├── Dashboard.tsx     # Charts + metrics
│       │   ├── MetricCard.tsx    # Individual dashboard card
│       │   ├── Layout.tsx        # App shell (nav + main area)
│       │   └── ErrorBoundary.tsx # Global error handler
│       │
│       └── pages/
│           ├── ChatPage.tsx      # / and /conversations/:id
│           ├── ConversationsPage.tsx # /conversations
│           ├── SettingsPage.tsx  # /settings
│           └── DashboardPage.tsx # /dashboard
```

---

## 10. Implementation Order

1. **Backend foundation** (`main.py`, `config.py`, `database.py`)
2. **Database models** (`models.py`) + initial Alembic migration
3. **Docker Compose** (verify all services start)
4. **Settings API** (configure provider)
5. **LLM Provider + SDK** (shared provider interface + at least two provider implementations)
6. **Chat API** (POST + SSE streaming)
7. **Cancellation logic**
8. **Event publisher + Redis integration**
9. **Ingestion worker** (standalone process)
10. **Conversation API** (list, get, delete, resume)
11. **Dashboard API** (aggregations)
12. **Frontend scaffolding** (Vite + TS + Tailwind)
13. **Settings page**
14. **Chat page with SSE**
15. **Conversation sidebar**
16. **Dashboard page**
17. **Polish + error handling**
18. **README + architecture notes**
19. **End-to-end testing**

---

## 11. Testing Strategy

### 11.1 Manual Testing Checklist

- [ ] `docker-compose up` starts all services without errors
- [ ] Open `http://localhost:3000`, see settings page (or redirect to settings if no provider configured)
- [ ] Configure OpenRouter key, see "Verified" message
- [ ] Start new chat, see streaming response
- [ ] Cancel mid-stream, see partial response saved
- [ ] Refresh page, see conversation in sidebar
- [ ] Click conversation, see full history
- [ ] Start another conversation, see multiple in list
- [ ] Delete a conversation, it disappears
- [ ] Open dashboard, see metrics update after chats
- [ ] Check backend logs, see inference events published
- [ ] Check PostgreSQL, see messages and inference_logs populated
- [ ] Check Redis, see channel activity

### 11.2 Edge Cases

- [ ] Send message with no provider configured → clear error
- [ ] Invalid API key → validation fails with helpful message
- [ ] Provider timeout → stream ends with error event, log saved
- [ ] Network disconnect during stream → SSE reconnects or shows error
- [ ] Very long message → scrolls properly, no UI freeze
- [ ] Rapid send/cancel → no race conditions in DB state

---

## 12. Tradeoffs & Future Improvements

### 12.1 Documented Tradeoffs

| Decision | Tradeoff | Why Accepted |
|----------|----------|-------------|
| OpenRouter plus one direct provider | More implementation work than a single gateway-only integration | Better demonstrates real multi-provider support while keeping scope manageable |
| Redis Pub/Sub over Kafka/RabbitMQ | No persistence, at-most-once delivery | Simpler ops, sufficient for demo scale |
| SSE over WebSocket | Unidirectional only, harder to detect disconnect | Native browser support, no extra client lib |
| PostgreSQL over SQLite | Heavier local setup | Shows real schema design, scales naturally |
| No auth/users | Anyone with URL can access | Assignment scope, would add JWT + users table in production |
| Regex PII redaction | Less accurate than ML-based detection | Sufficient for demo, shows awareness |
| React Context over Redux | Less scalable state management | Assignment scope doesn't warrant Redux boilerplate |

### 12.2 Future Improvements (for README)

- **Authentication**: OAuth2/JWT with user isolation
- **Rate limiting**: Per-user and per-provider quotas
- **Better PII**: Integration with Presidio or AWS Comprehend
- **Queue persistence**: Swap Redis Pub/Sub for Redis Streams or RabbitMQ
- **Model fallback**: Auto-switch provider on timeout/error
- **Caching**: Redis cache for conversation context
- **Observability**: Prometheus metrics + Grafana dashboards
- **Testing**: Pytest suite with mocked LLM responses, Playwright E2E tests
- **Production deploy**: Kubernetes manifests with HPA, TLS, CDN

---

## 13. Deliverables Checklist

### Assignment Requirements

- [x] Multi-turn chatbot
- [x] Conversational context
- [x] Simple UI
- [x] SDK/wrapper capturing metadata
- [x] Ingestion endpoint
- [x] Database storage with sensible schema
- [x] README with setup + architecture
- [x] Docker Compose one-command setup

### Bonus Features

- [x] Multi-provider support (at least two working provider integrations via shared adapter layer)
- [x] Streaming responses (SSE)
- [x] Latency + Throughput + Errors dashboards
- [x] Event-based architecture (Redis Pub/Sub)
- [ ] PII redaction (regex-based in ingestion worker)
- [ ] Self-hosted K8s (documented as future improvement)
- [x] Cancel conversation
- [x] List conversations
- [x] Resume conversation

---

*Specification version: 1.0*
*Date: 2024-01-15*
