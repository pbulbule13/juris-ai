"""Matter lifecycle: create, attach letter, analyze, persist (encrypted)."""

from juris_ai.matters.service import (
    analyze_matter,
    create_matter,
    get_matter,
    list_matters,
)

__all__ = ["analyze_matter", "create_matter", "get_matter", "list_matters"]
