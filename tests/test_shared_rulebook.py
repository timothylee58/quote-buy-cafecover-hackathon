"""The shared rulebook, run against this implementation.

`fixtures/rulebook_cases.json` was written by Timothy for the Node
implementation on feat/cafe-cover-quote-and-buy. Both implementations run the
same cases, so the fixtures are the contract and neither codebase is the
authority on what the rules mean.

This earned its place immediately: of the seven cases, six agreed and one did
not. Ours priced a café whose fryer question had never been answered, because
`has_fryer` defaulted to False. His refused it. He was right, and the default
is gone - see the note in pricing._clean.
"""

import json
import pathlib

import pytest

from app.pricing import InvalidAnswers, assess

FIXTURES = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "rulebook_cases.json"
RULEBOOK = json.loads(FIXTURES.read_text(encoding="utf-8"))

# The two implementations name things differently. Mapping them here, rather
# than renaming either side's fields, keeps the fixtures neutral.
FIELD = {
    "buildingType": "building_type",
    "staffCount": "staff_count",
    "hasFryer": "has_fryer",
    "annualRevenue": "annual_revenue",
}
OUTCOME = {"QUOTE": "quoted", "REFER": "referred"}


def ids(case):
    return case["id"]


@pytest.mark.parametrize("case", RULEBOOK["cases"], ids=ids)
def test_the_shared_rulebook(case):
    answers = {FIELD[k]: v for k, v in case["answers"].items()}
    expect = case["expect"]

    if expect["outcome"] == "error":
        with pytest.raises(InvalidAnswers) as caught:
            assess(answers)
        assert expect["errorContains"].lower() in str(caught.value).lower()
        return

    got = assess(answers)
    assert OUTCOME[got.outcome] == expect["outcome"]

    if expect["outcome"] == "quoted":
        assert got.price == expect["premium"]
    else:
        assert got.price is None, "a referred quote must carry no price"
        assert got.referral_reasons


def test_the_fixtures_cover_both_outcomes_and_a_refusal():
    """If someone trims the fixtures down, this notices."""
    outcomes = {c["expect"]["outcome"] for c in RULEBOOK["cases"]}
    assert {"quoted", "referred", "error"} <= outcomes
