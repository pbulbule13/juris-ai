"""Citation schemas."""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ValidationStatus(str, Enum):
    """Citation validation status."""
    VERIFIED = "verified"
    FLAGGED = "flagged"
    REJECTED = "rejected"
    PENDING = "pending"


class CitationCreate(BaseModel):
    """Schema for creating a citation."""
    case_name: str = Field(..., min_length=1, max_length=500)
    citation_string: str = Field(..., min_length=1, max_length=100)
    year: int | None = None
    court: str | None = None
    jurisdiction: str | None = None
    summary: str | None = None
    source_url: str | None = None


class CitationResponse(BaseModel):
    """Schema for citation response."""
    id: UUID
    case_name: str
    citation_string: str
    year: int | None
    court: str | None
    jurisdiction: str | None
    summary: str | None
    source_url: str | None
    verified: bool
    verified_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CitationValidationRequest(BaseModel):
    """Schema for citation validation request."""
    citation_text: str = Field(..., min_length=1, max_length=1000)
    context: str | None = None
    strict_mode: bool = True


class CitationValidationResult(BaseModel):
    """Result for a single citation validation."""
    original_text: str
    matched_citation: CitationResponse | None = None
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    validation_status: ValidationStatus
    match_type: str | None = None
    suggestions: list[CitationResponse] = []
    error_message: str | None = None


class CitationValidationResponse(BaseModel):
    """Schema for citation validation response."""
    result: CitationValidationResult
    processing_time_ms: int


class BulkValidationRequest(BaseModel):
    """Schema for bulk citation validation."""
    citations: list[str] = Field(..., min_length=1, max_length=50)
    context: str | None = None
    strict_mode: bool = True


class BulkValidationResponse(BaseModel):
    """Schema for bulk validation response."""
    results: list[CitationValidationResult]
    total_citations: int
    verified_count: int
    flagged_count: int
    rejected_count: int
    processing_time_ms: int


class CitationLookupRequest(BaseModel):
    """Schema for citation lookup request."""
    query: str = Field(..., min_length=1, max_length=500)
    limit: int = Field(default=5, ge=1, le=20)
    year_from: int | None = None
    year_to: int | None = None
    court: str | None = None
    jurisdiction: str | None = None


class CitationStats(BaseModel):
    """Schema for citation database statistics."""
    total_citations: int
    verified_citations: int
    by_court: dict[str, int]
    by_jurisdiction: dict[str, int]
    by_year: dict[str, int]
    last_updated: datetime
