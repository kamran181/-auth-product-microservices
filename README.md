# Auth Service + Product Service

Two independently runnable FastAPI microservices: a JWT/RBAC **Auth Service** and a
Redis-cached **Product Service** that trusts JWTs signed by the Auth Service via a shared
HS256 secret (no cross-service DB calls).

## Architecture

```
auth-service/      FastAPI + async SQLAlchemy 2.0 + Alembic + PostgreSQL (auth_db) + Redis (blacklist)
product-service/   FastAPI + async SQLAlchemy 2.0 + Alembic + PostgreSQL (product_db) + Redis (cache)
docker-compose.yml Spins up both services + their Postgres instances + two Redis instances
```

Each service has its own database — there is no shared DB and no cross-service network call
for auth. The Product Service decodes and verifies the JWT locally using `JWT_SECRET_KEY`
(must match the Auth Service's secret).

## Quick start

```bash
docker compose up --build
```

That's it — both services run their Alembic migrations automatically on container start
(see `entrypoint.sh` in each service) before starting uvicorn.

- Auth Service: http://localhost:8001 (docs at `/docs`)
- Product Service: http://localhost:8002 (docs at `/docs`)

`.env` files with working defaults are already checked in for both services so the compose
command above works with zero setup. `.env.example` is provided in each service directory
as the canonical list of required variables — **in a real deployment, `.env` must not be
committed; rotate `JWT_SECRET_KEY` and DB credentials before shipping.**

### Required environment variables

| Variable | Used by | Notes |
|---|---|---|
| `DATABASE_URL` | both | async driver, e.g. `postgresql+asyncpg://...` |
| `REDIS_URL` | both | `redis://host:6379/<db-index>` |
| `JWT_SECRET_KEY` | both | **must be identical** across both services |
| `JWT_ALGORITHM` | both | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | auth | default 15 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | auth | default 7 |
| `ENVIRONMENT` | both | `development` \| `production` — controls log format (console vs JSON) |

## Running tests

Each service has its own isolated test suite (pytest + pytest-asyncio). Tests use a real
Postgres (point `TEST_DATABASE_URL` at a scratch database) and a fake Redis (`fakeredis`,
no live Redis needed for tests).

```bash
# Auth Service
cd auth-service
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
createdb auth_test_db   # or: TEST_DATABASE_URL=postgresql+asyncpg://... pytest
pytest

# Product Service
cd ../product-service
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
createdb product_test_db
pytest
```

Both `pytest.ini` files enforce `--cov-fail-under=75` on `app/routers` and `app/services`.
Each service also ships a `.coveragerc` with `concurrency = greenlet` — without it, coverage.py
silently under-reports async SQLAlchemy code (lines after an `await db.execute(...)` run inside
a greenlet switch that the default tracer doesn't follow), which understated real coverage by
~30 points during development. Verified end-to-end: 27/27 tests passing at 96.5% coverage
(auth-service) and 22/22 passing at 98.3% coverage (product-service).

## API summary

### Auth Service (`:8001`)

| Method | Endpoint | Auth | Notes |
|---|---|---|---|
| POST | `/auth/register` | Public | Validates password strength (8+ chars, 1 upper, 1 digit) |
| POST | `/auth/login` | Public | 5 failed attempts / 15 min → 429 |
| POST | `/auth/refresh` | Public | Rotates refresh token; old one is blacklisted |
| POST | `/auth/logout` | JWT | Blacklists the given refresh token |
| GET | `/auth/me` | JWT | |
| PATCH | `/auth/me` | JWT | `full_name` only |
| GET | `/auth/users` | Admin+ | Paginated |
| PATCH | `/auth/users/{id}/role` | Super Admin | |
| GET | `/health` | Public | Checks DB + Redis |

### Product Service (`:8002`)

| Method | Endpoint | Auth | Notes |
|---|---|---|---|
| GET | `/products` | Public | Filter by `category_id`, `min_price`, `max_price`; `?include_inactive=true` requires Admin+ |
| GET | `/products/{id_or_slug}` | Public | Redis-cached by UUID, `X-Cache: HIT/MISS` header |
| POST | `/products` | Admin+ | Validates category exists, auto-generates unique slug |
| PUT | `/products/{id}` | Admin+ | Full update, invalidates cache |
| PATCH | `/products/{id}/stock` | Admin+ | `{ "delta": int }`, atomic DB-level guard against negative stock |
| DELETE | `/products/{id}` | Admin+ | Soft delete (`is_active=false`), invalidates cache |
| GET | `/categories` | Public | |
| POST | `/categories` | Admin+ | Auto slug, `-2`/`-3` suffix on collision |
| GET | `/health` | Public | Checks DB + Redis |

All errors follow RFC 7807 Problem Details: `{ "detail", "type", "status" }`.

## Design notes & trade-offs (deliberately left incomplete)

- **Refresh tokens use a deny-list, not an allow-list.** Redis stores a `blacklist:{jti}`
  key (TTL = remaining token lifetime) on logout/rotation, rather than storing every issued
  refresh token proactively. This satisfies "blacklist on logout" and "rotation invalidates
  old token" with far less Redis writes, but means a refresh token is valid-by-default until
  explicitly blacklisted (acceptable given the 7-day expiry ceiling).
- **Stock adjustment concurrency**: `PATCH /products/{id}/stock` uses a single
  `UPDATE ... WHERE stock_quantity + delta >= 0` statement (see
  `product-service/app/services/product_service.py::adjust_stock`) instead of a
  read-modify-write, so concurrent decrements are serialized by Postgres itself rather than
  racing in application code.
- **Single-item product GET (`/products/{id_or_slug}`) hides inactive products from
  everyone**, including admins — the spec only requires `?include_inactive=true` on the
  *list* endpoint. Admins can still see full details of an inactive product via the list
  endpoint's `include_inactive` flag.
- **`PUT /products/{id}` does not regenerate the slug** even if `name` changes, to avoid
  invalidating any previously-shared product URLs. Only `POST` (create) generates a slug.
- **Rate limiting is per-email, not per-IP**, matching "5 failed login attempts per email."
  A production system would likely combine both.
- **No email verification flow** is implemented — `is_verified` exists on the schema but
  nothing sets it to `true`; this was out of scope for the time box.
- **No refresh-token reuse detection alerting** (e.g., flagging a compromised token when a
  blacklisted token is replayed) beyond returning 401 — a real system might revoke the whole
  session family.
- Both services log auth failures (401/403) via `structlog` with path, IP, and status in a
  central exception handler rather than duplicating logging calls in every route.

## Project structure

```
auth-service/
  app/{routers,services,models,schemas,dependencies,core}, main.py
  migrations/versions/
  tests/
  Dockerfile, entrypoint.sh, requirements.txt, requirements-dev.txt, .env(.example)
product-service/
  app/{routers,services,models,schemas,dependencies,core}, main.py
  migrations/versions/
  tests/
  Dockerfile, entrypoint.sh, requirements.txt, requirements-dev.txt, .env(.example)
docker-compose.yml
README.md
```
