"""
Custom exceptions for Juris-AI.

Provides structured error handling across the application.
"""

from typing import Any


class JurisAIException(Exception):
    """Base exception for all Juris-AI errors."""

    def __init__(
        self,
        message: str,
        code: str = "JURIS_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)


# Authentication & Authorization
class AuthenticationError(JurisAIException):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, code="AUTH_ERROR")


class AuthorizationError(JurisAIException):
    """Raised when user lacks required permissions."""

    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, code="AUTHZ_ERROR")


class TokenExpiredError(AuthenticationError):
    """Raised when JWT token has expired."""

    def __init__(self) -> None:
        super().__init__("Token has expired")
        self.code = "TOKEN_EXPIRED"


# Document Processing
class DocumentProcessingError(JurisAIException):
    """Raised when document processing fails."""

    def __init__(self, message: str, document_id: str | None = None) -> None:
        super().__init__(
            message,
            code="DOC_PROCESSING_ERROR",
            details={"document_id": document_id},
        )


class UnsupportedDocumentTypeError(DocumentProcessingError):
    """Raised when document type is not supported."""

    def __init__(self, doc_type: str) -> None:
        super().__init__(f"Unsupported document type: {doc_type}")
        self.code = "UNSUPPORTED_DOC_TYPE"


class OCRError(DocumentProcessingError):
    """Raised when OCR processing fails."""

    def __init__(self, message: str = "OCR processing failed") -> None:
        super().__init__(message)
        self.code = "OCR_ERROR"


# RAG & Retrieval
class RetrievalError(JurisAIException):
    """Raised when document retrieval fails."""

    def __init__(self, message: str = "Failed to retrieve documents") -> None:
        super().__init__(message, code="RETRIEVAL_ERROR")


class EmbeddingError(JurisAIException):
    """Raised when embedding generation fails."""

    def __init__(self, message: str = "Failed to generate embeddings") -> None:
        super().__init__(message, code="EMBEDDING_ERROR")


class VectorStoreError(JurisAIException):
    """Raised when vector store operations fail."""

    def __init__(self, message: str = "Vector store operation failed") -> None:
        super().__init__(message, code="VECTOR_STORE_ERROR")


# LLM & Generation
class LLMError(JurisAIException):
    """Raised when LLM operations fail."""

    def __init__(self, message: str = "LLM operation failed") -> None:
        super().__init__(message, code="LLM_ERROR")


class LLMRateLimitError(LLMError):
    """Raised when LLM rate limit is exceeded."""

    def __init__(self, retry_after: int | None = None) -> None:
        super().__init__("LLM rate limit exceeded")
        self.code = "LLM_RATE_LIMIT"
        self.details = {"retry_after": retry_after}


class LLMContextLengthError(LLMError):
    """Raised when context exceeds LLM limit."""

    def __init__(self, context_length: int, max_length: int) -> None:
        super().__init__(f"Context length {context_length} exceeds maximum {max_length}")
        self.code = "CONTEXT_LENGTH_ERROR"
        self.details = {"context_length": context_length, "max_length": max_length}


# Citation Validation
class CitationError(JurisAIException):
    """Raised when citation operations fail."""

    def __init__(self, message: str = "Citation error") -> None:
        super().__init__(message, code="CITATION_ERROR")


class CitationNotFoundError(CitationError):
    """Raised when citation cannot be found in database."""

    def __init__(self, citation: str) -> None:
        super().__init__(f"Citation not found: {citation}")
        self.code = "CITATION_NOT_FOUND"
        self.details = {"citation": citation}


class CitationValidationError(CitationError):
    """Raised when citation validation fails."""

    def __init__(self, citation: str, confidence: float) -> None:
        super().__init__(f"Citation validation failed: {citation} (confidence: {confidence:.2f})")
        self.code = "CITATION_VALIDATION_FAILED"
        self.details = {"citation": citation, "confidence": confidence}


# Agent Errors
class AgentError(JurisAIException):
    """Raised when agent operations fail."""

    def __init__(self, message: str, agent_name: str | None = None) -> None:
        super().__init__(
            message,
            code="AGENT_ERROR",
            details={"agent_name": agent_name},
        )


class AgentTimeoutError(AgentError):
    """Raised when agent execution times out."""

    def __init__(self, agent_name: str, timeout: int) -> None:
        super().__init__(f"Agent {agent_name} timed out after {timeout}s", agent_name)
        self.code = "AGENT_TIMEOUT"


# Email Processing
class EmailProcessingError(JurisAIException):
    """Raised when email processing fails."""

    def __init__(self, message: str, thread_id: str | None = None) -> None:
        super().__init__(
            message,
            code="EMAIL_PROCESSING_ERROR",
            details={"thread_id": thread_id},
        )


# Rate Limiting
class RateLimitExceededError(JurisAIException):
    """Raised when rate limit is exceeded."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(
            f"Rate limit exceeded. Retry after {retry_after} seconds.",
            code="RATE_LIMIT_EXCEEDED",
            details={"retry_after": retry_after},
        )


# Quota Errors
class QuotaExceededError(JurisAIException):
    """Raised when user/organization quota is exceeded."""

    def __init__(self, quota_type: str, limit: int, used: int) -> None:
        super().__init__(
            f"Quota exceeded: {quota_type} (used {used}/{limit})",
            code="QUOTA_EXCEEDED",
            details={"quota_type": quota_type, "limit": limit, "used": used},
        )


# Compliance
class ComplianceReviewRequiredError(JurisAIException):
    """Raised when human compliance review is required."""

    def __init__(self, reason: str, flags: list[str] | None = None) -> None:
        super().__init__(
            f"Human review required: {reason}",
            code="COMPLIANCE_REVIEW_REQUIRED",
            details={"reason": reason, "flags": flags or []},
        )
