"""What an underwriter may do to a referred case.

The underwriter never starts from zero. They adjust the suggested price
within set limits and must give a reason for every change. The floor and the
ceiling are the whole point: a price outside them is not a judgement call,
it is a different product, and it belongs to someone more senior.

Four decisions are possible. "Accept with conditions" is the one that makes
this an insurance product rather than a calculator: cover is offered on the
basis that the cafe does something, and the condition travels with the offer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from math import isfinite

from .tariff import MIN_PREMIUM, RULE_VERSION, STAMP_DUTY, money, totals

MAX_DISCOUNT = -0.30   # Fire pricing may go at most 30% below the tariff rate.
MAX_LOADING = 1.00     # ASSUMPTION: the tariff sets the floor, not the ceiling.
OFFER_VALID_DAYS = 30
PREMIUM_DUE_DAYS = 60

ACTIONS = ("accept", "adjust", "conditions", "decline")

# Fixed list. A free-text reason would be unreadable six months later, and
# these are the loadings the Malaysian tariff actually allows.
REASONS = {
    "HOUSEKEEPING": "Poor housekeeping or condition",
    "UNUSUAL_COOKING": "Unusual cooking or equipment",
    "LARGE_CLAIMS": "Large past claims",
    "NEIGHBOURING_RISK": "Neighbouring risk (shop row)",
    "OLD_WIRING": "Old or unchecked wiring",
    "GOOD_RISK_MANAGEMENT": "Good risk management (discount)",
    "OTHER": "Other",
}

CONDITIONS = {
    "HOOD_SUPPRESSION": "Install a kitchen hood suppression system to MS 1497.",
    "WIRING_INSPECTION": "Have the wiring inspected by a registered electrical contractor.",
    "EXTINGUISHER_SERVICE": "Service the fire extinguishers to MS 1539.",
}


class InvalidDecision(ValueError):
    """The underwriter's decision cannot stand as given."""


@dataclass(frozen=True)
class Offer:
    action: str
    rule_version: str
    reason_code: str | None = None
    reason: str | None = None
    note: str = ""
    conditions: list[str] = field(default_factory=list)

    suggested_premium: float | None = None
    adjustment: float = 0.0              # -0.30 to +1.00
    premium: float | None = None
    sst: float | None = None
    stamp_duty: float | None = None
    total_payable: float | None = None
    valid_days: int = OFFER_VALID_DAYS
    premium_due_days: int = PREMIUM_DUE_DAYS

    @property
    def declined(self) -> bool:
        return self.action == "decline"


def allowed_range(suggested: float) -> tuple[float, float]:
    """What the underwriter may charge. Shown to them before they decide, so
    the limit is visible rather than discovered by being refused."""
    return (_adjusted(suggested, MAX_DISCOUNT), _adjusted(suggested, MAX_LOADING))


def _adjusted(suggested, adjustment):
    amount = Decimal(str(suggested)) * (1 + Decimal(str(adjustment)))
    return money(max(MIN_PREMIUM, amount))


def decide(
    *,
    action: str,
    note: str | None = None,
    suggested_premium: float | None = None,
    adjustment: float = 0.0,
    reason_code: str | None = None,
    conditions: list[str] | None = None,
    manual_premium: float | None = None,
) -> Offer:
    """`manual_premium` is for a sum insured of RM10m or more, where the
    tariff gives no rate and the underwriter sets the price outright."""
    action = str(action or "").strip().lower()
    if action not in ACTIONS:
        raise InvalidDecision(f"action must be one of {', '.join(ACTIONS)}")

    # A plain acceptance at the existing suggestion needs no extra input.
    plain = action == "accept" and manual_premium is None and note is None
    note = (note or "").strip()
    if not plain and not note:
        raise InvalidDecision("a note is required for this decision")
    if reason_code is not None and reason_code not in REASONS:
        raise InvalidDecision(f"reason must be one of {', '.join(REASONS)}")
    try:
        adjustment = float(adjustment)
        if not isfinite(adjustment):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise InvalidDecision("the adjustment must be a finite number") from None

    conditions = list(conditions or [])
    unknown = [c for c in conditions if c not in CONDITIONS]
    if unknown:
        raise InvalidDecision(f"condition not recognised: {', '.join(unknown)}")

    if conditions and action != "conditions":
        raise InvalidDecision("select accept with conditions to attach a condition")

    if action == "decline":
        if adjustment or manual_premium is not None:
            raise InvalidDecision("a decline cannot include a price")
        if not reason_code:
            raise InvalidDecision("a declined case still needs a reason")
        return Offer(action="decline", rule_version=RULE_VERSION,
                     reason_code=reason_code, reason=REASONS[reason_code], note=note)

    if action == "conditions" and not conditions:
        raise InvalidDecision("accepting with conditions needs at least one condition")

    # Where the price comes from.
    if manual_premium is not None:
        if suggested_premium is not None:
            raise InvalidDecision(
                "a case with a suggested price must be adjusted, not re-priced")
        if not isfinite(manual_premium) or manual_premium <= 0:
            raise InvalidDecision("the rate entered must be more than zero")
        if adjustment or action == "adjust":
            raise InvalidDecision("individually rated cases have no suggestion to adjust")
        premium = money(max(MIN_PREMIUM, manual_premium))
    else:
        if suggested_premium is None:
            raise InvalidDecision(
                "this case has no suggested price, so a rate must be entered")
        if adjustment != 0 and action == "accept":
            raise InvalidDecision(
                "changing the price is an adjustment, not a plain acceptance")

        # Inclusive on both sides: exactly -30% and exactly +100% are allowed.
        if adjustment < MAX_DISCOUNT or adjustment > MAX_LOADING:
            raise InvalidDecision(
                f"the adjustment must be between {MAX_DISCOUNT:+.0%} and "
                f"{MAX_LOADING:+.0%}; {adjustment:+.2%} is outside what an "
                "underwriter may do alone")

        if action == "adjust" and not adjustment:
            raise InvalidDecision("enter a non-zero adjustment or choose accept")
        if adjustment != 0 and not reason_code:
            raise InvalidDecision("a change to the price needs a reason")

        premium = _adjusted(suggested_premium, adjustment)

    sst, total = totals(premium)
    return Offer(
        action=action, rule_version=RULE_VERSION,
        reason_code=reason_code,
        reason=REASONS[reason_code] if reason_code else None,
        note=note, conditions=conditions,
        suggested_premium=suggested_premium, adjustment=adjustment,
        premium=premium, sst=sst, stamp_duty=STAMP_DUTY,
        total_payable=total,
    )
