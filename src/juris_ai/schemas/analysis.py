"""Schemas for cease-and-desist analysis (LLM output + deterministic layer + matter)."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ClaimType(str, Enum):
    """Legal theories an employment C&D commonly asserts."""

    NON_COMPETE = "non_compete"
    NON_SOLICIT_CLIENTS = "non_solicit_clients"
    NON_SOLICIT_EMPLOYEES = "non_solicit_employees"
    TRADE_SECRET = "trade_secret"
    NDA_CONFIDENTIALITY = "nda_confidentiality"
    IP_ASSIGNMENT = "ip_assignment"
    FIDUCIARY_DUTY = "fiduciary_duty"
    DEFAMATION = "defamation"
    TORTIOUS_INTERFERENCE = "tortious_interference"
    OTHER = "other"


# ---- LLM structured output (kept small for CPU + reliable schema constraint) ----


class DetectedClaim(BaseModel):
    claim_type: ClaimType
    quote: str = Field(description="Short verbatim phrase from the letter supporting this")
    explanation: str = Field(description="Plain-language explanation of this claim, general")


class LetterAnalysisLLM(BaseModel):
    """The portion of the analysis produced by the local model from the letter alone."""

    summary: str = Field(description="Plain-language summary of what the letter is about")
    claims: list[DetectedClaim] = Field(default_factory=list)
    demands: list[str] = Field(default_factory=list, description="What the sender demands")
    deadline_text: str | None = Field(
        default=None, description="Any response/compliance deadline stated in the letter"
    )
    threatened_consequences: list[str] = Field(default_factory=list)
    governing_law: str | None = Field(
        default=None, description="Governing law / jurisdiction clause, if stated"
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="Possible gaps in the letter (e.g. signed agreement not attached)",
    )


# ---- Deterministic layer (non-LLM; the LLM cannot suppress these) ----


class StrategyOption(BaseModel):
    name: str
    description: str
    considerations_for: list[str]
    considerations_against: list[str]
    reversibility: str
    effort: str


class DeadlineHit(BaseModel):
    text: str
    kind: str  # "relative" | "explicit_date"


class InjunctionSignal(BaseModel):
    at_risk: bool
    evidence: list[str] = Field(default_factory=list)


class JurisdictionNote(BaseModel):
    state: str | None
    category: str | None
    note: str
    as_of: str | None = None


# ---- Combined result ----


class AnalysisResult(BaseModel):
    llm: LetterAnalysisLLM
    deadlines: list[DeadlineHit] = Field(default_factory=list)
    injunction: InjunctionSignal
    jurisdiction_note: JurisdictionNote
    referral_triggers: list[str] = Field(default_factory=list)
    options: list[StrategyOption] = Field(default_factory=list)
    litigation_hold_warning: str
    disclaimer: str
    hidden_text_warning: str | None = None
    model_used: str
    network_used: bool = False
    generated_at: datetime


# ---- Matter (persisted, encrypted) ----


class MatterCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    jurisdiction_country: str = Field(default="US", max_length=64)
    jurisdiction_state: str | None = Field(default=None, max_length=64)
    opposing_party: str | None = Field(default=None, max_length=200)


class Matter(BaseModel):
    id: str
    title: str
    jurisdiction_country: str = "US"
    jurisdiction_state: str | None = None
    opposing_party: str | None = None
    letter_text: str | None = None
    letter_filename: str | None = None
    created_at: datetime
    analysis: AnalysisResult | None = None
