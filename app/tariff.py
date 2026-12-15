"""Malaysian fire-tariff pricing for Cafe Cover.

premium = sum insured x base rate x (1 + increases - discounts)
then minimum premium, then 8% SST, then RM10 stamp duty.

The base rate comes from the construction class, the way the Malaysian fire
tariff prices a risk: rate x sum insured, by trade code and construction
class. Everything else is a percentage adjustment on top.

Two things worth knowing before reading on:

1. A suggested price is computed even for a referred case. The underwriter
   needs a starting number, and they adjust it rather than inventing one. The
   CUSTOMER is never shown it - that is the API's job, not this module's.
   The one exception is a sum insured of RM10m or more, which carries no
   suggested price at all: those are individually rated, so a human sets the
   rate from scratch.

2. The construction class and the discounts do NOT count toward the
   "too many risks combined" test. Only the increases do. A well-protected
   timber shop lot should not be pushed over the line by the discount that
   made it safer.

Figures marked ASSUMPTION are ours; the rest follow published Malaysian
sources (see docs/PRICING.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from math import isfinite

RULE_VERSION = "MY-2026-12-15.2"

def money(value: Decimal | float) -> float:
    """Round commercial amounts once, to the nearest sen."""
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def totals(premium: float) -> tuple[float, float]:
    sst = money(Decimal(str(premium)) * Decimal(str(SST_RATE)))
    return sst, money(premium + sst + STAMP_DUTY)


# --- The tariff ------------------------------------------------------------

# Class 1 is the Malaysian example rate. Classes 2 and 3 step up from it by
# 1.25x and 1.5x - ASSUMPTION: the tariff's own class tables are not public.
BASE_RATES = {
    "class_1": 0.00137,   # brick / concrete, non-combustible
    "class_2": 0.00171,   # mixed, e.g. concrete walls with a timber roof
    "class_3": 0.00206,   # timber / attap, the highest-rated class
}

CONSTRUCTION = {"brick": "class_1", "mixed": "class_2", "timber": "class_3"}

LOCATION = {           # Q2
    "mall": -0.10, "standalone": 0.0, "kiosk": 0.0,
    "shop_lot": 0.10, "food_court": 0.10,
}
COOKING = {"none": 0.0, "no_fryer": 0.10, "deep_fryer": 0.35}        # Q5
SAFETY = {             # Q6, each independent
    "extinguisher": -0.05, "fire_alarm": -0.05,
    "sprinklers": -0.30, "hood_suppression": -0.10,
}
SAFETY_DISCOUNT_CAP = 0.30

MIN_PREMIUM = 75.0
SST_RATE = 0.08
STAMP_DUTY = 10.0

# --- Referral thresholds ---------------------------------------------------

REVENUE_REFER_FROM = 3_000_000.0      # SME Corp: upper limit of a small business
STAFF_REFER_FROM = 30                 # SME Corp
SUM_INSURED_REFER_FROM = 10_000_000.0  # above tariff rating, individually rated
CLAIMS_REFER_FROM = 2                 # two in three years is a pattern
BUILDING_OLD_FROM = 30                # years
COMBINED_INCREASE_LIMIT = 1.00        # increases of more than +100% go to a human


@dataclass(frozen=True)
class Factor:
    code: str
    label: str
    percent: float      # +0.10 is a 10% loading, -0.05 a 5% discount


@dataclass(frozen=True)
class Referral:
    code: str
    reason: str


@dataclass(frozen=True)
class Assessment:
    outcome: str                    # "QUOTE" or "REFER"
    rule_version: str
    referrals: list[Referral] = field(default_factory=list)
    factors: list[Factor] = field(default_factory=list)

    construction_class: str | None = None
    base_rate: float | None = None
    sum_insured: float | None = None

    gross_premium: float | None = None      # sum insured x rate, before adjustment
    increases: float | None = None          # total loadings, as a fraction
    discounts: float | None = None          # total discounts, as a positive fraction
    premium: float | None = None            # after adjustment and minimum premium
    minimum_applied: bool = False
    sst: float | None = None
    stamp_duty: float | None = None
    total_payable: float | None = None

    # True when the underwriter must enter a rate because none can be suggested.
    needs_manual_rate: bool = False


class InvalidAnswers(ValueError):
    """The answers cannot be priced at all - not the same thing as a referral.

    A referral means "a person should decide this". This means "we cannot tell
    what you are asking". Negative revenue, no construction class, a fryer with
    no cooking: those are rejected, never referred.
    """


# --- Validation ------------------------------------------------------------

def _clean(a: dict) -> dict:
    def need(key):
        if key not in a or a[key] is None:
            raise InvalidAnswers(f"{key} must be answered")
        return a[key]

    construction = str(need("construction")).strip().lower()
    if construction not in CONSTRUCTION:
        raise InvalidAnswers(
            f"construction must be one of {', '.join(CONSTRUCTION)}")

    location = str(need("location")).strip().lower()
    if location not in LOCATION:
        raise InvalidAnswers(f"location must be one of {', '.join(LOCATION)}")

    cooking = str(need("cooking")).strip().lower()
    if cooking not in COOKING:
        raise InvalidAnswers(f"cooking must be one of {', '.join(COOKING)}")

    if "has_fryer" in a and a["has_fryer"] is not (cooking == "deep_fryer"):
        raise InvalidAnswers("The deep fryer answer contradicts the cooking choice")

    def whole(key, minimum=0):
        try:
            raw = need(key)
            if isinstance(raw, bool) or (isinstance(raw, float) and not raw.is_integer()):
                raise ValueError
            value = int(raw)
        except (TypeError, ValueError, OverflowError):
            raise InvalidAnswers(f"{key} must be a whole number") from None
        if value < minimum:
            raise InvalidAnswers(f"{key} cannot be less than {minimum}")
        return value

    def amount(key):
        try:
            raw = need(key)
            value = float(raw)
            if isinstance(raw, bool) or not isfinite(value):
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            raise InvalidAnswers(f"{key} must be a number") from None
        if value < 0:
            raise InvalidAnswers(f"{key} cannot be negative")
        return value

    staff = whole("staff_count", 1)      # a cafe with nobody in it is not a cafe
    building_age = whole("building_age_years")
    claims = whole("claims_last_3_years")
    revenue = amount("annual_revenue")
    sum_insured = amount("sum_insured")
    if sum_insured <= 0:
        raise InvalidAnswers("sum_insured must be more than zero")

    safety = need("safety_equipment")
    if not isinstance(safety, list):
        raise InvalidAnswers("safety_equipment must be a list")
    safety = [str(s).strip().lower() for s in safety]
    unknown = [s for s in safety if s not in SAFETY]
    if unknown:
        raise InvalidAnswers(f"safety_equipment not recognised: {', '.join(unknown)}")

    return {
        "construction": construction, "location": location, "cooking": cooking,
        "staff_count": staff, "building_age_years": building_age,
        "claims_last_3_years": claims, "annual_revenue": revenue,
        "sum_insured": sum_insured, "safety_equipment": sorted(set(safety)),
    }


# --- The rated questions ---------------------------------------------------

# Lower bounds are inclusive. Beyond the last instant band the brief uses
# a 30% loading for each oversized exposure, for the reviewer only.
STAFF_BANDS = [(1, 0.0), (5, 0.10), (15, 0.20), (STAFF_REFER_FROM, 0.30)]
REVENUE_BANDS = [(0, 0.0), (300_000, 0.10), (1_000_000, 0.20), (REVENUE_REFER_FROM, 0.30)]
CLAIMS_BANDS = [(0, -0.05), (1, 0.15)]
AGE_BANDS = [(0, 0.0), (10, 0.15), (BUILDING_OLD_FROM + 1, 0.30)]


def _band(value, bands):
    return next(pct for start, pct in reversed(bands) if value >= start)


def factors_for(a: dict) -> list[Factor]:
    """Every adjustment, loadings and discounts alike, in the order a reader
    would check them. The construction class is not here: it sets the base
    rate rather than adjusting it."""
    out: list[Factor] = []

    if (pct := LOCATION[a["location"]]) != 0:
        out.append(Factor("LOCATION", f"Located in a {a['location'].replace('_', ' ')}", pct))

    if (pct := _band(a["building_age_years"], AGE_BANDS)) != 0:
        out.append(Factor("AGE", f"Building is {a['building_age_years']} years old", pct))

    if (pct := COOKING[a["cooking"]]) != 0:
        label = "Cooking with a deep fryer" if a["cooking"] == "deep_fryer" else "Cooking, no deep fryer"
        out.append(Factor("COOKING", label, pct))

    if (pct := _band(a["staff_count"], STAFF_BANDS)) != 0:
        out.append(Factor("STAFF", f"{a['staff_count']} staff", pct))

    if (pct := _band(a["annual_revenue"], REVENUE_BANDS)) != 0:
        out.append(Factor("REVENUE", "Annual revenue band", pct))

    # Safety discounts, capped together. The cap is applied to the group so a
    # cafe with sprinklers and everything else cannot price below the floor.
    raw = sum(SAFETY[s] for s in a["safety_equipment"])
    if raw != 0:
        capped = max(raw, -SAFETY_DISCOUNT_CAP)
        for s in a["safety_equipment"]:
            out.append(Factor(f"SAFETY_{s.upper()}", s.replace("_", " ").capitalize(), SAFETY[s]))
        if capped != raw:
            # Add back the excess. Written as raw - capped first, which is
            # negative, and so DEEPENED the discount it was meant to clamp:
            # sprinklers plus everything else came to -70% instead of -30%.
            out.append(Factor("SAFETY_CAP",
                              f"Safety discounts capped at {int(SAFETY_DISCOUNT_CAP * 100)}%",
                              round(capped - raw, 10)))

    claims = a["claims_last_3_years"]
    label = {0: "No claims", 1: "One claim"}.get(claims, f"{claims} claims")
    out.append(Factor("CLAIMS", f"{label} in three years", _band(claims, CLAIMS_BANDS)))
    return out


def _totals(factors: list[Factor]) -> tuple[float, float]:
    """Increases and discounts, separately. They are kept apart because only
    the increases decide whether a case is too complicated to auto-price."""
    # The cap reverses part of a discount. It is never a risk loading.
    increases = sum(f.percent for f in factors if f.percent > 0 and f.code != "SAFETY_CAP")
    discounts = -sum(f.percent for f in factors if f.percent < 0 or f.code == "SAFETY_CAP")
    return round(increases, 10), round(discounts, 10)


# --- Referral --------------------------------------------------------------

def referrals_for(a: dict, increases: float) -> list[Referral]:
    out: list[Referral] = []

    if a["annual_revenue"] >= REVENUE_REFER_FROM:
        out.append(Referral("REVENUE_TOO_LARGE",
                            "Annual revenue of RM3 million or more is above the small-business limit."))
    if a["staff_count"] >= STAFF_REFER_FROM:
        out.append(Referral("TOO_MANY_STAFF",
                            "30 or more staff is above the small-business limit."))
    if a["sum_insured"] >= SUM_INSURED_REFER_FROM:
        out.append(Referral("OUTSIDE_TARIFF_RATING",
                            "A sum insured of RM10 million or more is rated individually, not by tariff."))
    if a["claims_last_3_years"] >= CLAIMS_REFER_FROM:
        out.append(Referral("CLAIMS_PATTERN",
                            "Two or more claims in three years is a pattern an underwriter should read."))
    if a["construction"] == "timber" and a["cooking"] == "deep_fryer":
        out.append(Referral("FRYER_AND_TIMBER",
                            "A deep fryer in a timber building is too risky to price automatically."))
    if a["building_age_years"] > BUILDING_OLD_FROM and not a["safety_equipment"]:
        out.append(Referral("OLD_AND_UNPROTECTED",
                            "A building over 30 years old with no safety equipment needs a human check."))
    if increases > COMBINED_INCREASE_LIMIT:
        out.append(Referral("TOO_MANY_RISKS",
                            "The loadings add up to more than +100%, so adding them up is no longer reliable."))
    return out


# --- The calculation -------------------------------------------------------

def assess(answers: dict) -> Assessment:
    a = _clean(answers)

    construction_class = CONSTRUCTION[a["construction"]]
    base_rate = BASE_RATES[construction_class]
    factors = factors_for(a)
    increases, discounts = _totals(factors)
    referrals = referrals_for(a, increases)

    # Individually rated: there is no tariff rate to suggest, so no price at
    # all. The underwriter enters the rate themselves.
    if any(r.code == "OUTSIDE_TARIFF_RATING" for r in referrals):
        return Assessment(
            outcome="REFER", rule_version=RULE_VERSION, referrals=referrals,
            factors=factors, construction_class=construction_class,
            sum_insured=a["sum_insured"], increases=increases,
            discounts=discounts, needs_manual_rate=True,
        )

    gross = Decimal(str(a["sum_insured"])) * Decimal(str(base_rate))
    raw = gross * (1 + Decimal(str(increases)) - Decimal(str(discounts)))
    minimum_applied = raw < MIN_PREMIUM
    premium = money(max(raw, MIN_PREMIUM))
    sst, total = totals(premium)

    return Assessment(
        outcome="REFER" if referrals else "QUOTE",
        rule_version=RULE_VERSION,
        referrals=referrals, factors=factors,
        construction_class=construction_class, base_rate=base_rate,
        sum_insured=a["sum_insured"], gross_premium=money(gross),
        increases=increases, discounts=discounts,
        premium=premium, minimum_applied=minimum_applied,
        sst=sst, stamp_duty=STAMP_DUTY, total_payable=total,
    )
