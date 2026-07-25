"""Chat and conversation schemas."""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    """Message role in conversation."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ConversationSource(str, Enum):
    """Source of conversation."""

    WEB = "web"
    EMAIL = "email"
    API = "api"


class ConversationStatus(str, Enum):
    """Conversation status."""

    ACTIVE = "active"
    ARCHIVED = "archived"
    FLAGGED = "flagged"


class CitationReference(BaseModel):
    """Citation reference in a message."""

    citation_id: UUID | None = None
    citation_string: str
    case_name: str | None = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    validation_status: str
    source_url: str | None = None


class ChatRequest(BaseModel):
    """Schema for chat request."""

    conversation_id: UUID | None = None
    message: str = Field(..., min_length=1, max_length=32000)
    context: dict[str, Any] | None = None
    include_citations: bool = True
    stream: bool = False


class ChatMessage(BaseModel):
    """Schema for a chat message."""

    id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    citations: list[CitationReference] = []
    metadata: dict[str, Any] = {}
    confidence_score: float | None = None
    human_reviewed: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    """Schema for chat response."""

    message: ChatMessage
    conversation_id: UUID
    tokens_used: dict[str, int] = {}
    processing_time_ms: int
    sources_used: list[dict[str, Any]] = []
    requires_review: bool = False
    review_reason: str | None = None


class ConversationCreate(BaseModel):
    """Schema for creating a conversation."""

    subject: str | None = None
    source: ConversationSource = ConversationSource.WEB
    thread_id: str | None = None
    metadata: dict[str, Any] = {}


class ConversationSummary(BaseModel):
    """Schema for conversation list item."""

    id: UUID
    subject: str | None
    source: ConversationSource
    status: ConversationStatus
    message_count: int
    last_message_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationResponse(BaseModel):
    """Schema for full conversation response."""

    id: UUID
    user_id: UUID
    subject: str | None
    source: ConversationSource
    status: ConversationStatus
    thread_id: str | None
    messages: list[ChatMessage] = []
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
