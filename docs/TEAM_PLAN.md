# Team Plan

## Roles

| Member | Role | Owns | Backup for |
|---|---|---|---|
| <Name> | Lead + backend | Scope calls, API, business logic, data, merging PRs | QA |
| <Name> | Frontend | UI, responsive layout, accessibility, demo screens | Backend |
| <Name> | Quality + docs | Tests, CI, README, AI journal summary, security checklist, slides | Frontend |

With 3 people, the quality/docs person also picks up must-have tickets during 1:00–2:00 if the core is behind.

## 3-hour build timeline

| Time | Goal | Exit check |
|---|---|---|
| 0:00–0:20 | Pick the problem, cut scope to the must-have flow, agree on stack and API contract, create issues | Issues on the board; contract written in `ARCHITECTURE.md` |
| 0:20–0:40 | Scaffold the app, CI green on an empty "hello world", everyone can run it locally | `main` runs on all laptops |
| 0:40–1:00 | **Sync 1**: hello world shown end to end (UI → API → data) | One request goes the whole way through |
| 1:00–2:00 | Build the must-have features in parallel; write tests alongside | **Sync 2 at 2:00: core flow works end to end** |
| 2:00–2:30 | Harden: bug fixes, edge cases, responsive pass, tests. **Bonus only if the core is solid** | Test plan checklist passes |
| 2:30–2:45 | Freeze features. README, known limitations, screenshots, AI journal summary | Docs complete |
| 2:45–3:00 | **Sync 3**: full demo run-through from a fresh clone. Tag `v1.0` | Demo works from a clean clone |
| After | Presentation prep and rehearsal | Timed run-through |

**Rule:** if the core flow isn't working at 2:00, all hands go to the core. No bonus work starts.

## Working agreements

- **Branches:** `feat/<issue#>-short-name`, `fix/…`, `docs/…`. Never push straight to `main`.
- **Commits:** Conventional Commits, small and often (aim for one every 15–30 min per person).
  - `feat: add claim submission form`
  - `fix: reject negative premium amounts`
  - `test: cover quote calculation edge cases`
  - `docs: add run instructions`
- **PRs:** link the issue (`Closes #N`), fill in the template, one reviewer, CI green before merging.
- **AI usage:** log anything significant in [`AI_JOURNAL.md`](AI_JOURNAL.md) as it happens.
- **Blocked for more than 10 minutes?** Say so in the team chat.

## Issue labels

`must-have` · `bonus` · `bug` · `docs` · `test` · `blocked`
