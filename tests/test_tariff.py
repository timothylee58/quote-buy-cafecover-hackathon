"""The tariff engine, checked against the three worked examples and the two
QA tables in the brief.

The worked examples matter most: they are arithmetic someone else did by
hand, so if our code agrees with all three to the sen, the model is right
rather than merely self-consistent.
"""

import pytest

from app.tariff import (
    COMBINED_INCREASE_LIMIT,
    MIN_PREMIUM,
    STAMP_DUTY,
    Assessment,
    InvalidAnswers,
    assess,
)


def answers(**over):
    """A plain brick cafe that prices instantly. Override one thing at a time
    so each test says exactly what it is testing."""
    base = {
        "construction": "brick", "location": "standalone", "cooking": "none",
        "staff_count": 4, "building_age_years": 5, "claims_last_3_years": 1,
        "annual_revenue": 250_000, "sum_insured": 500_000,
        "safety_equipment": [],
    }
    return {**base, **over}


def codes(a: Assessment):
    return [r.code for r in a.referrals]


# --- The three worked examples --------------------------------------------

def test_example_a_mias_cafe():
    """Brick shop lot, RM80k insured, cooking without a fryer, extinguisher
    and alarm, 4 staff, RM250k revenue, no claims.
    0.137% x 80,000 = 109.60; +10 +10 -10 -5 = +5%; 109.60 x 1.05 = 115.08."""
    got = assess(answers(
        construction="brick", location="shop_lot", cooking="no_fryer",
        staff_count=4, building_age_years=5, claims_last_3_years=0,
        annual_revenue=250_000, sum_insured=80_000,
        safety_equipment=["extinguisher", "fire_alarm"],
    ))
    assert got.outcome == "QUOTE"
    assert got.gross_premium == 109.60
    assert got.increases == pytest.approx(0.20)
    assert got.discounts == pytest.approx(0.15)
    assert got.premium == 115.08
    assert got.sst == 9.21
    assert got.total_payable == 134.29


def test_example_b_bakery_exactly_at_the_limit():
    """Mixed construction, RM200k insured, over 30 years, deep fryer, 8 staff,
    RM600k revenue, 1 claim, extinguisher and hood suppression.
    Increases are exactly +100%, which is allowed - it is "more than" that
    refers. 0.171% x 200,000 = 342.00; +100 -15 = +85%; 342 x 1.85 = 632.70."""
    got = assess(answers(
        construction="mixed", location="standalone", cooking="deep_fryer",
        staff_count=8, building_age_years=35, claims_last_3_years=1,
        annual_revenue=600_000, sum_insured=200_000,
        safety_equipment=["extinguisher", "hood_suppression"],
    ))
    assert got.outcome == "QUOTE", "exactly +100% must still price"
    assert got.gross_premium == 342.00
    assert got.increases == pytest.approx(1.00)
    assert got.discounts == pytest.approx(0.15)
    assert got.premium == 632.70
    assert got.sst == 50.62
    assert got.total_payable == 693.32


def test_example_c_restaurant_is_referred_twice_over():
    """Timber shop lot, over 30 years, deep fryer, 20 staff, RM1.5m revenue,
    RM500k insured, extinguisher, no claims. Fryer-in-timber AND more than
    +100% of loadings. The suggested price is still computed, for the
    underwriter: 0.206% x 500,000 = 1,030.00; +115 -10 = +105%; = 2,111.50."""
    got = assess(answers(
        construction="timber", location="shop_lot", cooking="deep_fryer",
        staff_count=20, building_age_years=35, claims_last_3_years=0,
        annual_revenue=1_500_000, sum_insured=500_000,
        safety_equipment=["extinguisher"],
    ))
    assert got.outcome == "REFER"
    assert set(codes(got)) == {"FRYER_AND_TIMBER", "TOO_MANY_RISKS"}
    assert got.increases == pytest.approx(1.15)
    assert got.discounts == pytest.approx(0.10)
    assert got.gross_premium == 1030.00
    assert got.premium == 2111.50, "the underwriter still needs a starting number"


# --- QA table: when does a case go to the underwriter? ---------------------

@pytest.mark.parametrize("revenue, referred", [
    (2_999_999, False), (3_000_000, True),
])
def test_revenue_boundary(revenue, referred):
    got = assess(answers(annual_revenue=revenue))
    assert ("REVENUE_TOO_LARGE" in codes(got)) is referred


@pytest.mark.parametrize("staff, referred", [(29, False), (30, True)])
def test_staff_boundary(staff, referred):
    got = assess(answers(staff_count=staff))
    assert ("TOO_MANY_STAFF" in codes(got)) is referred


@pytest.mark.parametrize("insured, referred", [
    (9_999_999, False), (10_000_000, True),
])
def test_sum_insured_boundary(insured, referred):
    got = assess(answers(sum_insured=insured))
    assert ("OUTSIDE_TARIFF_RATING" in codes(got)) is referred


@pytest.mark.parametrize("claims, referred", [(1, False), (2, True)])
def test_claims_boundary(claims, referred):
    got = assess(answers(claims_last_3_years=claims))
    assert ("CLAIMS_PATTERN" in codes(got)) is referred


def test_combined_increases_boundary():
    """Exactly +100% prices; a single percentage point more refers."""
    at_limit = assess(answers(
        construction="mixed", location="standalone", cooking="deep_fryer",
        staff_count=8, building_age_years=35, claims_last_3_years=1,
        annual_revenue=600_000,
    ))
    assert at_limit.increases == pytest.approx(COMBINED_INCREASE_LIMIT)
    assert "TOO_MANY_RISKS" not in codes(at_limit)

    over = assess(answers(
        construction="mixed", location="shop_lot", cooking="deep_fryer",
        staff_count=8, building_age_years=35, claims_last_3_years=1,
        annual_revenue=600_000,
    ))
    assert over.increases > COMBINED_INCREASE_LIMIT
    assert "TOO_MANY_RISKS" in codes(over)


def test_a_sum_insured_over_the_tariff_carries_no_price_at_all():
    """Every other referral still gets a suggested price. This one cannot:
    there is no tariff rate for it, so the underwriter sets one."""
    got = assess(answers(sum_insured=12_000_000))
    assert got.outcome == "REFER"
    assert got.needs_manual_rate is True
    assert got.premium is None
    assert got.total_payable is None
    assert got.base_rate is None


def test_old_and_unprotected_needs_both_halves():
    old_bare = assess(answers(building_age_years=35, safety_equipment=[]))
    assert "OLD_AND_UNPROTECTED" in codes(old_bare)

    old_protected = assess(answers(building_age_years=35,
                                   safety_equipment=["extinguisher"]))
    assert "OLD_AND_UNPROTECTED" not in codes(old_protected)

    new_bare = assess(answers(building_age_years=5, safety_equipment=[]))
    assert "OLD_AND_UNPROTECTED" not in codes(new_bare)


def test_a_fryer_without_hood_suppression_is_not_referred():
    """Stated explicitly in the brief: it simply misses the discount."""
    got = assess(answers(cooking="deep_fryer", construction="brick"))
    assert got.outcome == "QUOTE"
    assert codes(got) == []


def test_every_reason_that_applies_is_reported():
    got = assess(answers(
        construction="timber", cooking="deep_fryer", staff_count=40,
        annual_revenue=5_000_000, claims_last_3_years=3, building_age_years=40,
        safety_equipment=[],
    ))
    assert set(codes(got)) >= {
        "REVENUE_TOO_LARGE", "TOO_MANY_STAFF", "CLAIMS_PATTERN",
        "FRYER_AND_TIMBER", "OLD_AND_UNPROTECTED", "TOO_MANY_RISKS",
    }


# --- Rated questions -------------------------------------------------------

@pytest.mark.parametrize("construction, rate", [
    ("brick", 0.00137), ("mixed", 0.00171), ("timber", 0.00206),
])
def test_the_construction_class_sets_the_rate(construction, rate):
    got = assess(answers(construction=construction, sum_insured=100_000))
    assert got.base_rate == rate
    assert got.gross_premium == round(100_000 * rate, 2)


@pytest.mark.parametrize("years, pct", [(0, 0.0), (9, 0.0), (10, 0.15), (30, 0.15), (31, 0.30)])
def test_building_age_bands(years, pct):
    got = assess(answers(building_age_years=years, safety_equipment=["extinguisher"]))
    assert sum(f.percent for f in got.factors if f.code == "AGE") == pytest.approx(pct)


@pytest.mark.parametrize("staff, pct", [(1, 0.0), (4, 0.0), (5, 0.10), (14, 0.10), (15, 0.20), (29, 0.20)])
def test_staff_bands(staff, pct):
    got = assess(answers(staff_count=staff))
    assert sum(f.percent for f in got.factors if f.code == "STAFF") == pytest.approx(pct)


@pytest.mark.parametrize("revenue, pct", [
    (0, 0.0), (299_999, 0.0), (300_000, 0.10), (999_999, 0.10),
    (1_000_000, 0.20), (2_999_999, 0.20),
])
def test_revenue_bands(revenue, pct):
    got = assess(answers(annual_revenue=revenue))
    assert sum(f.percent for f in got.factors if f.code == "REVENUE") == pytest.approx(pct)


def test_safety_discounts_are_capped_as_a_group():
    """Sprinklers alone reach the cap. Adding more must not go past it."""
    everything = assess(answers(
        safety_equipment=["sprinklers", "extinguisher", "fire_alarm", "hood_suppression"],
    ))
    safety = sum(f.percent for f in everything.factors if f.code.startswith("SAFETY"))
    assert safety == pytest.approx(-0.30)


def test_claims_cut_the_price_only_when_there_are_none():
    assert assess(answers(claims_last_3_years=0)).discounts == pytest.approx(0.05)
    one = assess(answers(claims_last_3_years=1))
    assert sum(f.percent for f in one.factors if f.code == "CLAIMS") == pytest.approx(0.15)


# --- Money -----------------------------------------------------------------

def test_the_minimum_premium_applies_before_tax():
    got = assess(answers(sum_insured=1_000, claims_last_3_years=0))
    assert got.minimum_applied is True
    assert got.premium == MIN_PREMIUM
    assert got.sst == round(MIN_PREMIUM * 0.08, 2)
    assert got.total_payable == round(MIN_PREMIUM + got.sst + STAMP_DUTY, 2)


def test_tax_and_duty_are_on_top_of_the_premium():
    got = assess(answers(sum_insured=1_000_000, claims_last_3_years=1))
    assert got.sst == round(got.premium * 0.08, 2)
    assert got.stamp_duty == 10.0
    assert got.total_payable == round(got.premium + got.sst + 10.0, 2)


# --- Refusals, which are not referrals ------------------------------------

@pytest.mark.parametrize("bad", [
    {"construction": "straw"},
    {"construction": None},
    {"location": "space station"},
    {"cooking": "microwave"},
    {"staff_count": 0},          # a cafe with nobody in it
    {"staff_count": -3},
    {"staff_count": "a few"},
    {"annual_revenue": -1},
    {"sum_insured": 0},
    {"sum_insured": -5},
    {"building_age_years": -2},
    {"claims_last_3_years": -1},
    {"safety_equipment": ["forcefield"]},
])
def test_unusable_answers_are_rejected_not_referred(bad):
    with pytest.raises(InvalidAnswers):
        assess(answers(**bad))


@pytest.mark.parametrize("missing", [
    "construction", "location", "cooking", "staff_count",
    "building_age_years", "claims_last_3_years", "annual_revenue", "sum_insured",
])
def test_an_unanswered_question_is_refused_not_assumed(missing):
    """The lesson from has_fryer, kept: no question gets a default."""
    a = answers()
    del a[missing]
    with pytest.raises(InvalidAnswers):
        assess(a)


def test_every_assessment_carries_the_rule_version():
    assert assess(answers()).rule_version.startswith("MY-")
