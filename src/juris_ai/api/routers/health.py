"""Health check endpoints."""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter

from juris_ai.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check() -> dict[str, Any]:
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/health/ready")
async def readiness_check() -> dict[str, Any]:
    """
    Readiness check. Verifies the local model (Ollama) is reachable.

    The app is local-first: the only runtime dependency is the local LLM. Storage
    is local files, so there is no database/cache/vector server to check.
    """
    from juris_ai.core.config import settings
    from juris_ai.llm.provider import get_local_llm

    llm = await get_local_llm().health()

    return {
        "status": "ready" if llm.get("available") else "not_ready",
        "local_only": settings.local_only,
        "checks": {"local_llm": llm},
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/health/live")
async def liveness_check() -> dict[str, str]:
    """
    Liveness check for Kubernetes.

    Simple check that the application is running.
    """
    return {"status": "alive"}
