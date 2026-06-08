import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class Conversation(Base):
    """A chat conversation thread."""

    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(Text, nullable=False, default="New Conversation")
    model = Column(Text, nullable=False, default="openai/gpt-4o-mini")
    provider = Column(Text, nullable=False, default="openrouter")
    status = Column(Text, nullable=False, default="active")

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )
    inference_logs = relationship(
        "InferenceLog",
        back_populates="conversation",
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_messages: bool = False):
        """Return a dictionary representation of the conversation."""
        data = {
            "id": str(self.id),
            "title": self.title,
            "model": self.model,
            "provider": self.provider,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "message_count": len(self.messages) if self.messages else 0,
        }
        if include_messages:
            data["messages"] = [m.to_dict() for m in self.messages]
        return data


class Message(Base):
    """A single message within a conversation."""

    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    role = Column(Text, nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False, default="")
    token_usage = Column(Integer, default=0)
    latency_ms = Column(Integer)
    model = Column(Text)
    provider = Column(Text)
    status = Column(Text, default="complete")  # pending, streaming, complete, cancelled, error

    created_at = Column(DateTime(timezone=True), default=utc_now)

    conversation = relationship("Conversation", back_populates="messages")
    inference_log = relationship(
        "InferenceLog",
        back_populates="message",
        uselist=False,
    )

    def to_dict(self):
        """Return a dictionary representation of the message."""
        return {
            "id": str(self.id),
            "role": self.role,
            "content": self.content,
            "token_usage": self.token_usage,
            "latency_ms": self.latency_ms,
            "model": self.model,
            "provider": self.provider,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class InferenceLog(Base):
    """A log entry capturing LLM inference metadata."""

    __tablename__ = "inference_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id = Column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
    )
    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider = Column(Text, nullable=False)
    model = Column(Text, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    tokens_input = Column(Integer, default=0)
    tokens_output = Column(Integer, default=0)
    status = Column(Text, nullable=False)  # success, cancelled, error
    error_message = Column(Text)
    request_preview = Column(Text)
    response_preview = Column(Text)
    metadata = Column(JSON, default=dict)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    message = relationship("Message", back_populates="inference_log")
    conversation = relationship("Conversation", back_populates="inference_logs")

    def to_dict(self):
        """Return a dictionary representation of the inference log."""
        return {
            "id": str(self.id),
            "message_id": str(self.message_id) if self.message_id else None,
            "conversation_id": str(self.conversation_id),
            "provider": self.provider,
            "model": self.model,
            "latency_ms": self.latency_ms,
            "tokens_input": self.tokens_input,
            "tokens_output": self.tokens_output,
            "status": self.status,
            "error_message": self.error_message,
            "request_preview": self.request_preview,
            "response_preview": self.response_preview,
            "metadata": self.metadata or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ProviderSetting(Base):
    """Stored configuration and encrypted API key for a provider."""

    __tablename__ = "provider_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider = Column(Text, nullable=False, unique=True)
    api_key_encrypted = Column(Text, nullable=False)
    base_url = Column(Text)
    default_model = Column(Text)
    is_active = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    def to_dict(self, mask_key: bool = True):
        """Return a dictionary representation of the provider setting."""
        return {
            "id": str(self.id),
            "provider": self.provider,
            "base_url": self.base_url,
            "default_model": self.default_model,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
