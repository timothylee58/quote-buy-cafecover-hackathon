"""The form, answer validation and reviewer guide share one set of choices."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import tariff as t
from . import underwriting as uw

BUSINESSES = {"cafe": "Café", "bakery": "Bakery", "restaurant": "Restaurant"}
LOCATIONS = {
    "mall": "Shopping mall", "standalone": "Standalone building", "kiosk": "Kiosk",
    "shop_lot": "Shop lot", "food_court": "Food court",
}
MATERIALS = {"brick": "Brick or concrete", "mixed": "Mixed", "timber": "Timber or attap"}
COOKING = {"none": "No cooking", "no_fryer": "Cooking without a deep fryer",
           "deep_fryer": "Cooking with a deep fryer"}
EQUIPMENT = {"extinguisher": "Fire extinguisher", "fire_alarm": "Fire alarm",
             "sprinklers": "Sprinklers", "hood_suppression": "Hood suppression"}

# In display order. A single cooking choice rules out contradictory fryer answers.
QUESTIONS = {
    "business_type": {"label": "Business type", "choices": BUSINESSES},
    "location": {"label": "Where is your business located?", "choices": LOCATIONS},
    "construction": {"label": "Building material", "choices": MATERIALS},
    "building_age_years": {"label": "Building age", "unit": "years", "min": 0},
    "cooking": {"label": "What cooking happens on your premises?", "choices": COOKING},
    "safety_equipment": {"label": "Fire safety equipment", "choices": EQUIPMENT, "multiple": True},
    "staff_count": {"label": "Number of staff", "min": 1},
    "annual_revenue": {"label": "Yearly revenue", "unit": "RM", "min": 0},
    "sum_insured": {"label": "Value of equipment and stock", "unit": "RM", "min": 0.01},
    "claims_last_3_years": {"label": "Claims in the last 3 years", "min": 0},
}


class Questionnaire(BaseModel):
    """A tariff request must be complete. Empty safety equipment is explicit."""

    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    business_type: str
    location: str
    construction: str
    building_age_years: int = Field(ge=0)
    cooking: str
    safety_equipment: list[str]
    staff_count: int = Field(ge=1, le=2**53 - 1)
    annual_revenue: float = Field(ge=0)
    sum_insured: float = Field(gt=0)
    claims_last_3_years: int = Field(ge=0)

    @field_validator("business_type", "location", "construction", "cooking")
    @classmethod
    def choice(cls, value, info):
        value = value.strip().lower().replace("é", "e")
        if value not in QUESTIONS[info.field_name]["choices"]:
            raise ValueError(f"Choose a valid option for {QUESTIONS[info.field_name]['label']}")
        return value

    @field_validator("safety_equipment")
    @classmethod
    def safety(cls, values):
        if any(item not in EQUIPMENT for item in values):
            raise ValueError("Choose valid fire safety equipment or none")
        return list(dict.fromkeys(values))

    @field_validator("sum_insured", "annual_revenue")
    @classmethod
    def currency(cls, amount):
        if amount > (2**53 - 1) / 100 or Decimal(str(amount)).as_tuple().exponent < -2:
            raise ValueError("Enter a ringgit amount precise to the sen")
        return amount


def guide() -> dict:
    """Expose demo thresholds and controls using the same constants as the engine."""
    return {
        "rule_version": t.RULE_VERSION,
        "questions": QUESTIONS,
        "rates": {key: t.BASE_RATES[code] for key, code in t.CONSTRUCTION.items()},
        "location": t.LOCATION, "cooking": t.COOKING, "equipment": t.SAFETY,
        "safety_cap": t.SAFETY_DISCOUNT_CAP,
        "staff_bands": t.STAFF_BANDS, "revenue_bands": t.REVENUE_BANDS,
        "age_bands": t.AGE_BANDS, "claims": t.CLAIMS_BANDS,
        "minimum": t.MIN_PREMIUM, "sst": t.SST_RATE, "stamp_duty": t.STAMP_DUTY,
        "referrals": {
            "REVENUE_TOO_LARGE": f"Yearly revenue of RM{t.REVENUE_REFER_FROM:,.0f} or more",
            "TOO_MANY_STAFF": f"{t.STAFF_REFER_FROM} or more staff",
            "OUTSIDE_TARIFF_RATING": f"Equipment and stock worth RM{t.SUM_INSURED_REFER_FROM:,.0f} or more (manual rate)",
            "CLAIMS_PATTERN": f"{t.CLAIMS_REFER_FROM} or more claims in the last 3 years",
            "FRYER_AND_TIMBER": "Deep fryer in a timber or attap building",
            "OLD_AND_UNPROTECTED": f"Building over {t.BUILDING_OLD_FROM} years old with no fire safety equipment",
            "TOO_MANY_RISKS": f"Combined increases above {t.COMBINED_INCREASE_LIMIT:.0%}, before discounts",
        },
        "reasons": uw.REASONS, "conditions": uw.CONDITIONS,
        "min_adjustment": uw.MAX_DISCOUNT, "max_adjustment": uw.MAX_LOADING,
        "valid_days": uw.OFFER_VALID_DAYS, "due_days": uw.PREMIUM_DUE_DAYS,
    }
