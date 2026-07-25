"""Matter service — orchestrates the vault, extraction, and analysis."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from juris_ai.analysis.analyze import analyze_letter
from juris_ai.core.vault import MatterVault, get_vault
from juris_ai.schemas.analysis import Matter, MatterCreate


def create_matter(
    data: MatterCreate,
    letter_text: str,
    letter_filename: str | None = None,
    vault: MatterVault | None = None,
) -> Matter:
    """Create and persist a new matter with its letter text (encrypted)."""
    v = vault or get_vault()
    matter = Matter(
        id=str(uuid.uuid4()),
        title=data.title,
        jurisdiction_country=data.jurisdiction_country,
        jurisdiction_state=data.jurisdiction_state,
        opposing_party=data.opposing_party,
        letter_text=letter_text,
        letter_filename=letter_filename,
        created_at=datetime.now(UTC),
    )
    v.save(matter.model_dump(mode="json"))
    return matter


def get_matter(matter_id: str, vault: MatterVault | None = None) -> Matter:
    v = vault or get_vault()
    return Matter.model_validate(v.load(matter_id))


def list_matters(vault: MatterVault | None = None) -> list[dict[str, object]]:
    v = vault or get_vault()
    return v.list_summaries()


async def analyze_matter(matter_id: str, vault: MatterVault | None = None) -> Matter:
    """Run the offline analysis for a matter and persist the result."""
    v = vault or get_vault()
    matter = Matter.model_validate(v.load(matter_id))
    if not matter.letter_text:
        raise ValueError("Matter has no letter text to analyze.")
    matter.analysis = await analyze_letter(matter.letter_text, matter.jurisdiction_state)
    v.save(matter.model_dump(mode="json"))
    return matter


def delete_matter(matter_id: str, vault: MatterVault | None = None) -> None:
    v = vault or get_vault()
    v.delete(matter_id)
