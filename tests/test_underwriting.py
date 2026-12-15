"""The underwriter's limits, and the brief's QA table for them."""

import pytest

from app.underwriting import (
    MAX_DISCOUNT,
    MAX_LOADING,
    InvalidDecision,
    allowed_range,
    decide,
)

SUGGESTED = 2111.50          # Restaurant C, from the tariff engine


def test_the_worked_example_offer():
    """+20% for unusual cooking, with a hood-suppression condition.
    2111.50 x 1.20 = 2533.80, + 8% SST 202.70 + RM10 = 2746.50."""
    offer = decide(
        action="conditions", suggested_premium=SUGGESTED, adjustment=0.20,
        reason_code="UNUSUAL_COOKING", conditions=["HOOD_SUPPRESSION"],
        note="Loaded for the fryer in a timber shop lot.",
    )
    assert offer.premium == 2533.80
    assert offer.sst == 202.70
    assert offer.total_payable == 2746.50
    assert offer.conditions == ["HOOD_SUPPRESSION"]
    assert offer.valid_days == 30


def test_the_allowed_range_is_shown_before_deciding():
    low, high = allowed_range(SUGGESTED)
    assert (low, high) == (1478.05, 4223.00)


# --- QA table --------------------------------------------------------------

@pytest.mark.parametrize("adjustment, allowed", [
    (MAX_DISCOUNT, True),        # exactly -30%
    (-0.3001, False),
    (MAX_LOADING, True),         # exactly +100%
    (1.0001, False),
    (-0.5, False),
    (2.0, False),
])
def test_the_adjustment_limits_are_inclusive(adjustment, allowed):
    call = {"action": "adjust", "suggested_premium": SUGGESTED,
            "adjustment": adjustment, "reason_code": "HOUSEKEEPING",
            "note": "Checked on site."}
    if allowed:
        assert decide(**call).premium == round(SUGGESTED * (1 + adjustment), 2)
    else:
        with pytest.raises(InvalidDecision, match="outside what an underwriter"):
            decide(**call)


def test_a_change_without_a_reason_is_refused():
    with pytest.raises(InvalidDecision, match="needs a reason"):
        decide(action="adjust", suggested_premium=SUGGESTED, adjustment=0.15,
               note="Felt about right.")


def test_every_decision_needs_a_note():
    with pytest.raises(InvalidDecision, match="note is required"):
        decide(action="accept", suggested_premium=SUGGESTED, note="   ")


def test_a_case_with_no_suggested_price_needs_a_rate():
    """Sum insured of RM10m or more: individually rated."""
    with pytest.raises(InvalidDecision, match="a rate must be entered"):
        decide(action="adjust", adjustment=0.1, reason_code="OTHER",
               note="Large risk.")

    offer = decide(action="accept", manual_premium=18_400.0,
                   note="Rated individually against the schedule.")
    assert offer.premium == 18_400.0
    assert offer.total_payable == round(18_400.0 * 1.08 + 10, 2)


def test_a_priced_case_cannot_be_re_priced_from_scratch():
    with pytest.raises(InvalidDecision, match="adjusted, not re-priced"):
        decide(action="adjust", suggested_premium=SUGGESTED,
               manual_premium=900.0, note="Preferred my own number.")


def test_plain_acceptance_means_the_price_stands():
    offer = decide(action="accept", suggested_premium=SUGGESTED,
                   note="Risk reads as priced.")
    assert offer.premium == SUGGESTED
    assert offer.adjustment == 0.0
    assert offer.reason_code is None

    with pytest.raises(InvalidDecision, match="not a plain acceptance"):
        decide(action="accept", suggested_premium=SUGGESTED, adjustment=0.1,
               reason_code="HOUSEKEEPING", note="Nudged it up.")


def test_conditions_must_be_real_and_present():
    with pytest.raises(InvalidDecision, match="at least one condition"):
        decide(action="conditions", suggested_premium=SUGGESTED,
               note="Conditional.", conditions=[])

    with pytest.raises(InvalidDecision, match="not recognised"):
        decide(action="accept", suggested_premium=SUGGESTED,
               note="Conditional.", conditions=["FIT_A_MOAT"])


def test_declining_still_needs_a_reason_and_a_note():
    offer = decide(action="decline", reason_code="LARGE_CLAIMS",
                   note="Three fires in two years.")
    assert offer.declined is True
    assert offer.premium is None
    assert offer.reason == "Large past claims"

    with pytest.raises(InvalidDecision, match="still needs a reason"):
        decide(action="decline", note="No.")


def test_an_unknown_action_is_refused():
    with pytest.raises(InvalidDecision, match="action must be one of"):
        decide(action="maybe", suggested_premium=SUGGESTED, note="Hmm.")


def test_a_discount_is_a_reason_like_any_other():
    offer = decide(action="adjust", suggested_premium=SUGGESTED,
                   adjustment=-0.30, reason_code="GOOD_RISK_MANAGEMENT",
                   note="Sprinklers serviced, staff trained, spotless kitchen.")
    assert offer.premium == 1478.05
    assert offer.reason == "Good risk management (discount)"
