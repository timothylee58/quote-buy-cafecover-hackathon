# PLAN — Problem B · Quote & Buy

**Stack:** React frontend, FastAPI + SQLite backend.

## 1. The user

An SME underwriter at Chubb. Today every quote reaches them on paper, including
the simple ones, so a café like Mia's waits days for a price that a rule could
have given in seconds.

## 2. Definition of done

1. Mia completes the questionnaire and sees either a price or "referred for
   review" in under 10 seconds.
2. A deep fryer in a wooden building **always** refers and never auto-quotes —
   proven by a unit test, not by clicking.
3. The underwriter opens a referred case and can accept, decline, or counter
   with a price and a note; the outcome is visible to Mia.

## 3. Out of scope

- **Payment.** "Buy" records intent. Taking money needs a provider and
  compliance, and proves nothing about the idea.
- **Accounts and login.** Every underwriter action logs as `underwriter`. Real
  auth is the first thing we would add, and it buys us nothing in three hours.
- **Actuarially sound pricing.** Our factors are plausible, not priced off real
  loss data. We are proving the *routing*, not the rate.

## 4. The end-to-end slice

**States** `NEW → QUOTED → BOUND` · `NEW → REFERRED → ACCEPTED | DECLINED | COUNTERED`

**Endpoints**
- `POST /api/quotes` — answers in, price or referral out
- `GET  /api/quotes/{id}` — Mia's status page
- `GET  /api/quotes?status=REFERRED` — the underwriter's worklist
- `POST /api/quotes/{id}/decide` — accept, decline, or counter with a note

**Tables**
- `quote` — answers, risk factors applied, quoted price, status, final price
- `quote_event` — append-only: every state change and every factor applied

Quoted price and final price are stored separately, so the gap between what the
rules said and what a human charged is measurable from day one.

## 5. Workflow, not an agent

The sequence is fixed: collect answers → apply rules → auto-quote or refer. The
next step is always known, so an agent would add nondeterminism, cost and
latency for nothing. The one AI step (free-text → questionnaire) is a single
call whose output a human checks before it is priced.

## 6. ROI

```
quotes/month × share simple enough to auto-quote × underwriter minutes per quote
```

- **Theirs:** simple cases exist and are mixed in with hard ones; Mia waits days.
- **Ours (assumptions, unverified):** 400 quotes/month · 60% auto-quotable ·
  25 minutes of underwriter time each → ~100 hours/month, and same-day quotes
  for the 60%.
- We would measure the real split in week one: the system records which quotes
  auto-priced and which referred.

## Questions for the advisers

- What share of SME quotes today are straightforward enough to price by rule?
- Which single factor most often forces a referral?
- Is "refer" a queue, or does it go to a named underwriter?
