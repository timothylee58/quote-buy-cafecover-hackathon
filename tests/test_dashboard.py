"""Contracts used by the underwriting workspace and its demo loader."""

import re
from urllib.parse import urljoin


def test_workspace_assets(client):
    page = client.get("/underwriter")
    assert page.status_code == 200
    urls = re.findall(r'<(?:img|script|link)\b[^>]*?(?:src|href)="([^"]+)"', page.text)
    paths = {page.url.join(url).path for url in urls}
    assert {"/static/dashboard/workspace.js", "/static/dashboard/case.js"} <= paths
    for path in paths:
        response = client.get(path)
        assert response.status_code == 200, path
        if path.endswith(".css"):
            for asset in re.findall(r'url\("([^"]+)"\)', response.text):
                assert client.get(urljoin(path, asset)).status_code == 200, asset


def test_demo_queue_and_decision_history(client):
    cases = client.get("/api/demo-cases").json()
    assert len(cases) == 6
    assert client.get("/api/quotes").json()["quotes"] == []
    for answers in cases:
        assert client.post("/api/quotes", json=answers).status_code == 201

    queue = client.get("/api/quotes").json()
    assert queue["counts"] == {"REFERRED": 2, "QUOTED": 4}
    pending = [q for q in queue["quotes"] if "decide" in q["allowedActions"]]
    assert len(pending) == 2

    # A purchased counteroffer should still appear in the underwriter's history.
    path = f'/api/quotes/{pending[0]["id"]}'
    note = "Reviewed annual revenue."
    decision = {"action": "counter", "price": 850.50, "note": note}
    assert client.post(path + "/decide", json=decision).status_code == 200
    assert client.post(path + "/buy").status_code == 200
    rows = client.get("/api/quotes").json()["quotes"]
    history = [q for q in rows if q["decided_at"]]
    assert len(history) == 1
    assert history[0]["status"] == "BOUND"
    assert history[0]["final_price"] == decision["price"]
    assert history[0]["note"] == note
    assert [e["kind"] for e in client.get(path).json()["events"]] == ["REFERRED", "COUNTER", "BOUND"]
