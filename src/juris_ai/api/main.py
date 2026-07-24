"""
FastAPI Application Entry Point for Juris-AI.

This module creates and configures the FastAPI application with all
routers, middleware, and exception handlers.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from juris_ai.core.config import settings
from juris_ai.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    CitationValidationError,
    ComplianceReviewRequiredError,
    JurisAIException,
    QuotaExceededError,
    RateLimitExceededError,
)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler for startup/shutdown events."""
    # Startup
    logger.info(
        "Starting Juris-AI",
        version=settings.app_version,
        environment=settings.environment,
    )

    # Initialize connections here (database, redis, etc.)
    # await init_database()
    # await init_redis()
    # await init_vector_store()

    yield

    # Shutdown
    logger.info("Shutting down Juris-AI")
    # Close connections here
    # await close_database()
    # await close_redis()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        description=(
            "Enterprise Legal AI Platform - High-precision legal research "
            "and drafting with zero-trust citations."
        ),
        version=settings.app_version,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )

    # Configure CORS — same-origin only, no credentials, no wildcards.
    # This is a private single-user app; the browser talks to its own origin.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    # Security headers + strict CSP. The CSP is the privacy backstop: the page
    # cannot reach the internet (no external scripts/styles/images/fetch) even
    # if a template regresses. (Security review C4/H2.)
    @app.middleware("http")
    async def _security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response: Response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    # Register exception handlers
    register_exception_handlers(app)

    # Register routers
    register_routers(app)

    return app


def register_exception_handlers(app: FastAPI) -> None:
    """Register custom exception handlers."""

    @app.exception_handler(JurisAIException)
    async def juris_exception_handler(request: Request, exc: JurisAIException) -> JSONResponse:
        """Handle all Juris-AI custom exceptions."""
        logger.warning(
            "Application error",
            error_code=exc.code,
            message=exc.message,
            details=exc.details,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(AuthenticationError)
    async def auth_exception_handler(request: Request, exc: AuthenticationError) -> JSONResponse:
        """Handle authentication errors."""
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                }
            },
        )

    @app.exception_handler(AuthorizationError)
    async def authz_exception_handler(request: Request, exc: AuthorizationError) -> JSONResponse:
        """Handle authorization errors."""
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                }
            },
        )

    @app.exception_handler(RateLimitExceededError)
    async def rate_limit_handler(request: Request, exc: RateLimitExceededError) -> JSONResponse:
        """Handle rate limit errors."""
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "retry_after": exc.details.get("retry_after"),
                }
            },
            headers={"Retry-After": str(exc.details.get("retry_after", 60))},
        )

    @app.exception_handler(QuotaExceededError)
    async def quota_handler(request: Request, exc: QuotaExceededError) -> JSONResponse:
        """Handle quota exceeded errors."""
        return JSONResponse(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(CitationValidationError)
    async def citation_handler(request: Request, exc: CitationValidationError) -> JSONResponse:
        """Handle citation validation errors."""
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(ComplianceReviewRequiredError)
    async def compliance_handler(
        request: Request, exc: ComplianceReviewRequiredError
    ) -> JSONResponse:
        """Handle compliance review requirements."""
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content={
                "status": "pending_review",
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                },
            },
        )


def register_routers(app: FastAPI) -> None:
    """Register API routers."""
    from juris_ai.api.routers import health, matters
    from juris_ai.web import ui

    # Web UI (server-rendered, no prefix) + health check
    app.include_router(ui.router, tags=["Web"])
    app.include_router(health.router, tags=["Health"])

    # API v1 routes
    api_prefix = settings.api_prefix
    app.include_router(matters.router, prefix=f"{api_prefix}/matters", tags=["Matters"])


# Create the application instance
app = create_app()
