# API Automation Testing Framework

A portfolio-ready **API + Backend Test Automation Framework**, built around a
small but realistic E-Commerce REST API. It demonstrates how a professional
SDET/Automation Engineer tests a backend end to end: **API request → business
logic → database → response**.

```
Python · FastAPI · PostgreSQL · PyTest · Requests/HTTPX · JSON Schema
Allure Reporting · Docker · GitHub Actions
```

---

## 1. Project purpose

Most "API testing" portfolios are a folder of `requests.get()` calls that
check `status_code == 200`. This project is the opposite: a realistic
backend application, tested by a framework that verifies **status codes,
headers, JSON schema, business values, error messages, response time, and
the actual PostgreSQL rows the API claims to have written** — with clean,
reusable clients, environment-driven configuration, and a CI pipeline that
runs smoke tests before the full regression suite.

## 2. Architecture

### 2.1 API architecture

The backend is a single FastAPI service (`app/`) fronting one PostgreSQL
database:

```
Client
  │
  ▼
FastAPI routers  (app/routers/*.py)
  │  auth, users, categories, products, cart, orders, payments, admin
  ▼
Pydantic schemas (app/schemas.py)   -- request/response validation
  │
  ▼
SQLAlchemy models (app/models.py)  -- ORM layer
  │
  ▼
PostgreSQL
```

Domain model:

```
User ──< CartItem >── Product ──< OrderItem >── Order ── Payment
                                                    │
                                                 Category
```

- **Auth**: `POST /auth/register`, `POST /auth/login` issue a JWT
  (`app/auth.py`). Every protected route depends on `get_current_user`;
  admin-only routes additionally depend on `require_admin`.
- **Cart → Order**: an order is created *from* the caller's current cart
  (`POST /orders`), which snapshots each cart line into an `OrderItem`,
  decrements product inventory, and empties the cart — all in one DB
  transaction.
- **Payments**: `POST /payments` calls a **mocked** gateway (no external
  network calls) — a card number ending in an even digit succeeds, odd
  fails, so tests can deterministically exercise both outcomes. Idempotency
  keys are honored: replaying the same key returns the original payment.

### 2.2 Framework architecture

```
api-automation-framework/
│
├── app/                    ← the E-Commerce API under test
│   ├── main.py              FastAPI app, startup, routers
│   ├── models.py            SQLAlchemy ORM models
│   ├── schemas.py           Pydantic request/response models
│   ├── auth.py               JWT + password hashing + auth dependencies
│   ├── config.py / database.py
│   └── routers/              auth, users, categories, products, cart,
│                              orders, payments, admin
│
├── api/                    ← test-side API layer (NOT the app)
│   ├── clients/              one reusable client per resource
│   │   base_client.py        shared HTTP + logging + Allure attachments
│   │   auth_client.py, user_client.py, product_client.py,
│   │   cart_client.py, order_client.py, payment_client.py
│   └── schemas/               JSON Schemas for contract testing
│
├── database/                ← independent DB verification layer
│   ├── connection.py          separate SQLAlchemy engine from the app's own
│   └── queries.py             raw SQL used to verify what the API persisted
│
├── config/settings.py       ← env-driven test configuration (dev/test/staging)
├── test_data/generators.py  ← random users/products/cards, boundary/invalid data
├── utils/logger.py, helpers.py
│
├── tests/
│   ├── conftest.py           shared fixtures (see §5)
│   ├── smoke/                critical-path checks, run first in CI
│   ├── auth/                 register, login, token validity, authorization
│   ├── users/                CRUD + validation
│   ├── products/             CRUD + search/filter/pagination
│   ├── cart/                 add/update/remove/clear + boundaries
│   ├── orders/                lifecycle + DB + inventory verification
│   ├── payments/              success/fail/duplicate/idempotency
│   └── e2e/                   the full purchase-journey scenario
│
├── docker/                  Dockerfile.app, Dockerfile.tests
├── .github/workflows/ci.yml
├── requirements.txt, pytest.ini, .env.example, docker-compose.yml
```

**Why `api/` (test clients) is separate from `app/` (the application)**:
tests never import the app's internal objects — they talk to it purely over
HTTP, the way a real API consumer would. `database/` intentionally opens a
*second*, independent connection to PostgreSQL so tests verify actual
persisted rows rather than trusting the app's in-process state.

### 2.3 Database architecture

Tables: `users`, `categories`, `products`, `cart_items`, `orders`,
`order_items`, `payments`. Key constraints:

- `cart_items(user_id, product_id)` is unique — adding the same product
  twice merges quantities instead of creating duplicate rows.
- `products.price >= 0`, `products.inventory_count >= 0`,
  `cart_items.quantity > 0`, `order_items.quantity > 0` are enforced with
  `CHECK` constraints, not just application code.
- `payments.order_id` is unique — one order can have at most one payment.
- `payments.idempotency_key` is unique — the app looks this up before
  creating a new payment row.

For this demo, tables are created with `Base.metadata.create_all()` on
application startup rather than via Alembic migrations, to keep setup to a
single command. See [§13 Limitations](#13-limitations--future-improvements)
for the production alternative.

## 3. How authentication works

1. `POST /auth/register` hashes the password with **bcrypt** (via
   `passlib`) and stores the user.
2. `POST /auth/login` verifies the password and returns a **JWT**
   (`HS256`, configurable expiry) containing the user's id (`sub`) and
   role.
3. Protected routes require `Authorization: Bearer <token>`. FastAPI's
   `get_current_user` dependency decodes and validates the token, then
   loads the user from the database.
4. `require_admin` additionally checks `role == "admin"`, used on
   product mutation and admin-only routes.
5. Ownership checks (e.g. "can this user view this order?") are done
   explicitly in each route — a customer can only see their own cart,
   orders, and payments; an admin can see everyone's.

## 4. How API tests work

Every resource has a **client** (`api/clients/*.py`) that wraps `httpx`:
tests never call `requests.get()` directly. Every request/response pair is
logged and attached to the Allure report (with passwords, tokens, and card
numbers redacted — see `utils/logger.py`).

```python
def test_register_success(self, auth_client):
    user = random_user()
    response = auth_client.register(user.email, user.password, user.full_name)

    assert response.status_code == 201
    body = response.json()
    jsonschema.validate(instance=body, schema=USER_OUT_SCHEMA)
    assert body["email"] == user.email
    assert "password" not in body
```

Every meaningful test validates more than a status code: **status code,
headers, JSON Schema, required fields, data types, specific field values,
and — for the important flows — response time and error message content.**

## 5. Fixture design (`tests/conftest.py`)

Fixtures are layered so tests stay short and declarative:

```
config
  └── auth_client / product_client / ... (unauthenticated clients)
        └── registered_user   (fresh random user via POST /auth/register)
              └── auth_token   (JWT from POST /auth/login)
                    └── authed_*_client   (client pre-loaded with the token)
                          └── sample_product   (admin-created product, auto-cleaned-up)
                                └── cart_with_item   (product added to cart, qty=2)
                                      └── created_order   (order created from that cart)
```

`seed_admin` is a session-scoped `autouse` fixture: it registers (or
reuses) one admin account per test session and promotes it to `admin` via
a direct SQL `UPDATE` — the public API intentionally has no self-service
way to become an admin. `admin_token` / `admin_*_client` build on it.

This means most tests need only the fixture for the state they actually
require:

```python
def test_add_to_cart(self, authed_cart_client, sample_product):
    response = authed_cart_client.add_item(sample_product["id"], quantity=2)
    assert response.status_code == 201
```

## 6. How DB validation works

`database/queries.py` runs plain SQL (via a second SQLAlchemy engine, see
§2.2) so tests confirm what's actually **in PostgreSQL**, independent of
what the API claims:

```python
@pytest.mark.db
def test_order_and_order_items_exist_in_database(created_order, sample_product):
    db_order = get_order_by_id(created_order["id"])
    assert db_order["user_id"] == created_order["user_id"]

    db_items = get_order_items(created_order["id"])
    assert len(db_items) == 1
    assert db_items[0]["quantity"] == 2
```

Patterns implemented:
- **CRUD verification** — every create/update/delete has a matching
  `@pytest.mark.db` test reading the row directly.
- **Referential integrity** — order → order_items → products chain is
  checked; deleting a product referenced by an order returns `409`
  instead of corrupting the DB (see §12).
- **Transaction / consistency validation** — `sum_order_items_total()`
  independently recomputes an order's total from its line items and
  compares it against the API's reported `total_amount`.
- **API ↔ DB comparison** — inventory decrement on order creation and
  restock on cancellation are verified against the DB, not just the API
  response.

## 7. The end-to-end scenario (`tests/e2e/test_full_purchase_flow.py`)

The flagship demonstration test, wrapped in Allure `step()`s so each stage
shows individually in the report:

```
Register → Login → Get Token → Create Product (admin) →
Add Product to Cart → Checkout → Create Order → Mock Payment →
Verify Order API → Verify Order in Database → Verify Inventory
```

It asserts API responses **and** independently queries PostgreSQL for the
order, order_items, payment, and product inventory — proving the API,
business logic, and database layers all agree.

## 8. Running locally (without Docker)

Prerequisites: Python 3.12+, a running PostgreSQL instance.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# edit .env if your Postgres isn't on localhost:5432 with postgres/postgres

# 3. Create the database (once)
createdb ecommerce_dev   # or: psql -c "CREATE DATABASE ecommerce_dev;"

# 4. Start the API (creates tables automatically on startup)
uvicorn app.main:app --reload

# 5. In a second terminal, run the tests
pytest
```

## 9. Running with Docker

```bash
# Start Postgres + the API
docker compose up -d db api

# Run the full test suite against them (separate profile so it doesn't
# start automatically with `docker compose up`)
docker compose --profile test run --rm tests

# Tear everything down
docker compose down -v
```

```
docker-compose.yml
    │
    ├── db     (PostgreSQL 16)
    ├── api    (FastAPI app, built from docker/Dockerfile.app)
    └── tests  (pytest + Allure, built from docker/Dockerfile.tests)
```

`reports/` is bind-mounted from the `tests` container so Allure results
land on the host at `./reports/allure-results`.

## 10. Running smoke vs. regression vs. full suite

The same suite, filtered by marker — **no test code changes needed**:

```bash
pytest -m smoke        # critical path only, fast (~3s)
pytest -m regression   # full functional + validation + DB suite
pytest -m e2e           # just the end-to-end purchase scenario
pytest -m db             # only tests that verify database state
pytest                  # everything
pytest -n auto           # parallel execution (pytest-xdist)
pytest --reruns 1        # retry flaky tests once (use sparingly — see below)
```

Switching environments is an environment-variable change, not a code
change:

```bash
TEST_ENV=staging API_BASE_URL=https://staging.example.com \
TEST_DATABASE_URL=postgresql+psycopg2://... pytest -m regression
```

## 11. Generating Allure reports

```bash
pytest --alluredir=reports/allure-results

# Requires the Allure commandline (separate from allure-pytest):
#   brew install allure          (macOS)
#   scoop install allure          (Windows)
#   or download from https://github.com/allure-framework/allure2/releases
allure serve reports/allure-results
```

The report shows passed/failed/skipped counts, execution time per test,
test categories (via `@allure.feature` / `@allure.story`), and for every
API call: the request, the response, and (for `@pytest.mark.db` tests) the
database assertions — all with secrets redacted. In CI, raw
`allure-results` are uploaded as a workflow artifact (see §12) since GitHub
Actions runners don't have a Java runtime pre-installed for `allure2`
without an extra step.

## 12. CI/CD (`.github/workflows/ci.yml`)

```
Push / PR
   │
   ▼
Job: smoke        -- spins up Postgres + the API, runs `pytest -m smoke`
   │  (fails fast if the critical path is broken)
   ▼
Job: api-tests     -- same setup, runs the regression suite in parallel
   │                  (pytest-xdist), with 1 retry for genuinely flaky
   │                  tests (pytest-rerunfailures)
   ▼
Uploads: allure-results, api server log  (as workflow artifacts)
```

A `workflow_dispatch` input lets you manually trigger `smoke`,
`regression`, or `full` from the Actions tab. Postgres runs as a GitHub
Actions **service container**; the app starts directly via `uvicorn` in
the runner (no Docker layer needed in CI, which keeps the pipeline fast).

## 13. Limitations & future improvements

This project is intentionally scoped so one person can build, run, and
explain every part of it. Known simplifications:

- **No Alembic migrations** — schema changes would need a migration tool
  in a real production setup; `create_all()` is fine for a demo but isn't
  how you'd manage schema evolution over time.
- **Mock payments only** — no real payment gateway integration (Stripe,
  etc.); the mock is deterministic by design so tests don't depend on
  external services or test-mode card numbers.
- **No refresh tokens** — access tokens simply expire; a production
  system would add refresh-token rotation.
- **Concurrency**: inventory decrement uses a straightforward
  read-then-write inside one transaction, not row-level locking
  (`SELECT ... FOR UPDATE`). Under heavy concurrent checkout traffic this
  could allow a narrow overselling race — a good "future improvement" to
  point at in an interview.
- **Rate limiting** is not implemented at the app level.
- **`pytest-rerunfailures`** is included and configured, but used sparingly
  and only makes sense for genuinely environment-flaky conditions (e.g.
  eventual consistency), not to mask deterministic bugs — see
  `utils/helpers.retry()` docstring for the same philosophy applied to
  ad-hoc DB polling.

Future improvements: Alembic migrations, contract testing against an
OpenAPI diff (schema-drift detection in CI), load/performance testing
(Locust), mutation testing to measure assertion strength, and a real
sandboxed payment provider integration.

## 14. Example test cases

| Area | Example | What it proves |
|---|---|---|
| Auth | `test_register_extra_unexpected_field_is_ignored` | A client can't self-assign `role: admin` at registration |
| Auth | `test_token_signed_with_wrong_secret_is_rejected` | JWT signature is actually verified, not just decoded |
| Products | `test_inactive_products_excluded_from_listing` | Soft-deleted products don't leak into public search |
| Cart | `test_cart_quantity_beyond_current_stock_is_rejected` | Merging cart quantities re-checks inventory, not just the delta |
| Orders | `test_order_creation_decrements_inventory` (`@pytest.mark.db`) | Inventory actually drops in PostgreSQL, not just in the API response |
| Payments | `test_idempotent_replay_returns_same_payment` | Replaying an idempotency key never double-charges |
| E2E | `test_full_purchase_flow` | The whole system agrees with itself, API and DB both |

While building this suite, it caught three real backend bugs before they
shipped: a cart-merge inventory check that only validated the *added*
quantity (not the new total), a payment endpoint that returned the wrong
HTTP status for a duplicate-payment attempt because two checks were in the
wrong order, and an unhandled database `IntegrityError` (raw `500`) when
deleting a product still referenced by an order. All three are fixed in
`app/`, and the tests that caught them stayed in the suite as regression
guards.

## 15. Sample test execution

```
$ pytest -m smoke
....                                                                    [100%]
4 passed in 2.78s

$ pytest
........................................................................ [ 62%]
............................................                            [100%]
116 passed in 69.67s
```

---

**Tech stack summary**: FastAPI, SQLAlchemy, Pydantic v2, PostgreSQL,
python-jose (JWT), passlib/bcrypt · PyTest, httpx, jsonschema,
allure-pytest, Faker, pytest-xdist, pytest-rerunfailures · Docker &
Docker Compose · GitHub Actions.
