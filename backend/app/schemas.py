from typing import Optional
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


# ============== Chat Schemas ==============

class ChatRequest(BaseModel):
    """Payload for initiating or continuing a chat."""

    conversation_id: Optional[UUID] = None
    message: str = Field(..., min_length=1)
    model: Optional[str] = None
    provider: Optional[str] = None


class ChatResponse(BaseModel):
    """Response after creating a chat message."""

    conversation_id: UUID
    message_id: UUID
    status: str


class ChatMessageChunk(BaseModel):
    """A single token chunk from a streaming response."""

    token: str


class ChatMetadata(BaseModel):
    """Token usage metadata for a chat turn."""

    model: str
    tokens_input: int = 0
    tokens_output: int = 0


class ChatDone(BaseModel):
    """Signal that a streaming response has finished."""

    message_id: UUID
    status: str


class ChatError(BaseModel):
    """Error details from a failed chat stream."""

    error: str
    code: str


class CancelResponse(BaseModel):
    """Result of cancelling an active chat stream."""

    status: str
    message_id: UUID
    partial_content: str


# ============== Conversation Schemas ==============

class ConversationListItem(BaseModel):
    """Summary of a conversation for listing."""

    id: UUID
    title: str
    model: str
    provider: str
    status: str
    message_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic model configuration."""

        from_attributes = True


class ConversationDetail(ConversationListItem):
    """Full conversation including its messages."""

    messages: list = []

    class Config:
        """Pydantic model configuration."""

        from_attributes = True


class ConversationListResponse(BaseModel):
    """Paginated list of conversations."""

    conversations: list[ConversationListItem]
    total: int
    limit: int
    offset: int


class ResumeResponse(BaseModel):
    """Result of resuming a previously ended conversation."""

    id: UUID
    status: str
    message: str


# ============== Settings Schemas ==============

class ProviderConfig(BaseModel):
    """Configuration payload for a provider's API key and model."""

    provider: str
    api_key: str
    base_url: Optional[str] = None
    default_model: Optional[str] = None
    is_active: bool = False


class ProviderConfigResponse(BaseModel):
    """Stored provider configuration returned to the client."""

    id: UUID
    provider: str
    base_url: Optional[str]
    default_model: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic model configuration."""

        from_attributes = True


class SettingsResponse(BaseModel):
    """All provider settings and the currently active provider."""

    providers: list[ProviderConfigResponse]
    active_provider: Optional[str]


# ============== Ingestion Schemas ==============

class IngestionPayload(BaseModel):
    """Payload for ingesting an external inference log."""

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
    """Result of ingesting an inference log."""

    status: str
    log_id: UUID


# ============== Dashboard Schemas ==============

class MetricsResponse(BaseModel):
    """Aggregated dashboard metrics for a time period."""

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
    """Latency statistics for a single time bucket."""

    timestamp: str
    avg_latency_ms: float
    p95_latency_ms: float
    request_count: int


class LatencyResponse(BaseModel):
    """Time-series latency data."""

    data: list[LatencyDataPoint]


class ErrorBreakdownItem(BaseModel):
    """Count and percentage of a specific error type."""

    error_type: str
    count: int
    percentage: float


class ErrorOverTimeItem(BaseModel):
    """Error count for a specific time bucket."""

    timestamp: str
    count: int


class ErrorsResponse(BaseModel):
    """Error summary including breakdown and time series."""

    total_errors: int
    error_breakdown: list[ErrorBreakdownItem]
    errors_over_time: list[ErrorOverTimeItem]


class ProviderComparisonItem(BaseModel):
    """Performance comparison for a provider and model."""

    provider: str
    model: str
    request_count: int
    avg_latency_ms: float
    avg_tokens_per_request: float
    error_rate: float


class ProvidersResponse(BaseModel):
    """List of provider performance comparisons."""

    providers: list[ProviderComparisonItem]


# ============== Health ==============

class HealthResponse(BaseModel):
    """System health status."""

    status: str
    version: str = "1.0.0"
    database: str
    redis: str
