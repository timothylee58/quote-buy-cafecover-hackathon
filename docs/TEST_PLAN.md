# Test Plan

## Automated

| Level | Tool | What it covers | Command |
|---|---|---|---|
| Unit | <Vitest / Pytest> | Business rules, validation, calculations | `<cmd>` |
| API / integration | <Supertest / FastAPI TestClient> | Each endpoint: valid input, invalid input, edge cases | `<cmd>` |
| End to end (if time allows) | <Playwright> | The must-have user flow in a real browser | `<cmd>` |
| Lint / types | <ESLint, tsc / Ruff, mypy> | Style and type errors | `<cmd>` |

All of these run in CI on every push and PR.

## Manual checklist: run before the demo

### Core flow
- [ ] Fresh clone → setup → run works by following the README exactly
- [x] Must-have step 1: a brick café with a fryer and 3 staff quotes at RM720 with a visible breakdown, and can be bought
- [x] Must-have step 2: changing **only** the building to wood refers it, shows no price anywhere, and disables Buy
- [x] Must-have step 3: the underwriter sees the answers and the triggering rule, counters at RM980 with a note, and the customer sees that note and buys
- [x] The saved quote survives a page reload and a tab switch (found broken, fixed, re-checked)
- [x] A referred quote refuses `POST /buy` with a 409 when called directly
- [ ] Must-have step 2: covered by the automated suite — see docs/PROJECT_QA.md section 7
- [ ] Must-have step 3: covered by the automated suite — see docs/PROJECT_QA.md section 7
- [ ] Result is correct for the happy path

### Edge cases
- [ ] Empty / missing required fields show a clear error
- [ ] Invalid values (negative numbers, very long text, special characters) are rejected
- [ ] Backend down / network error shows a friendly message, not a crash
- [ ] Refreshing the page mid-flow doesn't break anything

### Responsive
- [ ] Mobile (375px): no horizontal scroll, all buttons reachable
- [ ] Tablet (768px)
- [ ] Desktop (1440px)
- [ ] Screenshots saved to `docs/screenshots/`

### Security
- [ ] No secrets in the git history (`git log -p | grep -i -E "api[_-]?key|secret|password"`)
- [ ] `.env` is not committed
- [ ] Dependency audit is clean, or the remaining findings are documented

## Test results log

| Time | Tester | Result | Notes / issues raised |
|---|---|---|---|
| | | | |
