"""Tests for security-baseline config and the analysis orchestration (fake LLM)."""

import pytest

from juris_ai.analysis.analyze import analyze_letter
from juris_ai.core.config import Settings
from juris_ai.schemas.analysis import (
    ClaimType,
    DetectedClaim,
    LetterAnalysisLLM,
)


def test_config_binds_loopback_and_is_local_only_by_default() -> None:
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.api_host == "127.0.0.1"
    assert s.local_only is True


def test_config_rejects_default_secret_outside_dev() -> None:
    # development is fine (dev convenience)
    Settings(_env_file=None, environment="development")  # type: ignore[call-arg]
    # production with the shipped default must fail
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment="production")  # type: ignore[call-arg]
    # production with a real secret is fine
    Settings(_env_file=None, environment="production", secret_key="a-real-secret")  # type: ignore[call-arg]


class _FakeLLM:
    """Stand-in for LocalLLM: returns a fixed structured result, no network."""

    model = "fake-model"

    async def structured(self, messages, schema):  # type: ignore[no-untyped-def]
        return LetterAnalysisLLM(
            summary="The letter alleges you breached a non-compete and took trade secrets.",
            claims=[
                DetectedClaim(
                    claim_type=ClaimType.NON_COMPETE, quote="non-compete", explanation="..."
                ),
                DetectedClaim(
                    claim_type=ClaimType.TRADE_SECRET, quote="trade secrets", explanation="..."
                ),
            ],
            demands=["Cease working for the competitor"],
            deadline_text="within 7 days",
            threatened_consequences=["Injunctive relief"],
            governing_law="California",
            weaknesses=["Signed agreement not attached"],
        )


async def test_analyze_merges_llm_with_deterministic_backstops() -> None:
    letter = (
        "You are in breach of your non-compete and misappropriated trade secrets. "
        "Respond within 7 days or we will seek a temporary restraining order. "
        "You also owe $25,000 in damages."
    )
    result = await analyze_letter(letter, state="TX", llm=_FakeLLM())  # type: ignore[arg-type]

    assert result.network_used is False
    assert result.model_used == "fake-model"
    # deterministic backstops fired independently of the fake LLM:
    assert result.deadlines, "deadline should be detected by regex"
    assert result.injunction.at_risk is True
    assert result.jurisdiction_note.state == "TX"
    assert result.referral_triggers
    assert result.options
    assert "not a lawyer" in result.disclaimer.lower()


async def test_analyze_rejects_empty_letter() -> None:
    with pytest.raises(ValueError):
        await analyze_letter("   ", state="CA", llm=_FakeLLM())  # type: ignore[arg-type]
