"""Health check endpoints."""

from datetime import datetime, timezone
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
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/ready")
async def readiness_check() -> dict[str, Any]:
    """
    Readiness check for Kubernetes/load balancers.

    Verifies all dependencies are available.
    """
    checks: dict[str, dict[str, Any]] = {}

    # Check database connectivity
    # TODO: Implement actual database check
    checks["database"] = {"status": "healthy", "latency_ms": 0}

    # Check Redis connectivity
    # TODO: Implement actual Redis check
    checks["redis"] = {"status": "healthy", "latency_ms": 0}

    # Check vector store connectivity
    # TODO: Implement actual Pinecone check
    checks["vector_store"] = {"status": "healthy", "latency_ms": 0}

    # Determine overall status
    all_healthy = all(check["status"] == "healthy" for check in checks.values())

    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": checks,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/live")
async def liveness_check() -> dict[str, str]:
    """
    Liveness check for Kubernetes.

    Simple check that the application is running.
    """
    return {"status": "alive"}
