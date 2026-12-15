# Architecture

## Overview

<Replace once decided.>

```mermaid
flowchart LR
    U[User / Browser] -->|HTTP / JSON| FE[Frontend<br/>responsive UI]
    FE -->|REST API| API[API layer<br/>routing + validation]
    API --> SVC[Service layer<br/>business rules]
    SVC --> DATA[(Data layer<br/>SQLite / JSON seed)]
    SVC -.optional.-> EXT[External API / AI service]
```

## Components

| Component | Responsibility | Tech | Owner |
|---|---|---|---|
| Frontend | Customer and underwriter screens | React 19 + Vite + Tailwind v4 | `frontend/src/` |
| API layer | Routing, validation, the lifecycle and its refusals | FastAPI + Pydantic | `app/main.py` |
| Service layer | Pricing and referral rules. Pure: no DB, no HTTP | plain Python | `app/pricing.py` |
| Data layer | `quote` (current state) and `quote_event` (append-only history) | SQLite, no ORM | `app/db.py`, `app/schema.sql` |

## API contract

> Agree on this in the first 20 minutes so frontend and backend can work in parallel.

| Method | Path | Request body | Response | Notes |
|---|---|---|---|---|
| GET | `/api/health` | — | `{ "status": "ok" }` | Smoke test / CI |
| Referral before pricing | price everything then flag it | a referred row carries no price, so nothing half-quoted can leak | one extra branch, checked first |

## Data model

```
<Entity>
  id: string
  <field>: <type>
  createdAt: datetime
```

## Key decisions

| Decision | Options considered | Chosen | Why |
|---|---|---|---|
| App shape | Monolith, separate FE/BE, serverless | Separate FE/BE | A fixed JSON contract let the interface be built against a running API; one process each, no deployment |
| Data store | In-memory, JSON, SQLite, Postgres | SQLite | Ships with Python, one file, survives a restart so the demo can be replayed. Write concurrency is what breaks first at scale |
| Rules placement | inside the API, or a pure module | A pure module | 17 tests run in 0.33s with no app, and the must-have asks for unit tests by name |
