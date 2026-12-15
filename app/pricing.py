"""The pricing and referral rules.

A pure function: no database, no network, no FastAPI. That is deliberate -
the must-have asks for "a pricing rules module with unit tests", and rules you
can test without standing up the app are rules you can actually trust.

Referral is checked BEFORE pricing. A case that must go to a human never gets
a number attached to it, so there is no half-price sitting in the database for
the interface to leak onto the screen by accident.

THE NUMBERS BELOW ARE INVENTED for this demo. They are not Chubb rates and are
not derived from any loss data. They are plausible shapes, nothing more.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Bump this when a rule changes. Stored on every quote, so a price can always
# be explained by the rules that were live when it was given.
RULE_VERSION = "2026-12-15.1"

BASE_PREMIUM = 600.0
FRYER_LOADING = 120.0
LARGE_TEAM_LOADING = 80.0

LARGE_TEAM_FROM = 6              # 6 staff or more
REVENUE_REFERRAL_ABOVE = 1_000_000.0   # strictly above; exactly 1m still auto-quotes

BUILDING_TYPES = ("brick", "concrete", "wood")


@dataclass(frozen=True)
class Factor:
    """One line of the price breakdown, so "why this price?" is just a list."""
    code: str
    label: str
    amount: float


@dataclass(frozen=True)
class Assessment:
    outcome: str                       # "QUOTE" or "REFER"
    rule_version: str
    price: float | None = None         # None when referred
    factors: list[Factor] = field(default_factory=list)
    referral_reasons: list[str] = field(default_factory=list)


class InvalidAnswers(ValueError):
    """The questionnaire came back with something we cannot price."""


def _clean(answers: dict) -> dict:
    """Validate once, here, so neither the rules nor the API have to guess.

    Rejecting bad input loudly beats pricing a café with -3 staff.
    """
    building = str(answers.get("building_type", "")).strip().lower()
    if building not in BUILDING_TYPES:
        raise InvalidAnswers(
            f"building_type must be one of {', '.join(BUILDING_TYPES)}"
        )

    try:
        staff = int(answers["staff_count"])
    except (KeyError, TypeError, ValueError):
        raise InvalidAnswers("staff_count must be a whole number") from None
    if staff < 0:
        raise InvalidAnswers("staff_count cannot be negative")

    try:
        revenue = float(answers["annual_revenue"])
    except (KeyError, TypeError, ValueError):
        raise InvalidAnswers("annual_revenue must be a number") from None
    if revenue < 0:
        raise InvalidAnswers("annual_revenue cannot be negative")

    # No default. This was `answers.get("has_fryer", False)`, which quietly
    # treated "they never answered" as "no fryer" - and the fryer answer is
    # the one that sends a wooden building to an underwriter. An unanswered
    # risk question must be asked again, never assumed in our favour.
    # Found by running a teammate's independently written rulebook fixtures
    # against this module: his implementation refused, ours priced it.
    fryer = answers.get("has_fryer")
    if not isinstance(fryer, bool):
        raise InvalidAnswers("Deep fryer must be answered Yes or No")

    return {
        "building_type": building,
        "staff_count": staff,
        "annual_revenue": revenue,
        "has_fryer": fryer,
    }


def referral_reasons(answers: dict) -> list[str]:
    """Why a human must look at this. Empty list means we can price it."""
    a = _clean(answers)
    reasons: list[str] = []

    if a["building_type"] == "wood" and a["has_fryer"]:
        reasons.append(
            "Deep fryer in a wooden building - fire risk needs an underwriter."
        )
    if a["annual_revenue"] > REVENUE_REFERRAL_ABOVE:
        reasons.append(
            f"Annual revenue above RM{REVENUE_REFERRAL_ABOVE:,.0f} is outside "
            "the automatic limit."
        )
    return reasons


def assess(answers: dict) -> Assessment:
    """The whole decision: refer, or price with a full breakdown."""
    a = _clean(answers)

    reasons = referral_reasons(a)
    if reasons:
        return Assessment(
            outcome="REFER",
            rule_version=RULE_VERSION,
            referral_reasons=reasons,
        )

    factors = [Factor("BASE", "Base premium", BASE_PREMIUM)]
    if a["has_fryer"]:
        factors.append(Factor("FRYER", "Deep fryer on the premises", FRYER_LOADING))
    if a["staff_count"] >= LARGE_TEAM_FROM:
        factors.append(
            Factor("TEAM", f"{LARGE_TEAM_FROM} or more staff", LARGE_TEAM_LOADING)
        )

    return Assessment(
        outcome="QUOTE",
        rule_version=RULE_VERSION,
        price=round(sum(f.amount for f in factors), 2),
        factors=factors,
    )
