from typing import Optional
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


# ============== Chat Schemas ==============

class ChatRequest(BaseModel):
    conversation_id: Optional[UUID] = None
    message: str = Field(..., min_length=1)
    model: Optional[str] = None
    provider: Optional[str] = None


class ChatResponse(BaseModel):
    conversation_id: UUID
    message_id: UUID
    status: str


class ChatMessageChunk(BaseModel):
    token: str


class ChatMetadata(BaseModel):
    model: str
    tokens_input: int = 0
    tokens_output: int = 0


class ChatDone(BaseModel):
    message_id: UUID
    status: str


class ChatError(BaseModel):
    error: str
    code: str


class CancelResponse(BaseModel):
    status: str
    message_id: UUID
    partial_content: str


# ============== Conversation Schemas ==============

class ConversationListItem(BaseModel):
    id: UUID
    title: str
    model: str
    provider: str
    status: str
    message_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConversationDetail(ConversationListItem):
    messages: list = []

    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    conversations: list[ConversationListItem]
    total: int
    limit: int
    offset: int


class ResumeResponse(BaseModel):
    id: UUID
    status: str
    message: str


# ============== Settings Schemas ==============

class ProviderConfig(BaseModel):
    provider: str
    api_key: str
    base_url: Optional[str] = None
    default_model: Optional[str] = None
    is_active: bool = False


class ProviderConfigResponse(BaseModel):
    id: UUID
    provider: str
    base_url: Optional[str]
    default_model: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SettingsResponse(BaseModel):
    providers: list[ProviderConfigResponse]
    active_provider: Optional[str]


# ============== Ingestion Schemas ==============

class IngestionPayload(BaseModel):
    conversation_id: UUID
    message_id: Optional[UUID] = None
    provider: str
    model: str
    latency_ms: int
    tokens_input: int = 0
    tokens_output: int = 0
    status: str  # success, cancelled, error
    error_message: Optional[str] = None
    request_preview: Optional[str] = None
    response_preview: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class IngestionResponse(BaseModel):
    status: str
    log_id: UUID


# ============== Dashboard Schemas ==============

class MetricsResponse(BaseModel):
    period: str
    total_requests: int
    total_tokens: int
    avg_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    error_rate: float
    cancelled_rate: float
    requests_per_minute: float
    tokens_per_minute: float


class LatencyDataPoint(BaseModel):
    timestamp: str
    avg_latency_ms: float
    p95_latency_ms: float
    request_count: int


class LatencyResponse(BaseModel):
    data: list[LatencyDataPoint]


class ErrorBreakdownItem(BaseModel):
    error_type: str
    count: int
    percentage: float


class ErrorOverTimeItem(BaseModel):
    timestamp: str
    count: int


class ErrorsResponse(BaseModel):
    total_errors: int
    error_breakdown: list[ErrorBreakdownItem]
    errors_over_time: list[ErrorOverTimeItem]


class ProviderComparisonItem(BaseModel):
    provider: str
    model: str
    request_count: int
    avg_latency_ms: float
    avg_tokens_per_request: float
    error_rate: float


class ProvidersResponse(BaseModel):
    providers: list[ProviderComparisonItem]


# ============== Health ==============

class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    database: str
    redis: str
