"""Contracts between the illustrated React page and FastAPI."""

import json
import re
from pathlib import Path
from urllib.parse import urljoin

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
HOME = (FRONTEND / "src" / "LandingView.jsx").read_text(encoding="utf-8")


def test_landing_artwork_and_fonts_are_served(client):
    # Vite proxies /static, including URLs resolved relative to the stylesheet.
    shell = (FRONTEND / "index.html").read_text(encoding="utf-8")
    paths = set(re.findall(r'(?:src|href)="(/static/landing/[^"]+)"', shell + HOME))
    assert {"/static/landing/page.css", "/static/landing/shophouse.webp"} <= paths
    for path in paths:
        response = client.get(path)
        assert response.status_code == 200, path
        if path.endswith(".css"):
            for asset in re.findall(r'url\("([^"]+)"\)', response.text):
                assert client.get(urljoin(path, asset)).status_code == 200, asset


def test_pricing_example_matches_live_quote(client):
    rulebook = json.loads((FRONTEND / "src" / "rulebook_cases.json").read_text(encoding="utf-8"))
    case = next(c for c in rulebook["cases"] if c["id"] == "concrete-fryer-3-staff")
    example = case["answers"]
    response = client.post("/api/quotes", json={
        "building_type": example["buildingType"],
        "staff_count": example["staffCount"],
        "annual_revenue": example["annualRevenue"],
        "has_fryer": example["hasFryer"],
    })
    assert response.status_code == 201
    quote = response.json()
    assert quote["status"] == "QUOTED"
    assert quote["quoted_price"] == case["expect"]["premium"]
    assert f'<dt>Annual total</dt><dd>RM{quote["quoted_price"]:g}</dd>' in HOME
