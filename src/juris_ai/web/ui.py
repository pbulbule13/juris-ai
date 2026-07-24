"""
Server-rendered web UI for the cease-and-desist workflow.

Plain HTML forms, no client-side JS, all assets local — so the page makes zero
external network requests (enforced by the CSP in main.py). This is the "web
version" v1: create a matter, provide the letter, read the offline analysis.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from juris_ai.core.config import settings
from juris_ai.core.vault import VaultError
from juris_ai.documents.extract import extract_from_paste, extract_text
from juris_ai.llm.provider import LocalLLMError, get_local_llm
from juris_ai.matters import service
from juris_ai.schemas.analysis import MatterCreate

router = APIRouter()
_templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    health = await get_local_llm().health()
    return _templates.TemplateResponse(
        request,
        "index.html",
        {
            "matters": service.list_matters(),
            "local_only": settings.local_only,
            "health": health,
        },
    )


@router.post("/new")
async def new_matter(
    title: str = Form(...),
    jurisdiction_state: str = Form(""),
    opposing_party: str = Form(""),
    letter_text: str = Form(""),
    letter_file: UploadFile | None = File(None),
) -> RedirectResponse:
    filename: str | None = None
    if letter_file is not None and letter_file.filename:
        raw = await letter_file.read()
        extracted = extract_text(raw, letter_file.filename)
        filename = letter_file.filename
        text = extracted.text
    else:
        text = extract_from_paste(letter_text).text

    data = MatterCreate(
        title=title.strip(),
        jurisdiction_state=(jurisdiction_state.strip().upper() or None),
        opposing_party=(opposing_party.strip() or None),
    )
    matter = service.create_matter(data, letter_text=text, letter_filename=filename)
    return RedirectResponse(url=f"/m/{matter.id}?analyze=1", status_code=303)


@router.get("/m/{matter_id}", response_class=HTMLResponse)
async def matter_detail(request: Request, matter_id: str, analyze: int = 0) -> HTMLResponse:
    try:
        matter = service.get_matter(matter_id)
    except VaultError:
        return _templates.TemplateResponse(
            request, "error.html", {"message": "Matter not found."}, status_code=404
        )

    error: str | None = None
    if analyze and matter.analysis is None:
        try:
            matter = await service.analyze_matter(matter_id)
        except LocalLLMError as exc:
            error = str(exc)
        except ValueError as exc:
            error = str(exc)

    return _templates.TemplateResponse(
        request,
        "matter.html",
        {"matter": matter, "error": error, "local_only": settings.local_only},
    )


@router.post("/m/{matter_id}/delete")
async def delete_matter(matter_id: str) -> RedirectResponse:
    service.delete_matter(matter_id)
    return RedirectResponse(url="/", status_code=303)
