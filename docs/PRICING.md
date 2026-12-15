# How the price is built

```
premium = sum insured × base rate × (1 + increases − discounts)
          → minimum premium RM75 → + 8% SST → + RM10 stamp duty
```

This follows how Malaysian fire insurance is priced: rate × sum insured, by
trade code and construction class, then adjusted for risk. At a threshold, a
human decides instead.

## Base rate · the construction class

| Class | Construction | Rate |
|---|---|---|
| 1 | Brick / concrete | 0.137% |
| 2 | Mixed (e.g. concrete walls, timber roof) | 0.171% |
| 3 | Timber / attap | 0.206% |

Class 1 is a published Malaysian example. **Classes 2 and 3 are ours** —
×1.25 and ×1.5 — because the tariff's own class tables are not public.

## The ten questions

Q1 records Café, Bakery or Restaurant and Q3 supplies the construction class.
The other eight fields appear below. Equipment and stock value is the sum
insured. An empty safety list means the customer explicitly chose none.
These are illustrative demo assumptions. Flood cover is outside this model.

## The rated questions

| | Question | Adjustments |
|---|---|---|
| Q2 | Where it's located | mall −10% · standalone 0% · kiosk 0% · shop lot +10% · food court +10% |
| Q4 | Building age (wiring) | under 10 yrs 0% · 10–30 +15% · over 30 +30% |
| Q5 | Cooking | none 0% · no fryer +10% · deep fryer +35% |
| Q6 | Safety equipment | extinguisher −5% · alarm −5% · sprinklers −30% · hood suppression −10%, **capped together at −30%** |
| Q7 | Staff | 1–4 0% · 5–14 +10% · 15–29 +20% · 30 or more +30% for review |
| Q8 | Yearly revenue | under RM300k 0% · RM300k–1m +10% · RM1m to below RM3m +20% · RM3m or more +30% for review |
| Q9 | Sum insured | the amount the premium is calculated on |
| Q10 | Claims, last 3 years | none −5% · one or more +15% |

## When a case goes to the underwriter

Any one of these, and all the reasons that apply are reported together:

| Rule | Threshold |
|---|---|
| Revenue too large | RM3,000,000 or more |
| Too many staff | 30 or more |
| Too much at stake | sum insured RM10,000,000 or more |
| Claims pattern | 2 or more in 3 years |
| Fryer in a timber building | deep fryer + Class 3 |
| Old and unprotected | over 30 years **and** no safety equipment |
| Too many risks combined | increases add up to **more than** +100% |

**The construction class and the discounts do not count** toward the last
one. Only the increases do — a discount that made a café safer should not be
what pushes it over the line.

## Two things that are easy to get wrong

**A referred case still gets a suggested price.** The underwriter adjusts a
number rather than inventing one. The customer is never shown it. The one
exception is a sum insured of RM10m or more: those are individually rated, so
there is no tariff rate to suggest and the underwriter enters one.

**"More than" means more than.** Exactly +100% of loadings prices normally.
Exactly −30% and exactly +100% are both inside what an underwriter may do.
Every boundary in the brief's QA tables is a test.

## What the underwriter may do

Accept · Accept with adjustment · Accept with conditions · Decline.

Adjustment runs **−30% to +100%** of the suggested price, inclusive. Below
−30% is not allowed, because Malaysian fire pricing may go at most 30% below
the tariff rate. The +100% ceiling is **ours**. Every change needs a reason
from a fixed list and a note; a decline needs them too. Outside the limits is
a decline or a senior referral, which is future work.

The +30% review band replaces the previous +20% band for each oversized
exposure. Safety discount cap corrections never count as extra loadings.
The API expresses adjustments and individual rates as fractions. The dashboard
shows percentages. Offers expire after 30 days. Acceptance is required to
simulate buying an underwriter offer. The simulated premium is due 60 days
after purchase.

## Worked examples

| | Case | Result |
|---|---|---|
| A | Brick shop lot, RM80k insured, cooking no fryer, extinguisher + alarm, 4 staff, RM250k, no claims | +5% → **RM134.29/year** |
| B | Mixed, RM200k insured, over 30 yrs, fryer, 8 staff, RM600k, 1 claim, extinguisher + hood | increases exactly +100%, net +85% → **RM693.32/year** |
| C | Timber shop lot, over 30 yrs, fryer, 20 staff, RM1.5m, RM500k insured, extinguisher | **referred** — fryer + timber, and +115% of loadings |

Case C is quoted two ways in the brief and both are right: **RM2,111.50** is
the suggested premium before tax, **RM2,290.42** is what the customer would
pay once 8% SST and RM10 stamp duty are added. The engine returns both.

With a +20% loading for unusual cooking and a hood-suppression condition, C's
final offer is **RM2,746.50**, inside the allowed range of RM1,478.05 –
RM4,223.00.

## Sources, and what is ours

Malaysian: the tariff method, construction classes, the 0.137% example rate,
8% SST, RM10 stamp duty, the RM10m tariff limit, the −30% pricing band, SME
Corp size bands, and Bomba fire-cause figures.

**Ours:** the Class 2 and 3 rate steps, every percentage adjustment, the exact
discount values, and the +100% ceiling. Fictional product, illustrative
figures, not real market rates.
