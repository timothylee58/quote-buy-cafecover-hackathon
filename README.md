# Café Cover

> Chubb Hackathon — Problem B · Quote & Buy

## Problem chosen

**Problem B: Quote & Buy**

Mia is opening a small café and wants insurance. Today she fills in a long
paper form and waits days for a price — even though most cafés are simple
enough to price by rule. The genuinely risky ones, like a deep fryer against a
wooden wall, do need a human. Everything waits behind everything else.

## Short description

Mia answers ten questions about her business, premises, fire safety and
finances. The rules return an itemised price or every reason for review.
An underwriter can accept the suggested premium, adjust it within limits,
attach conditions or decline. Mia can accept the terms and simulate buying
cover or reject the offer.

## Main features

### Must-have (core flow, working end to end)
- [x] Customer questionnaire → instant quote, with a "why this price" breakdown
- [x] Pricing rules as a pure, unit-tested module — no UI, no database
- [x] Seven deterministic [referral checks](docs/PRICING.md)
- [x] Underwriter queue: see the answers and the rule that triggered review
- [x] Reasoned adjustments, conditions, declines and a server-calculated preview
- [x] Customer sees the decision and can buy (simulated)
- [x] Append-only history of every step on every quote

### Bonus (only once the core is solid)
- [x] "Why this price?" — the stored factor breakdown, not a recomputation
- [x] AI fills the questionnaire from free text — it fills, a human checks, the rules price
- [ ] Basic and Premium cover side by side

## Demo

Run locally — see below. The full and quick demo paths are scripted in
[`docs/DEMO.md`](docs/DEMO.md) with exact inputs and expected outputs.

Screenshots: [`docs/screenshots/`](docs/screenshots/)

Select **Underwriter** and **Open dashboard** to search applications,
review referrals and see past decisions. You can also open the
[dashboard directly](http://localhost:5173/underwriter). In an empty
workspace, **Load demo cases** saves four full questionnaires to the local database.

On the illustrated home page, choose **Get your quote** to use the ten-question
form, or **Try this example** under Pricing to load the original four-question RM720 demo.
**My quotes** opens a saved application by number or from the five most recent
quotes on this device. The footer's **Underwriters** link goes straight to the
dashboard.

## How to run it

### Prerequisites
- Python 3.12+
- Node.js 20+

### Setup and run — two terminals

**Backend** (port 8000):
```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows
# .venv/bin/python -m pip install -r requirements.txt     # macOS / Linux
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

`requirements.txt` has no AI packages in it. Nothing in the quote path calls a
model, so setup needs no API key and no large dependency tree. The optional
free-text form-fill layer needs `requirements-ai.txt`.

**Frontend** (port 5173):
```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. **No API key is needed.** Nothing in the quote
path calls a model. The optional "describe your café" box uses one — set
`GEMINI_API_KEY` in `.env` and install `requirements-ai.txt` — and without it
that box reports that it is unavailable while everything else works.

### Test

Activate the project Python environment and install Ruff. From the repository root run

```bash
python -m pytest -q
python -m ruff check .
cd frontend
npm ci
npm test
npx playwright install chromium firefox webkit
npm run test:e2e
```

The Playwright unit tests run without a browser. The browser suite builds the
app and starts Vite on port 15173 and FastAPI on 18085 with a temporary SQLite
database, the stub provider and no local environment file.

### If `pip install` fails with a certificate error

On a network that inspects TLS (some corporate and venue wifi), the venv's own
pip rejects the certificate while the system pip accepts it, because they use
different certificate stores. Install through the system pip instead:

```bash
python -m pip --python ./.venv/Scripts/python.exe install -r requirements.txt
```

Found by cloning this repo fresh and following these instructions.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React 19 + Vite + Tailwind v4 | The illustrated storefront and customer form share one React app |
| Backend | FastAPI | Validation and API docs come free; `/docs` is a working UI for judging the API |
| Data | SQLite, no ORM | Ships with Python, nothing to install, one file. An ORM costs more in setup than it saves in three hours |
| Testing | pytest and Playwright | Rule boundaries, API contracts and real browser workflows |
| CI | GitHub Actions | Runs Ruff, pytest, frontend unit tests and the build on pull requests |

## Key decisions

The Python [tariff and underwriting rules](docs/PRICING.md) calculate the
premium, collect all referral reasons and enforce adjustment limits. An
application worth RM10 million or more needs an individual rate. A saved
assessment keeps the original figures for the reviewer. The customer response
omits internal suggestions on referrals. The API rechecks each decision,
purchase and rejection against the saved state.

## Known limitations

- **Demo only.** Rates are illustrative. Checkout records a simulated purchase.
- **No authentication.** Reviewer endpoints are separate from customer
  responses but are accessible to anyone running the demo. Use fictional data.
- **SQLite** supports one writer at a time. This is a local hackathon app.
- **Optional AI** suggests editable fields only. It never sets prices or
  decides referrals. Manual entry works without credentials.

## Repository guide

| Path | What it is |
|---|---|
| `PLAN.md` | The user, definition of done, and what we deliberately left out |
| `app/questionnaire.py` | Ten required fields and the reviewer guide |
| `app/tariff.py`, `app/underwriting.py` | Deterministic rating and decision rules |
| `app/cases.py` | Stored assessments, customer and reviewer responses |
| `app/pricing.py` | Original four-field demo |
| `app/main.py` | The API and the lifecycle |
| `tests/test_pricing.py` | 17 rule tests, including the RM1m boundary |
| `tests/test_api.py` | The two demo paths and every refusal, over real HTTP |
| `frontend/src/` | Customer view, underwriter view, one API client |
| `docs/DEMO.md` | Exact demo inputs and expected outputs |
| `docs/AI_JOURNAL.md` | What we asked AI, and what we accepted or overrode |
| `docs/SCAFFOLD.md` | The generic skeleton imported at the start, and why |

## Team

| Name | Role |
|---|---|
| <Name> | Lead + build |
| <Name> | Frontend review, demo script, screenshots |
| <Name> | Backend review, test review, journal |
