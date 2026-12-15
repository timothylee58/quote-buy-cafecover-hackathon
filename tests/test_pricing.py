"""Tests for the rules. No database, no HTTP - these run in milliseconds.

The cases come straight from the acceptance tests in the PRD: the worked
example, the wood-plus-fryer override, and the boundary at exactly RM1m.
"""

import pytest

from app import pricing


def cafe(**overrides):
    """A concrete café: brick, 3 staff, a fryer, RM400k revenue."""
    base = {
        "building_type": "brick",
        "staff_count": 3,
        "has_fryer": True,
        "annual_revenue": 400_000,
    }
    base.update(overrides)
    return base


# --- the worked example ---------------------------------------------------

def test_the_worked_example_prices_at_720():
    """RM600 base + RM120 fryer, 3 staff so no team loading."""
    result = pricing.assess(cafe())
    assert result.outcome == "QUOTE"
    assert result.price == 720.0
    assert [f.code for f in result.factors] == ["BASE", "FRYER"]


def test_the_same_quote_twice_is_the_same_price():
    """Reproducible: no randomness, no clock, no model in the pricing path."""
    assert pricing.assess(cafe()).price == pricing.assess(cafe()).price


# --- each factor on its own -----------------------------------------------

def test_base_only():
    result = pricing.assess(cafe(has_fryer=False))
    assert result.price == 600.0
    assert [f.code for f in result.factors] == ["BASE"]


def test_large_team_loading_applies_from_six():
    assert pricing.assess(cafe(has_fryer=False, staff_count=5)).price == 600.0
    assert pricing.assess(cafe(has_fryer=False, staff_count=6)).price == 680.0


def test_every_loading_at_once():
    assert pricing.assess(cafe(staff_count=10)).price == 800.0


# --- referral overrides pricing -------------------------------------------

def test_wood_plus_fryer_refers_and_carries_no_price():
    """The headline rule. Changing ONLY the building must stop the quote."""
    result = pricing.assess(cafe(building_type="wood"))
    assert result.outcome == "REFER"
    assert result.price is None
    assert "fryer" in result.referral_reasons[0].lower()


def test_wood_without_a_fryer_still_auto_quotes():
    """It is the combination that is risky, not the timber."""
    result = pricing.assess(cafe(building_type="wood", has_fryer=False))
    assert result.outcome == "QUOTE"
    assert result.price == 600.0


def test_exactly_one_million_still_auto_quotes():
    """The boundary, stated explicitly so nobody "tidies" it to >= later."""
    result = pricing.assess(cafe(has_fryer=False, annual_revenue=1_000_000))
    assert result.outcome == "QUOTE"


def test_one_ringgit_above_the_limit_refers():
    result = pricing.assess(cafe(has_fryer=False, annual_revenue=1_000_000.01))
    assert result.outcome == "REFER"


def test_two_reasons_are_both_reported():
    """An underwriter should see everything that triggered the referral, not
    just the first thing we happened to check."""
    result = pricing.assess(
        cafe(building_type="wood", annual_revenue=2_000_000)
    )
    assert len(result.referral_reasons) == 2


# --- bad input is refused, not priced -------------------------------------

@pytest.mark.parametrize("bad", [
    {"building_type": "straw"},
    {"staff_count": -1},
    {"staff_count": "three"},
    {"annual_revenue": -5},
    {"annual_revenue": "lots"},
])
def test_invalid_answers_are_rejected(bad):
    with pytest.raises(pricing.InvalidAnswers):
        pricing.assess(cafe(**bad))


def test_a_missing_answer_is_rejected():
    answers = cafe()
    del answers["annual_revenue"]
    with pytest.raises(pricing.InvalidAnswers):
        pricing.assess(answers)


# --- the version is recorded ----------------------------------------------

def test_every_assessment_carries_the_rule_version():
    """Stored on the quote, so a price given this morning can still be
    explained after the rules change this afternoon."""
    assert pricing.assess(cafe()).rule_version == pricing.RULE_VERSION
    assert pricing.assess(cafe(building_type="wood")).rule_version == pricing.RULE_VERSION
