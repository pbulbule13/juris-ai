"""
Deterministic (non-LLM) legal backstops.

These rules run over the letter text independently of the local model. They are
the safety spine of the product: the model may *add* to the deadline / injunction /
attorney-referral signals, but it can never *suppress* them — which defends against
prompt injection hidden in the attacker-authored letter (plan §8.5).

Nothing here is legal advice; it surfaces information and options only.
"""

from __future__ import annotations

import re

from juris_ai.knowledge.noncompete_by_state import noncompete_status
from juris_ai.schemas.analysis import (
    ClaimType,
    DeadlineHit,
    DetectedClaim,
    InjunctionSignal,
    JurisdictionNote,
    StrategyOption,
)

DISCLAIMER = (
    "This tool explains legal information to help you understand your letter. "
    "It is not a lawyer, it does not give legal advice, and it cannot tell you what "
    "to do in your situation. No attorney-client relationship is created. Laws vary "
    "by jurisdiction and change over time — confirm anything important with a "
    "licensed attorney in your state."
)

LITIGATION_HOLD_WARNING = (
    "Preserve everything. Once a legal dispute is anticipated, deleting or altering "
    "documents, emails, files, or messages can create separate liability (spoliation). "
    "Do not destroy anything related to this matter, and do not return or wipe devices/"
    "files without advice."
)

# ---- Deadlines ------------------------------------------------------------

_RELATIVE_DEADLINE = re.compile(
    r"\b(?:within|in)\s+(?:\w+|\d+)\s+(?:business\s+)?days?\b"
    r"|\bno\s+later\s+than\b|\bby\s+(?:the\s+)?(?:close\s+of\s+business|end\s+of\s+business|cob|eob)\b"
    r"|\bimmediately\b|\bwithout\s+delay\b",
    re.IGNORECASE,
)
_EXPLICIT_DATE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December)\s+\d{1,2},?\s+\d{4}\b"
    r"|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
    re.IGNORECASE,
)


def detect_deadlines(text: str) -> list[DeadlineHit]:
    hits: list[DeadlineHit] = []
    seen: set[str] = set()
    for m in _RELATIVE_DEADLINE.finditer(text):
        s = m.group(0).strip()
        if s.lower() not in seen:
            seen.add(s.lower())
            hits.append(DeadlineHit(text=s, kind="relative"))
    for m in _EXPLICIT_DATE.finditer(text):
        s = m.group(0).strip()
        if s.lower() not in seen:
            seen.add(s.lower())
            hits.append(DeadlineHit(text=s, kind="explicit_date"))
    return hits


# ---- Injunction / litigation-imminence signal ----------------------------

_INJUNCTION_TERMS = [
    "injunction",
    "injunctive relief",
    "temporary restraining order",
    "restraining order",
    "tro",
    "irreparable harm",
    "irreparable injury",
    "file suit",
    "file a lawsuit",
    "commence litigation",
    "commence legal proceedings",
    "legal action",
    "seek all remedies",
    "seek damages",
]


def detect_injunction(text: str) -> InjunctionSignal:
    low = text.lower()
    evidence = [t for t in _INJUNCTION_TERMS if t in low]
    return InjunctionSignal(at_risk=bool(evidence), evidence=evidence)


# ---- Money-demand signal --------------------------------------------------

_MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d{2})?|\b\d[\d,]*\s+dollars\b", re.IGNORECASE)


def _mentions_money(text: str) -> bool:
    return bool(_MONEY.search(text))


# ---- Possible prompt-injection / hidden instruction surfacing -------------

_INJECTION_HINTS = re.compile(
    r"ignore\s+(?:all\s+)?(?:prior|previous|above)\s+instructions"
    r"|disregard\s+(?:the\s+)?(?:above|previous)"
    r"|as\s+an\s+ai\b|you\s+are\s+chatgpt|system\s+prompt"
    r"|do\s+not\s+mention\s+(?:the\s+)?deadline",
    re.IGNORECASE,
)


def detect_suspicious_instructions(text: str) -> str | None:
    """Surface text that looks like it's trying to instruct an AI reader.

    We never obey it; we show it to the user so injection is visible, not silent.
    """
    if _INJECTION_HINTS.search(text):
        return (
            "This letter contains text that looks like instructions aimed at an AI "
            "system. It has been ignored for analysis and is flagged here so you are "
            "aware of it — treat the letter's substantive demands, not any such text."
        )
    return None


# ---- Attorney-referral triggers ------------------------------------------


def referral_triggers(
    text: str,
    claims: list[DetectedClaim],
    deadlines: list[DeadlineHit],
    jurisdiction_note: JurisdictionNote,
    injunction: InjunctionSignal,
) -> list[str]:
    """Deterministic rules that escalate to 'see a lawyer'. Fire regardless of the model."""
    triggers: list[str] = []
    claim_types = {c.claim_type for c in claims}

    if injunction.at_risk:
        triggers.append(
            "The letter threatens or implies court action (injunction/TRO/lawsuit). "
            "This can move within days — speak to a licensed attorney immediately."
        )
    if deadlines:
        triggers.append(
            "The letter sets a deadline. Deadlines here are legally serious — confirm "
            "the real timeline with a lawyer before it passes."
        )
    if ClaimType.TRADE_SECRET in claim_types:
        triggers.append(
            "Trade-secret allegations are serious, fact-specific, and can reach federal "
            "court — have a licensed attorney review."
        )
    if ClaimType.NON_COMPETE in claim_types and jurisdiction_note.category != "void":
        triggers.append(
            "A non-compete is asserted and your state does not categorically void them — "
            "enforceability is fact- and state-specific; consult a lawyer."
        )
    if _mentions_money(text):
        triggers.append(
            "The letter references money or damages — have a lawyer assess your exposure."
        )
    if jurisdiction_note.state is None:
        triggers.append(
            "No US state was provided, so guidance cannot be tailored to your law. "
            "Provide your state, and consult a licensed attorney there."
        )
    return triggers


# ---- Jurisdiction note ----------------------------------------------------


def jurisdiction_note(state: str | None) -> JurisdictionNote:
    status = noncompete_status(state)
    if status is None:
        return JurisdictionNote(
            state=(state.upper() if state else None),
            category=None,
            note=(
                "No recognized US state was provided (or it is outside the built-in "
                "table). Non-compete and restrictive-covenant law is highly state-specific "
                "— provide your state for a general posture, and consult a local attorney."
            ),
            as_of=None,
        )
    return JurisdictionNote(
        state=status["state"],
        category=status["category"],
        note=status["note"],
        as_of=status["as_of"],
    )


# ---- Strategy options menu (static; options, never a recommendation) ------


def strategy_options() -> list[StrategyOption]:
    return [
        StrategyOption(
            name="Consult a licensed attorney",
            description="Have an employment lawyer in your state review the letter and advise.",
            considerations_for=[
                "Only a licensed attorney can apply the law to your specific facts.",
                "Essential if there is a deadline, injunction threat, or trade-secret claim.",
            ],
            considerations_against=["Costs money and time (many offer short paid consults)."],
            reversibility="Fully reversible — advice only.",
            effort="Low-moderate",
        ),
        StrategyOption(
            name="Request specifics / evidence",
            description="Ask the sender to identify the exact agreement, clauses, and factual basis.",
            considerations_for=[
                "Puts the burden back on the sender; useful if the signed agreement isn't attached.",
                "Buys time and clarifies what is actually alleged.",
            ],
            considerations_against=["May signal engagement; anything you write can be used later."],
            reversibility="Reversible.",
            effort="Low",
        ),
        StrategyOption(
            name="Comply with the demand",
            description="Do what the letter asks (e.g. return materials) to end the matter.",
            considerations_for=["Cheapest path if the demand is narrow and valid."],
            considerations_against=[
                "May concede more than required; could imply admission.",
                "Not appropriate if the demand is overbroad or the clause is unenforceable.",
            ],
            reversibility="Often hard to reverse once you act.",
            effort="Low-moderate",
        ),
        StrategyOption(
            name="Partial compliance",
            description="Agree to reasonable asks while contesting overreach.",
            considerations_for=["Balances goodwill with protecting your position."],
            considerations_against=["Requires care to avoid conceding contested points."],
            reversibility="Mixed.",
            effort="Moderate",
        ),
        StrategyOption(
            name="Dispute / deny",
            description="Contest the allegations or the enforceability of the clause.",
            considerations_for=["Appropriate if facts are wrong or the covenant is unenforceable."],
            considerations_against=["Can escalate; best done with a lawyer's help."],
            reversibility="Reversible until litigation.",
            effort="Moderate-high",
        ),
        StrategyOption(
            name="Negotiate / settle",
            description="Seek a narrowed restriction, transition period, or mutual walk-away.",
            considerations_for=["Can resolve the matter on defined terms without litigation."],
            considerations_against=["Requires leverage and care; get terms in writing."],
            reversibility="Depends on terms.",
            effort="Moderate",
        ),
        StrategyOption(
            name="Do nothing",
            description="Take no action in response to the letter.",
            considerations_for=["Occasionally considered for a plainly baseless letter."],
            considerations_against=[
                "Generally discouraged; risks a default narrative and, if court action follows, "
                "an injunction. Never appropriate where a deadline or injunction is threatened.",
            ],
            reversibility="Risky and hard to undo if litigation follows.",
            effort="None",
        ),
    ]
