"""JSON API for matters (agent-native parity with the web UI)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Response, status

from juris_ai.core.vault import VaultError
from juris_ai.llm.provider import LocalLLMError
from juris_ai.matters import service
from juris_ai.schemas.analysis import Matter, MatterCreate

router = APIRouter()


class CreateMatterRequest(MatterCreate):
    letter_text: str


@router.post("", response_model=Matter, status_code=status.HTTP_201_CREATED)
async def create_matter(req: CreateMatterRequest) -> Matter:
    """Create a matter from pasted letter text."""
    data = MatterCreate(
        title=req.title,
        jurisdiction_country=req.jurisdiction_country,
        jurisdiction_state=req.jurisdiction_state,
        opposing_party=req.opposing_party,
    )
    return service.create_matter(data, letter_text=req.letter_text)


@router.get("", response_model=list[dict[str, Any]])
async def list_matters() -> list[dict[str, Any]]:
    return service.list_matters()


@router.get("/{matter_id}", response_model=Matter)
async def get_matter(matter_id: str) -> Matter:
    try:
        return service.get_matter(matter_id)
    except VaultError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.post("/{matter_id}/analyze", response_model=Matter)
async def analyze_matter(matter_id: str) -> Matter:
    """Run the offline analysis (local model only)."""
    try:
        return await service.analyze_matter(matter_id)
    except VaultError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except LocalLLMError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


@router.delete("/{matter_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_matter(matter_id: str) -> Response:
    service.delete_matter(matter_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
