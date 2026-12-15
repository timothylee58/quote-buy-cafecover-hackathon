"""The free-text extraction: what it fills in, and what it refuses to guess.

The boundary these tests defend: the model may fill the form, and may not
decide anything. Everything it returns is a suggestion the customer sees and
can change before the rules ever run.
"""

import sys
import types

import pytest

from app import extract


def test_a_clean_extraction():
    answers = extract.parse_extraction(
        '{"building_type": "wood", "staff_count": 3,'
        ' "has_fryer": true, "annual_revenue": 400000}'
    )
    assert answers == {
        "building_type": "wood", "staff_count": 3,
        "has_fryer": True, "annual_revenue": 400000.0,
    }


def test_a_code_fence_is_stripped():
    answers = extract.parse_extraction(
        'Sure!\n```json\n{"staff_count": 5}\n```\nHope that helps.'
    )
    assert answers == {"staff_count": 5}


def test_fields_it_was_not_told_are_left_out_not_guessed():
    """The important one. A missing answer must come back missing, so the
    customer sees a blank and fills it, rather than a confident wrong value
    they might not check."""
    answers = extract.parse_extraction('{"has_fryer": true}')
    assert answers == {"has_fryer": True}
    assert "building_type" not in answers
    assert "staff_count" not in answers


@pytest.mark.parametrize("bad", [
    '{"building_type": "straw"}',          # not a building we price
    '{"staff_count": "a few"}',            # not a number
    '{"staff_count": -2}',                 # impossible
    '{"annual_revenue": "lots"}',
    '{"annual_revenue": -100}',
])
def test_unusable_values_are_dropped_rather_than_corrected(bad):
    assert extract.parse_extraction(bad) == {}


def test_prose_instead_of_json_is_not_a_crash():
    """A model that ignores the instruction costs the customer nothing: they
    get an empty form, which is where they started."""
    assert extract.parse_extraction("I'm sorry, I can't help with that.") == {}
    assert extract.parse_extraction("") == {}
    assert extract.parse_extraction(None) == {}


def test_a_single_object_wrapped_in_an_array_is_unwrapped():
    """Written the other way round first, asserting a refusal. Models do
    return `[{...}]` when asked for one object, and digging the object out is
    more useful than throwing the extraction away - a human checks every field
    before it is priced, so the downside is nil. The test changed, not the
    code. The same decision was made in the triage parser, and the two behave
    the same way on purpose."""
    assert extract.parse_extraction('[{"staff_count": 3}]') == {"staff_count": 3}


def test_yes_and_no_are_read_as_booleans():
    assert extract.parse_extraction('{"has_fryer": "yes"}') == {"has_fryer": True}
    assert extract.parse_extraction('{"has_fryer": "no"}') == {"has_fryer": False}
    assert extract.parse_extraction('{"has_fryer": "maybe"}') == {}


def test_no_api_key_means_the_feature_is_simply_unavailable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = extract.extract_answers("a small bakery")
    assert result["answers"] == {}
    assert set(result["missing"]) == set(extract.FIELDS)
    assert result["model"] == "stub"


def _fake_gemini(monkeypatch, output):
    class FakeInteractions:
        def __init__(self): self.seen = {}
        def create(self, **body):
            self.seen = body
            return types.SimpleNamespace(output_text=output)

    interactions = FakeInteractions()

    class FakeClient:
        def __init__(self, api_key=None): self.interactions = interactions

    genai_module = types.ModuleType("google.genai")
    genai_module.Client = FakeClient
    google_pkg = types.ModuleType("google")
    google_pkg.genai = genai_module
    monkeypatch.setitem(sys.modules, "google", google_pkg)
    monkeypatch.setitem(sys.modules, "google.genai", genai_module)
    return interactions


def test_end_to_end_through_the_provider(monkeypatch):
    fake = _fake_gemini(monkeypatch, '{"staff_count": 3, "has_fryer": true}')
    monkeypatch.setenv("GEMINI_API_KEY", "fake")

    result = extract.extract_answers("a small bakery with three staff and a fryer")

    assert result["answers"] == {"staff_count": 3, "has_fryer": True}
    assert set(result["missing"]) == {"building_type", "annual_revenue"}
    assert "do NOT guess" in fake.seen["input"]
    assert "a small bakery" in fake.seen["input"]


def test_the_endpoint_never_fails_the_customer(client, monkeypatch):
    """A model that is down must degrade to "fill it in yourself", not to an
    error page - the form works perfectly well without it."""
    def boom(_):
        raise RuntimeError("provider exploded")
    monkeypatch.setattr(extract, "extract_answers", boom)

    res = client.post("/api/extract", json={"text": "a café"})
    assert res.status_code == 200
    assert res.json()["answers"] == {}
    assert "yourself" in res.json()["note"]


def test_extraction_never_prices_anything(client, monkeypatch):
    """The boundary, asserted: the extract endpoint writes no quote."""
    monkeypatch.setattr(extract, "extract_answers",
                        lambda _: {"answers": {"staff_count": 3}, "missing": [], "model": "fake"})
    client.post("/api/extract", json={"text": "a café with three staff"})
    assert client.get("/api/quotes").json()["quotes"] == []
