"""
Per-US-state non-compete enforceability — a static, local, human-maintained table.

This is general legal *information*, not advice, and is time-sensitive. Every
entry carries an ``as_of`` date. As of the FTC's non-compete rule being struck
down and formally removed (Feb 2026), there is **no federal ban** — enforceability
falls back to state law.

Categories:
  - "void": employee non-competes are generally void/unenforceable.
  - "threshold": enforceable only above an income threshold or other conditions.
  - "reasonableness": enforceable only if reasonable in scope/time/geography
    (the default in most states; courts may narrow or void overbroad clauses).

NOTE: This table is deliberately conservative and coarse. It never tells a user
their specific clause is/ isn't enforceable — only the general posture of the state.
"""

from __future__ import annotations

from typing import TypedDict

AS_OF = "2026-03"


class NoncompeteStatus(TypedDict):
    state: str
    category: str
    note: str
    as_of: str


# States where employee non-competes are generally void.
_VOID = {
    "CA": "California voids employee non-competes (Bus. & Prof. Code §16600) and "
    "penalizes attempts to enforce them, including out-of-state clauses against CA workers.",
    "MN": "Minnesota bans new employee non-competes entered on/after July 1, 2023.",
    "ND": "North Dakota generally voids employee non-competes by statute.",
    "OK": "Oklahoma generally voids employee non-competes (with narrow exceptions).",
}

# States with an income threshold or notable conditions (coarse; verify current thresholds).
_THRESHOLD = {
    "WA": "Enforceable only above an annually-adjusted income threshold, with notice rules.",
    "OR": "Enforceable only above an income threshold and with notice/timing conditions.",
    "CO": "Void except for high-earner workers above a threshold; strict notice rules; "
    "criminal/penalty exposure for improper use.",
    "IL": "Illinois Freedom to Work Act: unenforceable below an income threshold; notice rules.",
    "VA": "Unenforceable against 'low-wage' employees (threshold-based).",
    "MD": "Unenforceable below an income threshold.",
    "ME": "Restrictions and thresholds on low-wage workers; notice rules.",
    "NH": "Restrictions on low-wage workers; notice rules.",
    "RI": "Unenforceable against several categories (low-wage, non-exempt, students).",
    "MA": "Enforceable only with garden-leave/consideration and strict statutory conditions.",
    "NV": "Statutory reasonableness conditions; limits on low-wage and certain workers.",
}

# Everything else defaults to case-by-case reasonableness review.
_ALL_STATES = [
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "DC",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
]


def noncompete_status(state: str | None) -> NoncompeteStatus | None:
    """Look up the general non-compete posture for a US state code (e.g. 'CA').

    Returns ``None`` when the state is unknown/unset (the caller must then caveat
    that jurisdiction-specific analysis is unavailable).
    """
    if not state:
        return None
    code = state.strip().upper()
    if code not in _ALL_STATES:
        return None
    if code in _VOID:
        return {"state": code, "category": "void", "note": _VOID[code], "as_of": AS_OF}
    if code in _THRESHOLD:
        return {
            "state": code,
            "category": "threshold",
            "note": _THRESHOLD[code],
            "as_of": AS_OF,
        }
    return {
        "state": code,
        "category": "reasonableness",
        "note": (
            f"{code} generally enforces non-competes only if reasonable in scope, "
            "duration, and geography; courts may narrow or void overbroad clauses. "
            "Non-solicitation and trade-secret claims often survive even where a full "
            "non-compete would not."
        ),
        "as_of": AS_OF,
    }
