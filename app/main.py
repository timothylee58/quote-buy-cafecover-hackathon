"""The API for Quote & Buy.

    POST /api/quotes             answers in, a price or a referral out
    GET  /api/quotes/{id}        one quote with its full history
    GET  /api/quotes             the queue, filterable by status
    POST /api/quotes/{id}/decide the underwriter accepts, declines or counters
    POST /api/quotes/{id}/buy    the customer buys - SIMULATED, no money moves

Two rules run through all of it:

- The server decides what may happen next and says so in `allowedActions`.
  The interface renders those buttons; it does not keep its own copy of the
  lifecycle. Curl the API directly and you still get a 409.
- Nothing is bought without a valid offer on the row. Hiding a button is not
  a rule.
"""

from __future__ import annotations

import json
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import cases, db, env, extract, owners, pricing, questionnaire, tariff
from .questionnaire import Questionnaire

# Before anything reads a key.
env.load()

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Café Cover - Quote & Buy", lifespan=lifespan)

# The React dev server is a different origin, so the browser blocks every fetch
# unless we say otherwise. Costs teams half an hour because it surfaces as an
# opaque "failed to fetch". Dev ports only.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:3000", "http://127.0.0.1:3000",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- request bodies -------------------------------------------------------

class Answers(BaseModel):
    """Only the original four-field payload may use the quick demo rules."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    building_type: str
    staff_count: int = Field(ge=1, le=2**53 - 1)
    # Required, with no default: see the note in pricing._clean. An
    # omitted fryer answer must be a 422, not a quote.
    has_fryer: bool
    annual_revenue: float = Field(ge=0)


# --- endpoints ------------------------------------------------------------

@app.post("/api/quotes", status_code=201)
def create_quote(answers: Questionnaire | Answers, response: Response) -> dict:
    with db.session() as conn:
        q = cases.create(conn, answers)
        owners.invite(conn, q, response)
        return q


@app.post("/api/underwriter/quotes/{quote_id}/preview")
def preview(quote_id: int, payload: cases.Decision) -> dict:
    with db.session() as conn:
        return cases.evaluate(cases.load(conn, quote_id, reviewer=True), payload)


@app.post("/api/quotes/{quote_id}/decide")
def decide(quote_id: int, payload: cases.Decision, tasks: BackgroundTasks) -> dict:
    with db.session() as conn:
        # Acquire the writer slot before checking status. A second reviewer
        # must see the committed decision, even on simultaneous submissions.
        conn.execute("begin immediate")
        result = cases.decide(conn, quote_id, payload)
        owners.enqueue(conn, result)
    tasks.add_task(owners.deliver, quote_id)
    return result


@app.post("/api/quotes/{quote_id}/account")
def register(quote_id: int, payload: owners.Registration, request: Request, response: Response,
             tasks: BackgroundTasks):
    with db.session() as conn:
        result = owners.register(conn, quote_id, payload, response, request.cookies.get("owner", ""),
                                 request.cookies.get(f"invite_{quote_id}", ""))
    tasks.add_task(owners.deliver, quote_id)
    return result


@app.get("/api/quotes/{quote_id}/account")
def account(quote_id: int, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    with db.session() as conn:
        return owners.status(conn, quote_id, request.cookies.get(f"owner_{quote_id}", ""))


@app.post("/api/underwriter/quotes/{quote_id}/suggest")
def suggest(quote_id: int):
    with db.session() as conn:
        q = cases.load(conn, quote_id, reviewer=True)
        cases.require_action(q, "decide")
    return extract.suggest(q)


class Purchase(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    accepted: bool


@app.post("/api/quotes/{quote_id}/buy")
def buy(quote_id: int, payload: Purchase | None = None) -> dict:
    """Simulate a purchase only while the offer is valid."""
    with db.session() as conn:
        conn.execute("begin immediate")
        q = cases.load(conn, quote_id)
        cases.require_action(q, "buy")
        if "decision" in q and not (payload and payload.accepted):
            raise HTTPException(422, "Accept the underwriter's price and any conditions first.")
        price = q["payable_price"]
        if price is None:
            raise HTTPException(409, "There is no price on this quote to buy.")
        conn.execute("update quote set status = 'BOUND', bought_at = ? where id = ?",
                     (db.now(), quote_id))
        if "decision" in q:
            db.record_event(conn, quote_id, "ACCEPTED", "customer", "Accepted price and terms.")
        db.record_event(conn, quote_id, "BOUND", "customer", f"RM{price:,.2f} (simulated)")
        return cases.load(conn, quote_id)


@app.post("/api/quotes/{quote_id}/reject")
def reject(quote_id: int) -> dict:
    with db.session() as conn:
        conn.execute("begin immediate")
        q = cases.load(conn, quote_id)
        cases.require_action(q, "reject")
        conn.execute("update quote set status = 'REJECTED' where id = ?", (quote_id,))
        db.record_event(conn, quote_id, "REJECTED", "customer", "Rejected the offer.")
        return cases.load(conn, quote_id)


@app.get("/api/quotes")
def list_quotes(status: str | None = None) -> dict:
    with db.session() as conn:
        # Derive expiry without mutating the database on a GET.
        quotes = [cases.row(r) for r in conn.execute(cases.SELECT + " order by q.id desc")]
        counts = Counter(q["status"] for q in quotes)
        if status:
            quotes = [q for q in quotes if q["status"] == status.upper()]
        return {"asOf": db.now(), "counts": counts, "quotes": quotes}


def _detail(quote_id: int, *, reviewer: bool) -> dict:
    with db.session() as conn:
        quote = cases.load(conn, quote_id, reviewer=reviewer)
        quote["events"] = [
            dict(r) for r in conn.execute(
                "select * from quote_event where quote_id = ? order by id", (quote_id,)
            )
        ]
        return quote


@app.get("/api/quotes/{quote_id}")
def get_quote(quote_id: int) -> dict:
    return _detail(quote_id, reviewer=False)


@app.get("/api/underwriter/quotes/{quote_id}")
def review_quote(quote_id: int) -> dict:
    return _detail(quote_id, reviewer=True)


class Description(BaseModel):
    full: bool = False
    text: str = Field(min_length=1, max_length=2000)


@app.post("/api/extract")
def extract_from_text(payload: Description) -> dict:
    """Fill the questionnaire from free text. This endpoint calls a
    model, and it writes nothing: it hands back answers for the customer to
    check. Pricing and referral never see the model's output directly - they
    see what the human submitted afterwards.

    A failure here is not an error for the customer: they fill the form in
    themselves, which is what they would have done anyway. So a model that is
    down degrades to "the shortcut didn't work", never to a broken page.
    """
    try:
        if payload.full:
            return extract.describe(payload.text)
        return extract.extract_answers(payload.text)
    except BaseException as exc:  # noqa: BLE001
        return {
            "answers": {}, "missing": list(questionnaire.QUESTIONS if payload.full else extract.FIELDS), "model": None,
            "note": f"Could not read that automatically ({type(exc).__name__}). "
                    "Please fill the form in yourself.",
        }


@app.get("/api/rules")
def rules() -> dict:
    """What the rules currently are. Lets the interface show "why this price"
    honestly, and lets a judge see the numbers are fictional."""
    return {
        "tariff": {
            **questionnaire.guide(),
            "examples": json.loads((STATIC_DIR.parent / "fixtures" / "tariff_cases.json").read_text(encoding="utf-8")),
        },
        "rule_version": pricing.RULE_VERSION,
        "base_premium": pricing.BASE_PREMIUM,
        "fryer_loading": pricing.FRYER_LOADING,
        "large_team_loading": pricing.LARGE_TEAM_LOADING,
        "large_team_from": pricing.LARGE_TEAM_FROM,
        "revenue_referral_above": pricing.REVENUE_REFERRAL_ABOVE,
        "disclaimer": "Fictional demo rates. Not Chubb rates, not actuarial.",
    }


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "rule_version": tariff.RULE_VERSION}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/underwriter")
def underwriter() -> FileResponse:
    return FileResponse(STATIC_DIR / "underwriter.html")


@app.get("/api/demo-cases")
def demo_cases() -> list[Answers]:
    """Return valid examples only. Loading the dashboard never creates a quote."""
    source = STATIC_DIR.parent / "fixtures" / "rulebook_cases.json"
    examples = json.loads(source.read_text(encoding="utf-8"))["cases"]
    return [
        Answers(
            building_type=case["answers"]["buildingType"],
            staff_count=case["answers"]["staffCount"],
            has_fryer=case["answers"]["hasFryer"],
            annual_revenue=case["answers"]["annualRevenue"],
        )
        for case in examples if case["expect"]["outcome"] in {"quoted", "referred"}
    ]


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
