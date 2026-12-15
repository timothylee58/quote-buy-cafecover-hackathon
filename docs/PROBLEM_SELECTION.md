# Problem Selection

Scored 1 (poor) to 5 (great), multiplied by the weight.

| Criterion | Weight | A: Claims Express | B: Quote & Buy | C: Exposure Radar | D: Insure the Agent |
|---|---|---|---|---|---|
| Can we deliver the must-have flow end to end in 3h? | ×3 | 5 | 4 | 2 | 2 |
| Fits our team's existing skills | ×2 | 4 | 4 | 3 | 2 |
| Clear, demo-able user value | ×2 | 4 | 5 | 5 | 4 |
| Testable core logic (good for automated tests) | ×1 | 3 | 5 | 3 | 3 |
| Room for a solid bonus feature | ×1 | 4 | 5 | 4 | 5 |
| Low dependency on external APIs, data or credentials | ×1 | 5 | 5 | 3 | 3 |
| **Weighted total** | | **43** | **42** | **31** | **27** |

## Decision

- **Chosen:** Problem B, Quote & Buy
- **Why:** B scores within a point of A, and wins on the two things that are
  actually graded. Its core is a pricing rules module, which is *pure logic* -
  the easiest thing in the four problems to test properly, and the must-have
  asks for unit tests by name. It also has two distinct users, which makes a
  five-minute demo tell a story rather than list features. C and D are more
  ambitious and we judged neither finishable: C carries an explicit
  performance bar ("a 30-second page load is a failure") on seeded data we
  would have to generate, and D requires inventing an insurance product before
  any code is written.
- **Must-have flow (one sentence):** "A café owner can answer four questions
  and either buy cover at a price she can see the working for, or be told a
  person is looking at it — and then see that person's decision and reason."
- **Explicitly out of scope:** payment, authentication, and actuarially sound
  rates. Each is in the README's limitations with the reason.
- **Bonus candidates, in priority order:** "why this price" (**done**), AI
  free-text form-fill (scaffolded, not wired - it must never set a price),
  Basic/Premium side by side (not started).
