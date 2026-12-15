"""Free-text -> questionnaire. Model assistance for the form and private review.

Mia types "a small bakery with three staff and a deep fryer" and the four
fields fill themselves in. She then reads them, corrects anything wrong, and
submits - at which point the ordinary rules price it.

What this deliberately does NOT do:

- It does not set a price.
- It does not decide a referral.
- It does not write to the database.

It returns a partial set of answers and a list of what it could not find. A
human confirms every field before anything is priced, so the worst a bad
extraction can do is waste a correction. That boundary is the whole reason
this is safe to ship: the model is a typing shortcut, not a decision-maker.
"""

from __future__ import annotations

import json
import logging
import re

from pydantic import ValidationError

from . import llm
from .pricing import BUILDING_TYPES
from .questionnaire import QUESTIONS, Questionnaire

FIELDS = ("building_type", "staff_count", "has_fryer", "annual_revenue")

PROMPT = """You read a short description of a café and fill in an insurance
questionnaire from it.

Return ONLY a JSON object. Include a key only if the description actually says
so. Omit anything you are not told - do NOT guess, and do NOT use a default.

  "building_type":  one of {buildings}
  "staff_count":    whole number of staff
  "has_fryer":      true or false, for a deep fryer on the premises
  "annual_revenue": yearly revenue as a plain number, no currency symbol

"A few staff" is not a number: omit staff_count. "RM1.2 million" is 1200000.
A kitchen is not a deep fryer unless a fryer is mentioned.

No markdown, no code fence, no text outside the JSON object.
"""


def _as_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "yes", "y"):
        return True
    if isinstance(value, str) and value.strip().lower() in ("false", "no", "n"):
        return False
    return None


def parse_extraction(text: str, *, full=False) -> dict:
    """Pull answers out of whatever the model said, keeping only fields that
    are present AND valid. An unusable value is dropped, not corrected - the
    human is going to see the gap and fill it."""
    candidate = (text or "").strip()

    fenced = re.search(r"```(?:json)?\s*(.*?)```", candidate, re.DOTALL)
    if fenced:
        candidate = fenced.group(1).strip()
    else:
        braced = re.search(r"\{.*\}", candidate, re.DOTALL)
        if braced:
            candidate = braced.group(0)

    try:
        data = json.loads(candidate)
    except (json.JSONDecodeError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}

    if full:
        # Only return recognised, valid suggestions. Missing fields stay blank.
        proposed = {k: data[k] for k in QUESTIONS if k in data}
        for key, value in proposed.items():
            if isinstance(value, str):
                proposed[key] = value.strip().lower().replace("é", "e")
        try:
            return Questionnaire.model_validate(proposed).model_dump()
        except ValidationError as exc:
            for error in exc.errors():
                proposed.pop(error["loc"][0], None)
            return proposed

    answers: dict = {}

    building = str(data.get("building_type", "")).strip().lower()
    if building in BUILDING_TYPES:
        answers["building_type"] = building

    if "staff_count" in data:
        try:
            staff = int(data["staff_count"])
            if staff >= 0:
                answers["staff_count"] = staff
        except (TypeError, ValueError):
            pass

    fryer = _as_bool(data.get("has_fryer"))
    if fryer is not None:
        answers["has_fryer"] = fryer

    if "annual_revenue" in data:
        try:
            revenue = float(data["annual_revenue"])
            if revenue >= 0:
                answers["annual_revenue"] = revenue
        except (TypeError, ValueError):
            pass

    return answers


def extract_answers(description: str, *, full=False) -> dict:
    """Returns {"answers": {...}, "missing": [...], "model": "..."}.

    Never raises on a bad extraction: an empty answer set with everything
    listed as missing is a perfectly good outcome - the customer just fills
    the form in themselves, which is what they would have done anyway.
    """
    fields = QUESTIONS if full else FIELDS
    provider = llm.active_provider()
    if provider == "stub":
        # No key: the feature is simply unavailable. The form still works.
        return {"answers": {}, "missing": list(fields), "model": "stub",
                "note": "No API key set, so the form was not filled in."}

    backend = {"claude": llm._claude_raw, "gemini": llm._gemini_raw}[provider]
    if full:
        prompt = (
            "Fill only explicitly described answers. Return a JSON object using field names "
            "and choice keys from this questionnaire. Omit unknowns. Use an array for "
            "safety_equipment, empty only if explicitly none. Use numbers for amounts in RM "
            "and whole numbers for counts. No cooking is distinct from cooking without a "
            "fryer. Do not give prices or decisions. " + json.dumps(QUESTIONS)
        )
    else:
        prompt = PROMPT.format(buildings=", ".join(BUILDING_TYPES))

    model_used = None
    last = None
    for model in llm.model_chain():
        try:
            text = backend(prompt + "\n\nThe description:\n" + description, model)
            model_used = model
            break
        except BaseException as exc:
            if not llm._is_transient(exc):
                raise
            last = exc
    else:
        raise last

    answers = parse_extraction(text, full=full)
    return {
        "answers": answers,
        "missing": [f for f in fields if f not in answers],
        "model": model_used,
    }


def describe(text):
    try:
        result = extract_answers(text, full=True)
        if result["answers"]:
            return result
    except Exception as exc:  # noqa: BLE001 - provider errors must leave manual entry available
        logging.getLogger(__name__).warning("Autofill unavailable (%s)", type(exc).__name__)
    # No inferred defaults. The customer still confirms each field.
    answers = {}
    business = re.search(r"\b(cafe|bakery|restaurant)\b", text.lower().replace("é", "e"))
    if business:
        answers["business_type"] = business[1]
    staff = re.search(r"\b([1-9]\d{0,5})\s+(staff|employees|workers)\b", text, re.IGNORECASE)
    if staff:
        answers["staff_count"] = int(staff[1])
    return {"answers": answers, "missing": [k for k in QUESTIONS if k not in answers],
            "model": "local", "note": "AI unavailable. Check the details or fill in the form manually."}


def suggest(q):
    reasons = q["referral_reasons"]
    provider = llm.active_provider()
    if provider != "stub":
        prompt = ("Write one short internal underwriting review prompt about a possible increase. "
                  "Use only these risk facts. Avoid double counting factors already priced. "
                  "No amounts, recommendations to approve, or customer-facing text. "
                  + json.dumps({"triggers": reasons, "answers": q.get("answers"),
                                "priced": q.get("assessment", {}).get("factors")}))
        try:
            backend = {"gemini": llm._gemini_raw, "claude": llm._claude_raw}[provider]
            text = backend(prompt, llm.active_model()).strip()
            if text:
                return {"source": "AI suggestion", "text": text[:600]}
        except Exception as exc:  # noqa: BLE001 - optional reviewer tool
            logging.getLogger(__name__).warning("Suggestion unavailable (%s)", type(exc).__name__)
    return {"source": "Rule-based review", "text": " ".join(reasons) +
            " Check for exposure beyond what the quoted factors already cover before increasing the premium."}
