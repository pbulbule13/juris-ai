"""Document schemas."""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Supported document types."""

    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    EML = "eml"
    MSG = "msg"


class DocumentStatus(str, Enum):
    """Document processing status."""

    UPLOADING = "uploading"
    QUEUED = "queued"
    PROCESSING = "processing"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    INDEXING = "indexing"
    INDEXED = "indexed"
    FAILED = "failed"


class DocumentUploadResponse(BaseModel):
    """Schema for document upload response."""

    id: UUID
    filename: str
    doc_type: DocumentType
    status: DocumentStatus
    message: str = "Document queued for processing"


class DocumentResponse(BaseModel):
    """Schema for document response."""

    id: UUID
    organization_id: UUID
    filename: str
    doc_type: DocumentType
    status: DocumentStatus
    chunk_count: int = 0
    s3_key: str | None = None
    collection: str | None = None
    metadata: dict[str, Any] = {}
    uploaded_at: datetime
    indexed_at: datetime | None = None

    model_config = {"from_attributes": True}


class ProcessingStatus(BaseModel):
    """Schema for document processing status."""

    document_id: UUID
    status: DocumentStatus
    progress: float = Field(..., ge=0.0, le=100.0)
    current_stage: str
    stages_completed: list[str] = []
    error_message: str | None = None
    estimated_completion: datetime | None = None


class DocumentSearchRequest(BaseModel):
    """Schema for document search request."""

    query: str = Field(..., min_length=1, max_length=2000)
    collection: str | None = None
    top_k: int = Field(default=10, ge=1, le=100)
    use_reranking: bool = True
    filters: dict[str, Any] | None = None
    hybrid_alpha: float = Field(default=0.7, ge=0.0, le=1.0)


class SearchResult(BaseModel):
    """Schema for a single search result."""

    document_id: UUID
    chunk_id: UUID
    content: str
    score: float
    rerank_score: float | None = None
    metadata: dict[str, Any] = {}
    highlights: list[str] = []


class DocumentSearchResponse(BaseModel):
    """Schema for document search response."""

    results: list[SearchResult]
    total_results: int
    query: str
    search_time_ms: int
    reranking_applied: bool = False
