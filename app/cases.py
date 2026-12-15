"""Persisted tariff assessments and the two views of an application.

A customer can see a reason for referral, but only a reviewer gets the
internal suggestion. Never recalculate a saved suggestion from today's rates.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import db, pricing, tariff
from . import underwriting as uw
from .questionnaire import Questionnaire

SELECT = """select q.*, t.answers, t.assessment, t.decision
            from quote q left join tariff_case t on t.quote_id = q.id"""


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True, str_strip_whitespace=True)
    action: str
    note: str | None = Field(None, min_length=1, max_length=2000)
    actor: str = Field("underwriter", min_length=1, max_length=100)
    adjustment: float = 0
    reason_code: str | None = None
    conditions: list[str] = Field(default_factory=list)
    manual_rate: float | None = Field(None, gt=0)
    price: float | None = Field(None, gt=0)  # Four-answer demo only.

    @field_validator("action")
    @classmethod
    def normalize(cls, action):
        return action.lower()


def after(timestamp, days):
    return (datetime.fromisoformat(timestamp) + timedelta(days=days)).isoformat()


def row(record, *, reviewer=False):
    """Build a safe response even when a referral has already been decided."""
    q = dict(record)
    q["has_fryer"] = bool(q["has_fryer"])
    q["factors"] = json.loads(q["factors"] or "[]")
    q["referral_reasons"] = json.loads(q["referral_reasons"] or "[]")
    answers = q.pop("answers")
    assessment = q.pop("assessment")
    decision = q.pop("decision")
    status = q["status"]
    q["payable_price"] = q["final_price"] if q["final_price"] is not None else q["quoted_price"]
    actions = {"REFERRED": ["decide"], "QUOTED": ["buy"], "OFFERED": ["buy"]}
    if answers:
        q["answers"] = json.loads(answers)
        if reviewer or q["quoted_price"] is not None:
            q["assessment"] = json.loads(assessment)
            suggested = q["assessment"]["premium"]
            if reviewer and suggested is not None:
                q["allowed_range"] = uw.allowed_range(suggested)
        if decision:
            offer = json.loads(decision)
            if not reviewer:
                for key in ("suggested_premium", "adjustment", "manual_rate"):
                    offer.pop(key, None)
            q["decision"] = offer
        if status in ("QUOTED", "OFFERED"):
            q["valid_until"] = after(q["decided_at"] or q["created_at"], uw.OFFER_VALID_DAYS)
            if db.now() >= q["valid_until"]:
                q["status"] = "EXPIRED"
        if status == "BOUND":
            q["premium_due_at"] = after(q["bought_at"], uw.PREMIUM_DUE_DAYS)
        actions["OFFERED"] = ["buy", "reject"]
    q["allowedActions"] = actions.get(q["status"], [])
    return q


def load(conn, quote_id, *, reviewer=False):
    record = conn.execute(SELECT + " where q.id = ?", (quote_id,)).fetchone()
    if record is None:
        raise HTTPException(status_code=404, detail="No such quote")
    return row(record, reviewer=reviewer)


def require_action(q, action):
    if action not in q["allowedActions"]:
        raise HTTPException(status_code=409, detail={
            "message": f"This application is {q['status'].lower()}. Refresh to see the latest decision.",
            "allowedActions": q["allowedActions"],
        })


def create(conn, answers):
    data = answers.model_dump()
    full = isinstance(answers, Questionnaire)
    try:
        result = tariff.assess(data) if full else pricing.assess(data)
    except (tariff.InvalidAnswers, pricing.InvalidAnswers) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    status = "QUOTED" if result.outcome == "QUOTE" else "REFERRED"
    if full:
        material = answers.construction
        fryer = answers.cooking == "deep_fryer"
        price = result.total_payable if status == "QUOTED" else None
        reasons = [ref.reason for ref in result.referrals]
    else:
        material, fryer = answers.building_type, answers.has_fryer
        price, reasons = result.price, result.referral_reasons
    factors = [asdict(f) for f in result.factors] if price is not None else []
    cursor = conn.execute(
        """insert into quote (created_at, building_type, staff_count, has_fryer,
           annual_revenue, status, rule_version, quoted_price, factors, referral_reasons)
           values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (db.now(), material, answers.staff_count, int(fryer), answers.annual_revenue,
         status, result.rule_version, price, json.dumps(factors), json.dumps(reasons)),
    )
    quote_id = cursor.lastrowid
    if full:
        conn.execute("insert into tariff_case (quote_id, answers, assessment) values (?, ?, ?)",
                     (quote_id, json.dumps(data), json.dumps(asdict(result))))
    db.record_event(conn, quote_id, status, f"rules:{result.rule_version}",
                    f"RM{price:,.2f}" if price is not None else "; ".join(reasons))
    return load(conn, quote_id)


def evaluate(q, payload):
    """Shared, side-effect-free validation for a preview and the final POST."""
    require_action(q, "decide")
    if "answers" not in q:
        if (payload.action not in ("accept", "counter", "decline") or not payload.note
                or payload.model_fields_set - {"action", "actor", "price", "note"}):
            raise HTTPException(422, "Choose a quick demo decision and include a note.")
        if payload.action != "decline" and payload.price is None:
            raise HTTPException(422, "An offer needs a price.")
        return {"total_payable": None if payload.action == "decline" else payload.price}

    if payload.price is not None:
        raise HTTPException(422, "Use an adjustment or an individual rate, not a replacement price.")
    manual = None
    if payload.manual_rate is not None:
        # API rates and adjustments are fractions, e.g. 0.00184 = 0.184%.
        raw = Decimal(str(q["answers"]["sum_insured"])) * Decimal(str(payload.manual_rate))
        if raw > (2**53 - 1) // 100:
            raise HTTPException(422, "The premium is too large to represent in sen.")
        manual = float(raw)
    try:
        offer = uw.decide(
            action=payload.action, note=payload.note, reason_code=payload.reason_code,
            conditions=list(dict.fromkeys(payload.conditions)), adjustment=payload.adjustment,
            suggested_premium=q["assessment"]["premium"], manual_premium=manual,
        )
    except uw.InvalidDecision as exc:
        raise HTTPException(422, str(exc)) from None
    return {**asdict(offer), "manual_rate": payload.manual_rate,
            "condition_text": [uw.CONDITIONS[code] for code in offer.conditions]}


def decide(conn, quote_id, payload):
    q = load(conn, quote_id, reviewer=True)
    offer = evaluate(q, payload)
    status = "DECLINED" if payload.action == "decline" else "OFFERED"
    price = offer["total_payable"]
    conn.execute(
        """update quote set status = ?, decided_at = ?, decided_by = ?,
           final_price = ?, note = ? where id = ?""",
        (status, db.now(), payload.actor, price, payload.note, quote_id),
    )
    if "answers" in q:
        # The decision snapshot keeps the before/after premium, reason and
        # conditions. Only the final offer belongs in customer-visible events.
        conn.execute("update tariff_case set decision = ? where quote_id = ?",
                     (json.dumps(offer), quote_id))
    detail = [f"RM{price:,.2f}" if price is not None else None, offer.get("reason"), payload.note]
    db.record_event(conn, quote_id, payload.action.upper(), payload.actor,
                    " · ".join(item for item in detail if item))
    return load(conn, quote_id)
