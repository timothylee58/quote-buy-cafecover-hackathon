"""The API, over real HTTP, through both demo paths.

Path 1: eligible café -> QUOTED -> BOUND.
Path 2: wood + fryer -> REFERRED -> underwriter counters -> OFFERED -> BOUND.

The refusals matter as much as the happy paths: the must-have says the server
enforces what can happen next, so each one is tested by calling the API
directly, exactly as curl or a stale browser tab would.
"""

CAFE = {"building_type": "brick", "staff_count": 3,
        "has_fryer": True, "annual_revenue": 400_000}
WOOD_CAFE = {**CAFE, "building_type": "wood"}


def test_health(client):
    assert client.get("/api/health").json()["ok"] is True


# --- path 1: instant quote ------------------------------------------------

def test_an_eligible_cafe_is_quoted_and_can_buy(client):
    created = client.post("/api/quotes", json=CAFE)
    assert created.status_code == 201
    q = created.json()
    assert q["status"] == "QUOTED"
    assert q["quoted_price"] == 720.0
    assert q["payable_price"] == 720.0
    assert q["allowedActions"] == ["buy"]
    assert [f["code"] for f in q["factors"]] == ["BASE", "FRYER"]

    bought = client.post(f"/api/quotes/{q['id']}/buy").json()
    assert bought["status"] == "BOUND"
    assert bought["allowedActions"] == []


# --- path 2: referral -----------------------------------------------------

def test_wood_and_fryer_refers_with_no_price(client):
    q = client.post("/api/quotes", json=WOOD_CAFE).json()
    assert q["status"] == "REFERRED"
    assert q["quoted_price"] is None
    assert q["payable_price"] is None
    assert q["referral_reasons"]
    assert q["allowedActions"] == ["decide"]


def test_the_underwriter_counters_and_the_customer_buys(client):
    q = client.post("/api/quotes", json=WOOD_CAFE).json()

    offered = client.post(f"/api/quotes/{q['id']}/decide", json={
        "action": "counter", "price": 980, "note": "Loaded for fire risk.",
    }).json()
    assert offered["status"] == "OFFERED"
    assert offered["final_price"] == 980
    assert offered["payable_price"] == 980        # the human's price wins
    assert offered["note"] == "Loaded for fire risk."
    assert offered["allowedActions"] == ["buy"]

    bought = client.post(f"/api/quotes/{q['id']}/buy").json()
    assert bought["status"] == "BOUND"


def test_declining_leaves_nothing_to_buy(client):
    q = client.post("/api/quotes", json=WOOD_CAFE).json()
    declined = client.post(f"/api/quotes/{q['id']}/decide", json={
        "action": "decline", "note": "Outside appetite.",
    }).json()
    assert declined["status"] == "DECLINED"
    assert declined["allowedActions"] == []
    assert client.post(f"/api/quotes/{q['id']}/buy").status_code == 409


# --- the server enforces the lifecycle ------------------------------------

def test_a_referred_quote_cannot_be_bought(client):
    """The headline guard: no price, no purchase - whatever the page shows."""
    q = client.post("/api/quotes", json=WOOD_CAFE).json()
    refused = client.post(f"/api/quotes/{q['id']}/buy")
    assert refused.status_code == 409
    assert refused.json()["detail"]["allowedActions"] == ["decide"]


def test_an_auto_quote_cannot_be_decided(client):
    q = client.post("/api/quotes", json=CAFE).json()
    refused = client.post(f"/api/quotes/{q['id']}/decide", json={
        "action": "counter", "price": 1, "note": "meddling",
    })
    assert refused.status_code == 409


def test_cannot_buy_twice(client):
    q = client.post("/api/quotes", json=CAFE).json()
    client.post(f"/api/quotes/{q['id']}/buy")
    assert client.post(f"/api/quotes/{q['id']}/buy").status_code == 409


def test_cannot_decide_twice(client):
    q = client.post("/api/quotes", json=WOOD_CAFE).json()
    body = {"action": "decline", "note": "no"}
    client.post(f"/api/quotes/{q['id']}/decide", json=body)
    assert client.post(f"/api/quotes/{q['id']}/decide", json=body).status_code == 409


# --- bad input ------------------------------------------------------------

def test_a_counter_without_a_price_is_refused(client):
    q = client.post("/api/quotes", json=WOOD_CAFE).json()
    assert client.post(f"/api/quotes/{q['id']}/decide", json={
        "action": "counter", "note": "forgot the number",
    }).status_code == 422


def test_a_decision_always_needs_a_note(client):
    """The customer is shown this. An empty reason is not a reason."""
    q = client.post("/api/quotes", json=WOOD_CAFE).json()
    assert client.post(f"/api/quotes/{q['id']}/decide", json={
        "action": "decline", "note": "",
    }).status_code == 422


def test_an_unknown_building_is_refused_by_the_rules(client):
    assert client.post("/api/quotes", json={**CAFE, "building_type": "straw"}).status_code == 422


def test_missing_quote_is_404(client):
    assert client.get("/api/quotes/999").status_code == 404


# --- the queue and the history --------------------------------------------

def test_the_underwriter_queue_filters_to_referred(client):
    client.post("/api/quotes", json=CAFE)
    client.post("/api/quotes", json=WOOD_CAFE)

    queue = client.get("/api/quotes?status=REFERRED").json()
    assert len(queue["quotes"]) == 1
    assert queue["quotes"][0]["status"] == "REFERRED"
    assert queue["counts"] == {"QUOTED": 1, "REFERRED": 1}


def test_every_step_is_in_the_history(client):
    q = client.post("/api/quotes", json=WOOD_CAFE).json()
    client.post(f"/api/quotes/{q['id']}/decide", json={
        "action": "counter", "price": 980, "note": "Fire risk.",
    })
    client.post(f"/api/quotes/{q['id']}/buy")

    events = client.get(f"/api/quotes/{q['id']}").json()["events"]
    assert [e["kind"] for e in events] == ["REFERRED", "COUNTER", "BOUND"]
    assert events[0]["actor"].startswith("rules:")
    assert events[1]["actor"] == "underwriter"
    assert events[2]["actor"] == "customer"


def test_the_rules_endpoint_says_the_rates_are_fictional(client):
    body = client.get("/api/rules").json()
    assert "Fictional" in body["disclaimer"]
    assert body["base_premium"] == 600.0


def test_an_omitted_fryer_answer_is_refused_not_assumed(client):
    """The API must not fill in a risk answer the customer never gave.
    Previously `has_fryer` defaulted to False here and in pricing._clean, so
    an incomplete submission came back as a cheerful RM600 quote."""
    res = client.post("/api/quotes", json={
        "building_type": "wood", "staff_count": 3, "annual_revenue": 400000,
    })
    assert res.status_code == 422
    assert client.get("/api/quotes").json()["quotes"] == []
