# Café Cover demo

Open [Get your quote](http://localhost:5173/#formCard). Under **Demo cases**,
choose one of the four full questionnaires and click **Get my price**.

- The brick café totals RM134.29. The bakery totals RM693.32 at exactly +100% in increases.
- Restaurant C needs review for both timber with a fryer and combined increases.
  Open **Underwriter → Open dashboard**, search by the application number and
  choose **Review**. Check the RM2,111.50 suggestion, choose **With conditions**,
  enter 20, choose **Unusual cooking or equipment**, select the hood condition
  and add a note. Preview the RM2,746.50 total, then send the offer. Open
  **Customer view → My quotes** and accept the terms to simulate a purchase,
  or reject the offer.
- The RM10 million restaurant triggers all seven rules. Enter a rate of 0.184%
  and a note to preview an annual total of RM19,882.00.

## Original four-question demo

Choose **Try this example** on the homepage or select a four-question example
under **Demo cases** to follow the two original paths below.

Both paths start at <http://localhost:5173> with the backend on port 8000.
Click **Start again** between runs to clear the saved quote.

---

## Path 1 — the simple café prices itself

**Input**

| Field | Value |
|---|---|
| Building type | Brick |
| Staff | 3 |
| Annual revenue | 400000 |
| Deep fryer | ✅ ticked |

**Click:** Get my price

**Expected**

```
Instant quote · Quote #1
RM720.00 a year

Why this price
  Base premium                  RM600.00
  Deep fryer on the premises    RM120.00

[ Buy for RM720.00 ]
```

**Click:** Buy for RM720.00

```
Covered
RM720.00
Reference #1. Simulated purchase — no payment was taken.
```

---

## Path 2 — change one answer and a human takes over

Start again, enter the **same café**, then change **only** the building:

| Field | Value |
|---|---|
| Building type | **Wood** |
| Staff | 3 |
| Annual revenue | 400000 |
| Deep fryer | ✅ ticked |

**Click:** Get my price

**Expected — note there is no price anywhere on the screen**

```
Review required · Quote #2
An underwriter is looking at this.
 • Deep fryer in a wooden building - fire risk needs an underwriter.

We have not given you a price, because this one needs a person to set it.
```

**Click:** the **Underwriter** tab → **Quote #2**

The underwriter sees the answers as submitted, the rule that triggered the
referral, the rules version, and `Automatic price: none — referred before
pricing`.

**Enter:** price `980`, note
`Loaded for fire risk: a deep fryer in a timber building. Install a suppression hood and we can review this.`

**Click:** Offer RM980.00

**Click:** the **Get a quote** tab — the customer's own screen returns, now showing

```
The underwriter's note
Loaded for fire risk: a deep fryer in a timber building...
Priced at RM980.00 by underwriter.

[ Buy for RM980.00 ]
```

**Click:** Buy → `Covered · RM980.00`

---

## The guardrail, if a judge asks to see it

A referred quote cannot be bought, whatever the interface shows. With a
referred quote at id 2:

```bash
curl -i -X POST http://localhost:8000/api/quotes/2/buy
```

```
HTTP/1.1 409 Conflict
{"detail":{"message":"A quote can only be bought while it has a valid offer,
 and this one is REFERRED","allowedActions":["decide"]}}
```

The refusal also says what you *can* do, so a stale second tab can recover
instead of just erroring.

---

## The history

`GET /api/quotes/2` returns every step, appended, never edited:

```
REFERRED | rules:2026-12-15.1 | Deep fryer in a wooden building - fire risk...
COUNTER  | underwriter        | RM980.00 - Loaded for fire risk...
BOUND    | customer           | RM980.00 (simulated)
```

---

## Test results

```
pytest -q        74 passed
ruff check .     All checks passed!
npm run build    built in 1.54s
```

The rule tests worth naming:

| Test | What it pins |
|---|---|
| `test_the_worked_example_prices_at_720` | RM600 + RM120, no team loading at 3 staff |
| `test_wood_plus_fryer_refers_and_carries_no_price` | the headline rule, and that no price is attached |
| `test_wood_without_a_fryer_still_auto_quotes` | it is the combination that is risky, not the timber |
| `test_exactly_one_million_still_auto_quotes` | the boundary, so nobody tidies it to `>=` |
| `test_one_ringgit_above_the_limit_refers` | the other side of it |
| `test_a_referred_quote_cannot_be_bought` | the server enforces it, not the button |

## ROI assumptions — measured vs estimated

**Measured today:** nothing. The app has been running for one morning on
fictional data. Any accuracy figure would be invented.

**Estimated**, clearly marked as ours and not Chubb's:

```
quotes/month × share auto-quotable × underwriter minutes per quote
```

- 400 SME quotes a month *(assumption)*
- 60% simple enough to price by rule *(assumption)*
- 25 minutes of underwriter time each *(assumption)*
- → roughly **100 underwriter hours a month**, and same-day prices for the 60%

**What we would actually measure in week one:** the system already records
which quotes auto-priced and which referred, and stores the underwriter's
price next to the rules' price. That gives the real split, and the real gap
between the two, without anybody doing extra work.
