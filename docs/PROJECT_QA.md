# Answers to the 8 Judging Questions

> Draft. Text in `<angle brackets>` is for the team to fill in. The other text is a suggested answer to keep, edit or replace once the problem and stack are chosen.

---

## 1. Team operation: who is doing what

| Member | Primary role | Owns |
|---|---|---|
| <Name> | Team lead + build | Scope decisions, API, business logic, data model, merging PRs, keeping `main` demo-ready |
| <Name> | Frontend review | Reviewing the React views, the demo script, screenshots |
| <Name> | Backend review | Reviewing the API and the rules, reviewing tests, the AI journal |

We're a team of 3, so roles overlap: during the core build window, everyone works on must-have tickets.

**How we work together:**
- We agree on the API contract (endpoints and request/response shapes) in the first 20 minutes, so frontend and backend can build in parallel against mocks.
- There are short sync check-ins at the 1h, 2h and 2h45 marks (see [`TEAM_PLAN.md`](TEAM_PLAN.md)).
- Each person owns their area, but no one merges their own PR without a second pair of eyes.
- Everyone writes their own AI journal entries as they go.

## 2. Work tracking: how work and progress are tracked

Honestly: we did not use an issue board. With three people and three hours we
decided the overhead would cost more than it returned, and we tracked work
against the three acceptance criteria in [`PLAN.md`](../PLAN.md) instead.

What we did use:

- **`PLAN.md` as the contract**, written and committed before any code. Three
  criteria, each checkable by clicking. Work was "done" when one of them was.
- **Commits as the progress log.** Conventional Commits, one per working
  increment, each message saying *why* rather than *what*. The history reads
  as a record of decisions.
- **Direct commits to `main`, reviewed after the fact.** One person had the
  keyboard; the other two pulled and ran each push, and reviewed the diff.
  Reviewers are named in commit trailers.
- **Timebox:** the must-have flow had to work end to end by 11:00, bonus work
  only after that. We hit it, and the one bonus we shipped ("why this price")
  came out of data we were already storing.

**What we would do differently with more time:** real PRs with review before
merge. At this timescale, review-after-push kept `main` demo-ready without a
queue, but it depends on everyone actually pulling and running it.

## 3. Architecture, and why

```
[ React (Vite) ]  --HTTP/JSON-->  [ FastAPI ]  -->  [ pricing.py ]  -->  [ SQLite ]
  customer view                    endpoints,        pure rules:         quote +
  underwriter view                 lifecycle,        no DB, no HTTP      quote_event
                                   allowedActions
```

**Why this shape:**

- **The rules are a pure function.** `app/pricing.py` imports nothing from
  FastAPI or sqlite3. That is what makes 17 rule tests run in 0.33 seconds and
  what the must-have asks for by name.
- **Referral is decided before pricing.** A referred application never has a
  price attached, so there is nothing half-quoted for the interface to leak.
- **The server owns the lifecycle.** Every response carries `allowedActions`;
  the interface renders those buttons rather than keeping its own copy of the
  rules. `curl` a referred quote's buy endpoint and you still get a 409.
- **Two tables, not five.** `quote` is current state; `quote_event` is an
  append-only history. Nothing in the history is ever edited.
- **Right-sized:** no queues, no microservices, no cloud. That complexity
  would not pay off in three hours and adds demo risk.

Full detail in [`ARCHITECTURE.md`](ARCHITECTURE.md).

## 4. Tech stack, and why

<Fill in once decided. Example below.>

| Layer | Choice | Why |
|---|---|---|
| Frontend | React 19 + Vite + Tailwind v4 | Instant reload, no build ceremony. The whole interface is four files, which one person could hold in their head for three hours |
| Backend | FastAPI | Validation and OpenAPI docs for free. `/docs` is a working interface a judge can poke at without our UI |
| Data | SQLite, no ORM | Ships with Python, one file, nothing to install. An ORM costs more in setup than it saves in three hours. Write concurrency is the first thing that would break at scale |
| Testing | pytest | The rules are a pure function, so 17 rule tests run in 0.33s with no app and no database |
| CI | GitHub Actions | Free for public repos, runs on every push and PR |

**Selection criteria we used:** team familiarity (most important under time pressure), speed to a working demo, quality of testing tools, and how easy it is to run for the judges.

## 5. Responsive design

- **Tailwind v4**, mobile-first: the two-column layouts collapse to one at
  under 1024px (`lg:` breakpoints), so both views work on a phone.
- **Fluid**: a 1200px max-width container, relative units throughout, no fixed
  pixel widths on content.
- **Form fields are full-width and 44px+ tall**, so they are usable by touch.
- **Accessibility basics:** every input has a real `<label>`, the segmented
  control is buttons rather than divs, focus states are visible, and body text
  is `#454745` on white rather than pure black.
- **Tested at** 1280×800 and at a 469px-wide viewport during the build.
- **Honest gap:** not tested on a real phone, and we have not run a contrast
  checker. The lime accent is used as a fill behind dark text, never as text
  on white, which is the case that would fail.

## 6. Quality: how we keep code quality high

- **Lint in CI:** `ruff check .` runs on every push and the build fails on a
  finding. It caught import ordering and a `raise ValueError` that it wanted
  as `TypeError` — we kept the `ValueError` on purpose, because one `except`
  clause catches it alongside `JSONDecodeError`, and recorded the reason in a
  `noqa` comment rather than silently disabling the rule.
- **Validation at the boundary:** Pydantic on the request, and the rules
  module validates again before pricing anything. A café with -3 staff is
  rejected, not priced.
- **AI output is reviewed like any other code.** Nothing was merged without
  being run. Three real bugs came out of running it, all recorded in the
  [AI journal](AI_JOURNAL.md).
- **`main` is always demo-ready:** every push has green CI and passing tests.
- **Definition of done:** works end to end by clicking, has a test, and the
  README reflects it.
- **Comments explain why, not what.** Where something looks odd — referral
  before pricing, the explicit `conn.close()`, the `noqa` — the reason is in
  the file.

## 7. Automation: what automated tests

**74 tests, 0.9 seconds.**

| Suite | Count | What it covers |
|---|---|---|
| `tests/test_pricing.py` | 17 | Every rule and every boundary, with no app and no database |
| `tests/test_api.py` | 19 | Both demo paths over real HTTP, plus every refusal |
| `tests/test_llm.py` | 12 | The parser, against seven ways a model misbehaves |
| `tests/test_provider.py` | 26 | Provider selection, timeouts, the fallback chain |

The tests worth naming:

- `test_exactly_one_million_still_auto_quotes` and
  `test_one_ringgit_above_the_limit_refers` — both sides of the boundary, so
  nobody later "tidies" `>` into `>=`.
- `test_wood_plus_fryer_refers_and_carries_no_price` — asserts the absence of
  a price, not just the outcome.
- `test_a_referred_quote_cannot_be_bought` — calls the API directly, as curl
  would, proving the guard is on the server and not the button.

**CI** ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) runs lint,
tests and the frontend build on every push. **Dependabot** is enabled.

**Honest gaps:** no browser end-to-end test, and no coverage measurement. The
bug that cost us most — a tab switch wiping the customer's saved quote — would
not have been caught by any test we wrote, because the tests never switch
tabs. We found it by clicking.

## 8. Security practices

- **No secrets in the repo.** `.env` is git-ignored and verified absent from a
  fresh clone. Nothing in the product needs an API key: pricing is rules.
- **Input validation at the boundary** with Pydantic, then again in the rules
  module. Unknown building types, negative staff and non-numeric revenue are
  rejected with a 422 rather than priced.
- **Parameterised SQL everywhere.** No string-built queries, so a café name
  containing `'; drop table quote; --` is just text.
- **Output encoding:** React escapes by default and we never use
  `dangerouslySetInnerHTML`.
- **Server-side authorisation of state changes.** Buying checks the row, not
  the interface. A hidden button is not a rule.
- **CORS limited** to the two local dev origins, not `*`.
- **Synthetic data only.** No real people, no real policies, no real rates,
  and no Chubb branding or material anywhere in the repo.
- **Dependencies pinned**, lock file committed, `pip-audit` and `npm audit`
  run in CI.
- **Known gaps, honestly:** there is no authentication, so every underwriter
  action logs as `underwriter` rather than a named person — an audit trail is
  only worth something if it names someone, and that is the first thing we
  would add. Error messages are deliberately plain and do not return stack
  traces, but we have not rate-limited anything.
- See [`SECURITY.md`](../SECURITY.md).
