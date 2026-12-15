# AI Working Journal

This journal records how we used AI tools while building the project: what we
asked, what we accepted, what we challenged, what we overrode, and why.

**Tools used:** Claude Code (Claude Opus 5)

**How we worked:** the model wrote most of the code. We ran everything it
wrote. The entries below are the decisions where running it mattered — four of
the six came from clicking the app or watching a test fail, not from reading
the diff.

## Summary

| | Count | Examples |
|---|---|---|
| Accepted as-is | ~most of the boilerplate | Vite scaffold, Tailwind theme, FastAPI wiring, JSON serialisation |
| Accepted after changes | 3 | referral-before-pricing, the RM1m boundary test, the `noqa` with a stated reason |
| Challenged (asked it to justify or reconsider) | 2 | structured-output mode; asking the AI to audit its own code |
| Overrode or rejected | 2 | fabricating a commit history; letting a hang stay uncapped |

**Key lessons about working with AI:**
- It is good at shape and bad at consequences. The lifecycle, the endpoints
  and the styling were right first time; the three real bugs all came from
  running the thing, not from reading it.
- An AI asked to review its own code finds plausible problems and misses the
  actual one. Clicking found all three of ours.
- The useful prompt is narrow. "Fix this traceback without refactoring
  working files" produced a fix; "audit our code" produced opinions.

---

## Entries

### 1 — Starting from a pre-built scaffold, and saying so
**Asked:** for a generic inbound-work skeleton over the weekend, before the
problems were revealed: SQLite, FastAPI, a four-state lifecycle with a human
approval step, an audit trail, tests.
**Accepted.** It saved roughly an hour of database-to-API-to-page wiring.
**Overrode:** the suggestion to delete its git history and re-init so the code
looked written on the day. We imported it as one commit that names where it
came from (`04ded85`) and links the public repo. Everything after that commit
is work done today. Manufacturing a history would have been both obvious and
dishonest.

### 2 — Referral is decided before pricing
**Asked** for a pricing module with the referral rules.
**Changed it.** The first version priced everything and then marked some cases
as referred, leaving a price on a row no customer should see. We moved the
referral check in front of pricing, so a referred quote carries `price = None`
and there is nothing for the interface to leak.
**Verified:** `test_wood_plus_fryer_refers_and_carries_no_price` asserts both
the outcome and the absence of a price.

### 3 — The RM1m boundary
**Asked** for tests covering the referral rules.
**Added one it did not write:** `test_exactly_one_million_still_auto_quotes`,
alongside `test_one_ringgit_above_the_limit_refers`. The PRD says *above* RM1m
refers. Without a test on both sides of that line, someone "tidies" `>` into
`>=` next week and the behaviour changes silently.

### 4 — A model call that hung for half an hour
**Found by running it**, not by reading it. A triage click in the scaffold sat
on *Thinking…* for about thirty minutes. The server was healthy and the record
was untouched — the call had simply never come back. Nothing in the stack
capped it, and the fallback chain never fired, because **a hang is not an
error**.
**Overrode** the model's "it will probably be fine": added a 15-second cap on
every model call, a 60-second abort in the browser, and reordered the fallback
models fastest-first after timing all three against a real key (4s / 8–13s /
48s — and all three returned the same answer, so the slow one was buying
nothing).
*This matters here even though nothing in the quote path calls a model: it is
why we were confident leaving the AI layer out of pricing entirely.*

### 5 — A standard-library trap the AI reproduced
`with sqlite3.connect(...)` commits but does **not** close. On Windows the
open handle locks the file, and eleven tests died with `PermissionError`
because they could not delete their own database. The AI wrote the idiomatic
version; the idiom is wrong.
**Fixed** with an explicit `db.session()` that commits, rolls back and closes.
The reason is written into the docstring so nobody reinstates it.

### 6 — Switching tabs lost the customer's quote
**Found by clicking.** After the underwriter made an offer, we switched back to
the customer tab and the screen was an empty form — the referred customer
could never return to read the decision. That is one of the PRD's own
acceptance tests ("refreshing preserves the record") and every automated test
still passed, because the tests never switch tabs.
**Fixed** by keeping the quote id in `localStorage`. Verified by reloading the
page and watching quote #3 come back.

### 7 — Where we let the model in, and where we did not
**Built last, on purpose.** `POST /api/extract` takes "a small bakery in a
brick shophouse, three of us, we have a deep fryer, about RM400k a year" and
fills the four fields. It writes nothing, and the customer sees and can edit
every field before the rules run.
**The rule we enforced:** the model may fill the form; it may not set a price
or decide a referral. Two tests assert it — one that the endpoint creates no
quote, one that a provider failure degrades to "fill it in yourself" rather
than an error.
**Challenged the prompt:** the first version invented plausible values for
anything it was not told. We rewrote it to omit rather than guess, and
verified live: *"a little coffee place with a few staff"* now returns an empty
answer set with all four fields listed as missing. A confident wrong value the
customer might not check is worse than a blank one they will.

### 8 — Our own fix broke the test suite
Adding a `.env` loader so `uvicorn` would see the key meant importing the app
injected a real API key into every test. The suite went from 2 seconds to 42
and started making live calls — billable, and dependent on whose laptop it ran
on. **Caught by watching the clock on a test run**, not by reading the diff.
Fixed with an explicit `APP_SKIP_DOTENV` that the test config sets, and the
reason is written into both files.

### 9 — A test we changed rather than the code
`parse_extraction` digs the object out of `[{...}]`, which a model sometimes
returns. The test originally asserted it should refuse. We decided unwrapping
is the better behaviour — a human checks every field anyway — so the test
changed and its docstring says so. The triage parser makes the same choice,
deliberately.

### 10 — Two things we declined
- **Structured-output mode** for the AI layer. The model offered it. It means
  a provider-specific schema and a code path the parser's tests do not cover,
  for an output we already parse defensively. Not worth it in three hours.
- **Asking the AI to audit its own code** for edge cases, which was suggested
  to us as a testing step. It marks its own homework. We ran the app instead,
  which is how entries 4, 5 and 6 were found.

---

## Entry template

```markdown
### [HH:MM] <Short title>
- **Who:** <team member>
- **Tool:** <tool / model>
- **Asked:** <the prompt, or a summary of it>
- **AI output:** <what it produced or suggested>
- **Decision:** Accepted | Modified | Challenged | Overrode
- **Why:** <the reasoning: what we checked, what was wrong or right>
- **Commit:** <hash or link, if applicable>
```

---

## Entries

### [Setup] Project skeleton and deliverable templates
- **Who:** <name>
- **Tool:** Claude Code (Claude Opus 5.5)
- **Asked:** Prepare a project skeleton for a 3-hour hackathon with these deliverables: public repo, working app, AI journal, README, presentation, supporting docs, and draft answers to the 8 judging questions (team operation, work tracking, architecture, tech stack, responsive design, quality, automation, security).
- **AI output:** Created a skeleton that works with any stack: README template, this journal, draft answers to the 8 questions, team plan with a 3-hour timeline, test plan, presentation outline, problem selection matrix, CI workflow that switches itself on once code exists, PR and issue templates, `.gitignore`, `.env.example` and a security policy.
- **Decision:** <Accepted | Modified — fill in after the team reviews it>
- **Why:** <e.g. Saves setup time; we confirmed the README sections match the brief's required sections>
- **Commit:** <hash>

<!-- Add new entries below this line, newest last -->

### 2026-12-15 · Underwriter dashboard

The approved brief asked Codex to improve the referral queue with the Wise reference from Refero. Codex built the overview, decision history and case drawer using existing API data, with original illustrated assets. The team can review the [screens and verification notes](dashboard/QC.md). WebKit testing showed that a note field change could interrupt submission. Limiting the button update to changes in the decision selector fixed that interaction.

### 2026-12-15 · Illustrated landing page

The team asked Codex to bring the illustrated storefront into the React app. The page reuses the original artwork and local fonts. The quote buttons use the current React questionnaire and its example data, so the optional description field, manual entry and underwriter review share one workflow. A walkthrough with a temporary database covered quoting, reopening an offer from the dashboard and accepting it. A 320px check exposed overflow in the quote result, so the form rows now stack and the price scales on narrow screens.

### 2026-12-15 · Full questionnaire and underwriting

The team asked Codex to connect the ten-question form and dashboard to the
two supplied rule sheets. The Python engine owns pricing, referrals and
decisions. A preview uses the saved assessment without recording a decision.
The first check found that the safety discount cap could count as extra risk.
A regression test now verifies the exact 100% boundary with all safety options.
Playwright exercised the full form, the original quick demo and the conditional
Restaurant C offer in Chromium, Firefox and WebKit using temporary data.
