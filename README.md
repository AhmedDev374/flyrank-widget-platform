# Embeddable Widget & Lead-Capture Platform

A multi-tenant platform that lets authenticated customers create embeddable
signup / lead-capture widgets, drop a one-line `<script>` snippet into any
website, collect submissions, and view dashboard statistics.

---

## 1. Architecture Overview

```
app/
    auth/           JWT registration/login (router, service, dependencies)
    widgets/        Authenticated widget CRUD + public config/embed delivery
    submissions/    Public submission endpoint (validation, rate limiting)
    dashboard/      Authenticated stats endpoint
    services/       Cross-cutting business logic:
                      - geo.py            IP -> Geo fallback chain (3 mock providers)
                      - spam.py           Honeypot + heuristic spam scoring
                      - notifications.py  Best-effort email/webhook side effects
                      - rate_limiter.py   In-memory sliding-window limiter
    repositories/   Thin data-access layer over SQLAlchemy (one per aggregate)
    models/         SQLAlchemy ORM models (User, Widget, Submission)
    schemas/        Pydantic request/response models
    middleware/     Rate-limit dependency + client-IP extraction
    utils/          Password hashing / JWT helpers
    tests/          Pytest suite (see below)
static/
    widget.js       The embeddable script served at GET /widget.js
customer-site/
    index.html      Example third-party site using the embed snippet
```

**Design principles**

- **Tenant isolation**: every widget row has an `owner_id`; all authenticated
  widget queries are scoped to `Widget.owner_id == current_user.id`, so one
  customer can never read, edit, or delete another customer's widgets.
- **Public vs. authenticated surface**: `/widgets/{id}/config`, `/widget.js`,
  and `/submissions` are intentionally unauthenticated (they're called from
  a stranger's browser), while `/widgets`, `/dashboard`, and friends require
  a JWT bearer token.
- **Safe side effects**: the confirmation email / webhook step is wrapped so
  that *any* exception is caught and logged — the HTTP response to the
  submitter is never affected by a downstream failure.
- **Fallback chains fail open, not closed**: if every geo provider fails or
  is disabled, the submission still succeeds with a generic "Unknown" geo
  payload rather than a 500.

---

## 2. Installation (local, without Docker)

Requires Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                 # then edit values as needed
uvicorn app.main:app --reload
```

By default (no `DATABASE_URL` override) the app uses a local SQLite file
(`widget_platform.db`) so it runs with zero external dependencies. Point
`DATABASE_URL` at Postgres (see `.env.example`) for a production-like setup.

Visit **http://localhost:8000/docs** for interactive Swagger docs.

---

## 3. Docker Setup

```bash
docker compose up --build
```

This starts two services:

- **postgres** — Postgres 16, with a healthcheck so `app` waits for it to be ready.
- **app** — the FastAPI app, built from the included `Dockerfile`, listening on `:8000`.

That's it — one command brings up the whole stack. The API is then available
at `http://localhost:8000`, and the example customer page at
`customer-site/index.html` can be opened directly in a browser to see the
widget embed in action (point its script tag at a real widget id first).

To stop everything: `docker compose down` (add `-v` to also drop the Postgres volume).

---

## 4. Environment Variables

See `.env.example` for the full list with defaults. Highlights:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy connection string (SQLite locally, Postgres in Docker) |
| `JWT_SECRET_KEY` / `JWT_ALGORITHM` / `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT auth config |
| `CORS_ALLOW_ORIGINS` | Comma-separated allow-list, or `*` |
| `PUBLIC_BASE_URL` | Base URL used when generating embed snippets / config URLs |
| `RATE_LIMIT_MAX_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS` | Per (IP, widget) submission rate limit |
| `GEO_PROVIDER_1_ENABLED` / `_2_ENABLED` / `_3_ENABLED` | Toggle mock geo providers on/off to exercise the fallback chain |
| `NOTIFICATIONS_ENABLED` / `SMTP_SIMULATE_FAILURE` | Toggle and test the safe-side-effect path |
| `MAX_SUBMISSION_PAYLOAD_BYTES` | Oversized-payload rejection threshold |

---

## 5. API Endpoints

### Auth
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | – | Create a new customer account |
| POST | `/auth/login` | – | Exchange email/password for a JWT |

### Widgets (admin, tenant-isolated)
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/widgets` | JWT | Create a widget |
| GET | `/widgets` | JWT | List your widgets |
| GET | `/widgets/{id}` | JWT | Get one of your widgets |
| PUT | `/widgets/{id}` | JWT | Update one of your widgets |
| DELETE | `/widgets/{id}` | JWT | Delete one of your widgets |
| GET | `/widgets/{id}/embed` | JWT | Get the one-line embed snippet |

### Public delivery & capture
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/widgets/{id}/config` | – | Small, cached, ETag'd public config JSON |
| GET | `/widget.js` | – | The embeddable script (`?id=WIDGET_ID`) |
| POST | `/submissions` | – | Public submission endpoint (rate limited, validated, spam-checked) |

### Dashboard
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/dashboard` | JWT | Totals, per-widget counts, recent submissions, geo breakdown |

### Misc
| Method | Path | Description |
|---|---|---|
| GET | `/` | Basic service info |
| GET | `/health` | Health check |
| GET | `/docs` | Swagger UI |

---

## 6. Feature Notes

**Geo enrichment fallback chain** — `app/services/geo.py` defines three mock
providers. `GeoEnrichmentService.enrich()` tries provider 1, then 2, then 3,
recording each failure along the way. Disable provider 1 via
`GEO_PROVIDER_1_ENABLED=false` (or pass a custom provider list, as the tests
do) to exercise the fallback path. If every provider fails or is disabled,
enrichment returns a safe "Unknown" payload instead of raising.

**Spam protection** — `app/services/spam.py` implements both a honeypot
field (any non-empty value on the hidden field is treated as a bot) and a
lightweight content heuristic (excessive links, ALL-CAPS shouting, empty
content). Submissions are still stored and acknowledged even when flagged as
spam, so a bot gets no signal that it was detected, but `is_spam` /
`spam_score` are recorded for the dashboard/admin to review.

**Safe side effects** — `app/services/notifications.py` attempts a
confirmation email and/or webhook (per-widget config) *after* the submission
row is already committed, wrapped in a try/except that always swallows
errors. `SMTP_SIMULATE_FAILURE=true` lets you force the email path to fail
to prove the request still returns `201`.

**Rate limiting** — `app/services/rate_limiter.py` is an in-memory
sliding-window limiter keyed by `(ip_address, widget_id)`, applied only to
`POST /submissions`. It's process-local by design (no Redis dependency) so
`docker compose up` works with zero extra infrastructure; swap in Redis for
a multi-instance deployment.

**Oversized payload rejection** — the submission endpoint checks
`Content-Length` up front and also measures the actual body length, returning
`413` if either exceeds `MAX_SUBMISSION_PAYLOAD_BYTES`.

---

## 7. How to Test

```bash
pip install -r requirements.txt
pytest
```

The test suite (`app/tests/`) uses an in-memory SQLite database (via a
`get_db` dependency override) so it never touches your real database, and
covers:

- `test_auth.py` — registration, login, invalid/missing token handling
- `test_widgets.py` — CRUD, embed snippet generation, tenant isolation
- `test_config_endpoint.py` — public config payload, Cache-Control/ETag,
  CORS header, 304 conditional requests, `widget.js` serving
- `test_submissions.py` — success path, CORS preflight, validation failures,
  oversized payload (`413`), honeypot spam flagging, unknown widget (`404`)
- `test_rate_limit.py` — per-(IP, widget) throttling and isolation between widgets
- `test_geo.py` — provider 1 success, provider 1 failure → fallback, full
  chain exhaustion, providers disabled via settings

Run with coverage: `pytest --cov=app`

---

## 8. Project Structure

```
.
├── app/
│   ├── auth/                 # /auth/register, /auth/login
│   ├── widgets/               # widget CRUD, embed, public config, widget.js
│   ├── submissions/           # public POST /submissions
│   ├── dashboard/              # GET /dashboard
│   ├── services/               # geo, spam, notifications, rate limiter
│   ├── repositories/           # SQLAlchemy data access
│   ├── models/                  # ORM models
│   ├── schemas/                  # Pydantic schemas
│   ├── middleware/                # rate-limit dependency
│   ├── utils/                      # security (hashing, JWT)
│   ├── tests/                       # pytest suite
│   ├── config.py
│   ├── database.py
│   └── main.py
├── static/widget.js
├── customer-site/index.html
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pytest.ini
├── .env.example
└── README.md
```

---

## 9. Known Limitations / Next Steps

- Rate limiting is in-memory and per-process; a horizontally scaled
  deployment should back it with Redis.
- Email/webhook delivery is simulated (no real SMTP/HTTP provider wired up
  beyond a real `httpx` POST for webhooks) — swap in a real mail provider
  for production use.
- The dashboard is a JSON API; a dedicated HTML/JS admin UI could be layered
  on top of it if desired.
#   f l y r a n k - w i d g e t - p l a t f o r m  
 #   f l y r a n k - w i d g e t - p l a t f o r m  
 #   f l y r a n k - w i d g e t - p l a t f o r m  
 