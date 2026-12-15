"""End-to-end coverage of tariff requests, internal pricing and customer consent."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from app import db, extract, tariff
from app.questionnaire import QUESTIONS

EXAMPLES = json.loads((Path(__file__).parents[1] / "fixtures/tariff_cases.json").read_text())
CAFE, BAKERY, RESTAURANT, MANUAL = [example["answers"] for example in EXAMPLES]
CONDITIONAL = {
    "action": "conditions", "adjustment": 0.20, "reason_code": "UNUSUAL_COOKING",
    "conditions": ["HOOD_SUPPRESSION"], "note": "Install hood suppression within 60 days.",
    "actor": "Demo reviewer",
}


def create(client, answers=RESTAURANT):
    response = client.post("/api/quotes", json=answers)
    assert response.status_code == 201, response.text
    return response.json()


def test_form_and_guide_contract(client):
    guide = client.get("/api/rules").json()["tariff"]
    assert list(guide["questions"]) == [
        "business_type", "location", "construction", "building_age_years", "cooking",
        "safety_equipment", "staff_count", "annual_revenue", "sum_insured", "claims_last_3_years",
    ]
    assert set(guide["questions"]["construction"]["choices"]) == set(tariff.CONSTRUCTION)
    assert set(guide["questions"]["location"]["choices"]) == set(tariff.LOCATION)
    assert set(guide["questions"]["cooking"]["choices"]) == set(tariff.COOKING)
    assert set(guide["questions"]["safety_equipment"]["choices"]) == set(tariff.SAFETY)
    assert len(guide["reasons"]) == 7
    assert len(guide["conditions"]) == 3
    assert len(guide["referrals"]) == 7
    assert guide["examples"] == EXAMPLES


@pytest.mark.parametrize("key", QUESTIONS)
def test_every_field_is_required(client, key):
    data = CAFE.copy()
    del data[key]
    assert client.post("/api/quotes", json=data).status_code == 422
    assert client.get("/api/quotes").json()["quotes"] == []


@pytest.mark.parametrize("bad", [
    {"business_type": "factory"}, {"staff_count": 0}, {"staff_count": 1.5},
    {"building_age_years": -1}, {"claims_last_3_years": True}, {"annual_revenue": -1},
    {"sum_insured": 0}, {"sum_insured": 1.001}, {"safety_equipment": None},
    {"safety_equipment": ["none", "sprinklers"]}, {"cooking": "none", "has_fryer": True},
    {"building_type": "wood", "has_fryer": True}, {"flood": True},
])
def test_malformed_answers_cannot_fall_through_to_quick_demo(client, bad):
    assert client.post("/api/quotes", json={**CAFE, **bad}).status_code == 422


@pytest.mark.parametrize("data,total", [(CAFE, 134.29), (BAKERY, 693.32)])
def test_instant_tariff_and_persisted_answers(client, data, total):
    q = create(client, data)
    assert q["status"] == "QUOTED"
    assert q["payable_price"] == total
    assert q["assessment"]["total_payable"] == total
    assert q["answers"] == data
    path = f"/api/quotes/{q['id']}"
    db.init_db()
    assert client.get(path).json()["answers"] == data
    assert client.post(path + "/buy").json()["status"] == "BOUND"


def test_group_discount_cap_is_not_a_risk_increase():
    result = tariff.assess({**BAKERY, "safety_equipment": list(tariff.SAFETY)})
    assert result.increases == 1.0
    assert result.discounts == 0.30
    assert result.outcome == "QUOTE"


def test_beyond_last_band_uses_thirty_percent():
    result = tariff.assess({**CAFE, "annual_revenue": 3_000_000, "staff_count": 30})
    assert {f.code: f.percent for f in result.factors if f.code in ("STAFF", "REVENUE")} == {
        "STAFF": 0.30, "REVENUE": 0.30,
    }


def test_all_seven_reasons_and_no_suggestion_for_manual_rating(client):
    q = create(client, MANUAL)
    assert q["payable_price"] is None
    assert len(q["referral_reasons"]) == 7
    path = f"/api/quotes/{q['id']}"
    review = client.get(f"/api/underwriter/quotes/{q['id']}").json()
    assert {r["code"] for r in review["assessment"]["referrals"]} == set(
        client.get("/api/rules").json()["tariff"]["referrals"]
    )
    assert review["assessment"]["premium"] is None
    assert "allowed_range" not in review
    body = {"action": "accept", "note": "Individually rated."}
    for bad in [{}, {"manual_rate": 0}, {"price": 100}, {"manual_rate": 0.002, "adjustment": 0.1}]:
        assert client.post(path + "/decide", json={**body, **bad}).status_code == 422
    offer = client.post(path + "/decide", json={**body, "manual_rate": 0.00184}).json()
    assert offer["decision"]["premium"] == 18400
    assert offer["payable_price"] == 19882
    assert client.post(path + "/reject").json()["status"] == "REJECTED"
    assert client.post(path + "/buy", json={"accepted": True}).status_code == 409


def test_restaurant_offer_privacy_preview_history_and_purchase(client, monkeypatch):
    monkeypatch.setattr(db, "now", lambda: "2026-12-15T00:00:00+00:00")
    q = create(client)
    path = f"/api/quotes/{q['id']}"
    internal = f"/api/underwriter/quotes/{q['id']}"
    assert q["status"] == "REFERRED"
    assert len(q["referral_reasons"]) == 2
    for record in (q, client.get(path).json(), client.get("/api/quotes").json()["quotes"][0]):
        assert record["payable_price"] is None
        assert record["factors"] == []
        assert "assessment" not in record
        assert "2111.5" not in json.dumps(record)
    review = client.get(internal).json()
    assert review["assessment"]["premium"] == 2111.50
    assert review["allowed_range"] == [1478.05, 4223.00]
    preview = client.post(internal + "/preview", json=CONDITIONAL).json()
    assert preview["total_payable"] == 2746.50
    assert preview["premium"] == 2533.80
    assert preview["sst"] == 202.70
    assert len(client.get(path).json()["events"]) == 1
    result = client.post(path + "/decide", json=CONDITIONAL).json()
    assert result["valid_until"] == "2027-01-14T00:00:00+00:00"
    assert result["payable_price"] == 2746.50
    assert "MS 1497" in result["decision"]["condition_text"][0]
    assert "suggested_premium" not in result["decision"]
    assert "2111.5" not in client.get(path).text
    audit = client.get(internal).json()
    assert audit["decision"] == preview
    assert audit["events"][-1]["actor"] == "Demo reviewer"
    assert audit["decision"]["reason_code"] == "UNUSUAL_COOKING"
    assert client.post(path + "/decide", json=CONDITIONAL).status_code == 409
    assert client.post(path + "/buy").status_code == 422
    assert client.post(path + "/buy", json={"accepted": False}).status_code == 422
    result = client.post(path + "/buy", json={"accepted": True}).json()
    assert result["premium_due_at"] == "2027-02-13T00:00:00+00:00"
    assert result["status"] == "BOUND"
    assert client.post(path + "/reject").status_code == 409
    assert [e["kind"] for e in client.get(path).json()["events"]] == [
        "REFERRED", "CONDITIONS", "ACCEPTED", "BOUND",
    ]


@pytest.mark.parametrize("extras", [
    {"adjustment": -0.3001}, {"adjustment": 1.0001}, {"reason_code": None},
    {"reason_code": "NOT_VALID"}, {"conditions": []}, {"conditions": ["OTHER"]},
    {"note": "   "}, {"price": 500}, {"manual_rate": 0.5}, {"suggested_premium": 20},
    {"action": "counter", "price": 1000}, {"action": "accept"}, {"action": "decline"},
])
def test_unsupported_decision_is_refused_without_mutation(client, extras):
    q = create(client)
    path = f"/api/quotes/{q['id']}"
    assert client.post(path + "/decide", json={**CONDITIONAL, **extras}).status_code == 422
    assert client.get(path).json()["status"] == "REFERRED"


@pytest.mark.parametrize("amount,premium", [(-0.30, 1478.05), (1.0, 4223)])
def test_adjustment_boundaries(client, amount, premium):
    q = create(client)
    body = {"action": "adjust", "adjustment": amount, "reason_code": "OTHER", "note": "Reviewed."}
    result = client.post(f"/api/quotes/{q['id']}/decide", json=body).json()
    assert result["decision"]["premium"] == premium


def test_plain_acceptance_expires_at_thirty_days(client, monkeypatch):
    monkeypatch.setattr(db, "now", lambda: "2026-12-01T00:00:00+00:00")
    q = create(client)
    path = f"/api/quotes/{q['id']}"
    result = client.post(path + "/decide", json={"action": "accept"}).json()
    assert result["payable_price"] == 2290.42
    monkeypatch.setattr(db, "now", lambda: "2026-12-30T23:59:59+00:00")
    assert client.get(path).json()["allowedActions"] == ["buy", "reject"]
    monkeypatch.setattr(db, "now", lambda: "2026-12-31T00:00:00+00:00")
    assert client.post(path + "/buy", json={"accepted": True}).status_code == 409
    assert client.post(path + "/reject").status_code == 409
    assert client.get(path).json()["allowedActions"] == []
    assert client.get("/api/quotes?status=EXPIRED").json()["counts"] == {"EXPIRED": 1}


def test_concurrent_decisions_only_commit_once(client):
    path = f"/api/quotes/{create(client)['id']}"
    body = {"action": "decline", "reason_code": "LARGE_CLAIMS", "note": "Declined."}
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(lambda _: client.post(path + "/decide", json=body).status_code, range(2)))
    assert sorted(statuses) == [200, 409]
    assert client.get(path).json()["status"] == "DECLINED"
    assert len(client.get(path).json()["events"]) == 2


def test_extraction_can_only_propose_valid_answers():
    assert extract.parse_extraction(json.dumps(CAFE), full=True) == CAFE
    partial = {"business_type": "Café", "staff_count": 0, "cooking": "none", "price": 100}
    assert extract.parse_extraction(json.dumps(partial), full=True) == {
        "business_type": "cafe", "cooking": "none",
    }


@pytest.mark.parametrize("contact,expected", [("mia@example.com", "mia@example.com"), ("0123456789", "+60123456789")])
def test_decision_notification(client, monkeypatch, contact, expected):
    from app import owners

    sent = []
    monkeypatch.setattr(owners, "configured", lambda _: True)
    monkeypatch.setattr(owners, "send", lambda to, body: sent.append((to, body)))
    path = "/api/quotes/" + str(create(client)["id"])
    data = {"name": "Mia", "contact": contact}
    assert client.post(path + "/account", json=data).is_success
    assert client.post(path + "/account", json=data).status_code == 409
    assert not sent
    assert client.post(path + "/decide", json=CONDITIONAL).is_success
    assert client.post(path + "/decide", json=CONDITIONAL).status_code == 409
    assert len(sent) == 1 and sent[0][0] == expected
    assert "offer is ready" in sent[0][1]
    assert client.get(path + "/account").json()["delivery"] == "submitted"
    assert expected not in client.get(path).text
    client.cookies.clear()
    assert not client.get(path + "/account").json()["registered"]


def test_registration_requires_original_browser(client):
    path = "/api/quotes/" + str(create(client)["id"])
    client.cookies.clear()
    assert client.post(path + "/account", json={"name": "Mia", "contact": "a@b.com"}).status_code == 403


def test_ai_is_private_and_advisory(client, monkeypatch):
    from app import llm

    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setattr(llm, "_gemini_raw", lambda prompt, model: '{"staff_count":3,"business_type":"bakery"}')
    data = client.post("/api/extract", json={"text": "my bakery with 3 staff needs coverage", "full": True})
    assert data.json()["answers"] == {"staff_count": 3, "business_type": "bakery"}
    q = create(client)
    monkeypatch.setattr(llm, "_gemini_raw", lambda prompt, model: "Private risk suggestion")
    result = client.post(f"/api/underwriter/quotes/{q['id']}/suggest")
    assert result.json()["text"] == "Private risk suggestion"
    assert "Private risk suggestion" not in client.get(f"/api/quotes/{q['id']}").text
