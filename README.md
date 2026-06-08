# Ollive - LLM Inference Logging System

A lightweight inference logging and ingestion system for LLM applications, built as a full-stack assignment.

## Features

- **Multi-turn Chatbot**: Stream responses from multiple LLM providers with conversation context
- **Multi-Provider Support**: Abstracted adapter layer supporting OpenRouter, OpenAI, and extensible to others
- **Real-time Streaming**: Server-Sent Events (SSE) for token-by-token response streaming
- **Cancellation**: Cancel in-progress generations mid-stream
- **Event-Driven Ingestion**: Redis Pub/Sub pipeline for asynchronous log processing
- **Observability Dashboard**: Latency, throughput, error rate, and provider comparison metrics
- **Conversation Management**: List, resume, and delete conversations
- **Runtime Provider Configuration**: Configure API keys through the web UI without restarting
- **PII Redaction**: Regex-based redaction of emails, phone numbers, credit cards, and SSNs in logs

## Quick Start

The fastest way to get running is with Docker Compose. You only need Docker installed.

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose
- (Optional) An [OpenRouter](https://openrouter.ai/) or [OpenAI](https://platform.openai.com/) API key

### One-Command Setup

```bash
# Clone the repository
git clone <repo-url>
cd ollive-assignment

# Start all services
docker-compose up
```

This starts:

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | React chat UI |
| Backend API | http://localhost:8000 | FastAPI + auto-generated docs at `/docs` |
| PostgreSQL | localhost:5432 | Database |
| Redis | localhost:6379 | Cache + event bus |
| Ingestion Worker | - | Background log processing |

### First Run

1. Open http://localhost:3000
2. You will be redirected to **Settings** (no provider configured yet)
3. Configure your LLM provider:
   - **OpenRouter**: Paste your API key, enter model name (e.g., `openai/gpt-4o-mini`)
   - **OpenAI**: Paste your OpenAI API key directly
4. Click **Save Provider** — the backend validates the key before saving
5. Navigate to **New Chat** and start conversing
6. Tokens stream in real-time. Hit **Cancel** anytime to stop generation

## Architecture

```
Browser (React + Vite)
    |
    | HTTP / SSE
    v
FastAPI Backend (Python 3.11)
    |-- Chat API (POST + SSE streaming)
    |-- Settings API (runtime provider config)
    |-- Dashboard API (metrics aggregation)
    |-- LLM SDK (multi-provider adapter layer)
    |-- Event Publisher (Redis Pub/Sub)
    |
    |                    Redis Pub/Sub
    |------------------------------->
    |                                 |
    v                                 v
PostgreSQL                      Ingestion Worker
(conversations,                 (PII redaction,
 messages, logs)                persistence)
```

### Ingestion Flow

1. User sends message → Frontend POSTs to `/api/chat`
2. Backend creates conversation + user message
3. Backend calls LLM SDK → Provider adapter streams tokens
4. SDK captures metadata (latency, tokens, timestamps)
5. Backend publishes event to Redis `inference:events` channel
6. Backend streams tokens to frontend via SSE
7. Ingestion Worker subscribes to Redis, processes event
8. Worker applies PII redaction, persists to PostgreSQL

### Logging Strategy

- **Synchronous**: Chat messages stored immediately (user experience)
- **Asynchronous**: Inference logs processed via event bus (observability)
- **Separation**: Messages table for chat history, `inference_logs` for metrics/debugging

### Failure Handling

- **Provider timeout**: Stream ends with error event, partial response saved
- **API key invalid**: Validated before saving, clear error message shown
- **Redis unavailable**: Events logged but not published (graceful degradation)
- **Worker crash**: Redis Pub/Sub is at-most-once; in production we'd use Redis Streams or RabbitMQ for durability

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS |
| Charts | Recharts |
| Backend | FastAPI + Python 3.11 + UV |
| Database | PostgreSQL 16 + SQLAlchemy 2.0 |
| Cache/Events | Redis 7 |
| HTTP Client | httpx (async) |
| Encryption | cryptography (Fernet) |
| Python Linting | Ruff (replaces flake8, black, isort) |
| TS/JS Linting | ESLint + Prettier |
| Markdown | markdownlint |
| Git Hooks | pre-commit + conventional-pre-commit |

## Schema Design

### Conversations Table

```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255),
    model VARCHAR(100),
    provider VARCHAR(50),
    status VARCHAR(20),  -- active, cancelled, completed, error
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
);
```

### Messages Table

```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20),  -- user, assistant, system
    content TEXT,
    token_usage INTEGER,
    latency_ms INTEGER,
    model VARCHAR(100),
    provider VARCHAR(50),
    status VARCHAR(20),  -- pending, streaming, complete, cancelled, error
    created_at TIMESTAMP WITH TIME ZONE
);
```

### Inference Logs Table

```sql
CREATE TABLE inference_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    provider VARCHAR(50),
    model VARCHAR(100),
    latency_ms INTEGER,
    tokens_input INTEGER,
    tokens_output INTEGER,
    status VARCHAR(20),  -- success, cancelled, error
    error_message TEXT,
    request_preview TEXT,
    response_preview TEXT,
    metadata JSONB,  -- provider-specific fields
    created_at TIMESTAMP WITH TIME ZONE
);
```

### Provider Settings Table

```sql
CREATE TABLE provider_settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider VARCHAR(50) UNIQUE,
    api_key_encrypted TEXT,
    base_url VARCHAR(500),
    default_model VARCHAR(100),
    is_active BOOLEAN,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
);
```

### Design Decisions

1. **UUID over auto-increment**: Non-predictable IDs, distributed-safe
2. **Separate messages and inference_logs**: Chat history vs observability concerns can evolve independently
3. **JSONB metadata**: Flexible schema for provider-specific fields without migrations
4. **VARCHAR with CHECK constraints over ENUM**: Easier to extend, more portable

## API Endpoints

### Chat
- `POST /api/chat` - Create conversation or add message
- `GET /api/chat/{id}/stream` - SSE stream of assistant response
- `DELETE /api/chat/{id}/cancel` - Cancel streaming

### Conversations
- `GET /api/conversations` - List conversations
- `GET /api/conversations/{id}` - Get conversation with history
- `POST /api/conversations/{id}/resume` - Resume conversation
- `DELETE /api/conversations/{id}` - Delete conversation

### Settings
- `GET /api/settings` - Get provider configurations
- `POST /api/settings` - Configure/update provider
- `DELETE /api/settings/{provider}` - Remove provider

### Dashboard
- `GET /api/dashboard/metrics` - Aggregated metrics
- `GET /api/dashboard/latency` - Time-series latency data
- `GET /api/dashboard/errors` - Error breakdown
- `GET /api/dashboard/providers` - Provider comparison

### Health
- `GET /api/health` - Service health check

## Project Structure

```
ollive-assignment/
├── docker-compose.yml
├── README.md
├── SPECIFICATION.md
├── DEVELOPMENT.md               # Development workflow & tooling guide
├── .pre-commit-config.yaml      # Pre-commit hooks config
├── .markdownlint.json           # Markdown linting rules
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml           # UV dependencies + Ruff config
│   ├── alembic.ini
│   ├── alembic/
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── database.py
│       ├── models.py
│       ├── schemas.py
│       ├── api/
│       │   ├── chat.py
│       │   ├── conversations.py
│       │   ├── dashboard.py
│       │   ├── health.py
│       │   ├── ingestion.py
│       │   └── settings.py
│       ├── services/
│       │   ├── llm_provider.py
│       │   ├── openrouter_provider.py
│       │   ├── openai_provider.py
│       │   ├── llm_client.py
│       │   ├── event_publisher.py
│       │   ├── ingestion_worker.py
│       │   ├── settings_service.py
│       │   └── pii_redaction.py
│       └── core/
│           └── logging_config.py
│
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── tailwind.config.js
    ├── .eslintrc.cjs              # ESLint config
    ├── prettier.config.js         # Prettier config
    ├── .prettierignore
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── types/
        ├── services/
        ├── hooks/
        └── pages/
```

## Development

For detailed development setup, linting, testing, and workflow instructions, see [DEVELOPMENT.md](DEVELOPMENT.md).

Quick start for local development:

```bash
# Backend (requires UV)
cd backend
uv pip install -e ".[dev]"
uvicorn app.main:app --reload

# Frontend (requires Node.js 20+)
cd frontend
npm install
npm run dev
```

## Tradeoffs

| Decision | Tradeoff | Rationale |
|----------|----------|-----------|
| **OpenRouter + direct providers** | More code than single gateway | Demonstrates real multi-provider architecture with shared adapter layer |
| **Redis Pub/Sub** | At-most-once delivery, no persistence | Lightweight, sufficient for demo. Production would use Redis Streams or RabbitMQ |
| **SSE over WebSocket** | Unidirectional, harder disconnect detection | Native browser support, no extra client library |
| **PostgreSQL over SQLite** | Heavier local setup | Real relational schema design, scales naturally |
| **Regex PII redaction** | Less accurate than ML-based | Sufficient for demo scope, shows awareness |
| **No authentication** | Anyone can access | Assignment scope; production would add JWT + user isolation |
| **React Context over Redux** | Less scalable state management | Assignment scope doesn't warrant Redux boilerplate |

## Future Improvements

With more time, I would add:

1. **Authentication**: OAuth2/JWT with per-user conversation isolation
2. **Rate Limiting**: Per-user and per-provider quotas with token bucket algorithm
3. **Advanced PII**: Integration with Presidio or AWS Comprehend for ML-based detection
4. **Queue Durability**: Replace Redis Pub/Sub with Redis Streams or RabbitMQ for exactly-once processing
5. **Model Fallback**: Auto-switch provider on timeout/error with retry logic
6. **Caching**: Redis cache for conversation context to reduce DB load
7. **Testing**: Pytest suite with mocked LLM responses, Playwright E2E tests
8. **Observability**: Prometheus metrics + Grafana dashboards
9. **Production Deploy**: Kubernetes manifests with HPA, TLS termination, CDN
10. **Real Token Counts**: Integrate tiktoken for accurate token counting instead of character estimation

## License

MIT
