# Research Task Analytics

A full-stack research task management and completion-forecasting platform built with **FastAPI**, **PostgreSQL 16**, **React**, **TypeScript**, and **Material UI**.

**Live Production Deployment:** [https://research-tasks-web.onrender.com/](https://research-tasks-web.onrender.com/)

---

## Overview

Research Task Analytics provides individual researchers with a multi-tenant workspace to organize research tasks, track completion turnaround times, and forecast near-term output using historical completion trends.

The system is designed around strict tenant isolation, server-enforced data integrity, reproducible database query optimization, and containerized CI/CD delivery.

### Core Capabilities
- **Authentication & Multi-Tenant Isolation:** Argon2id password hashing (`pwdlib[argon2]`), stateless Bearer JWT authentication, user-scoped SQL queries across every endpoint, and user-scoped client query caching.
- **Task Management Workspace:** Full CRUD operations with client-side pagination, status and priority filtering, case-insensitive title/description search, custom SQL `CASE` ordering, and automatic server-managed `completed_at` lifecycle transitions.
- **Real-Time Analytics & Forecasting:** Live KPI summary cards, status and priority distributions, 28-day UTC completion activity histograms, and a 7-day completion forecast driven by a 28-day simple moving average.
- **Database Performance Optimization:** Composite partial indexing (`idx_tasks_user_completed`) benchmarked on 50,000 synthetic rows, achieving a **3.29x database execution speedup** and **95.5% reduction in shared buffer accesses** via a PostgreSQL **Index-Only Scan** (`Heap Fetches: 0`).
- **Containerized Stack & Automated CI/CD:** Multi-stage Docker builds, Nginx reverse proxy with security headers, a two-stage GitLab CI/CD pipeline (`.gitlab-ci.yml`), a Render Infrastructure-as-Code Blueprint (`render.yaml`), and an AWS EC2 deployment runbook.

---

## Live Demo and Screenshots

**Hosted Application:** [https://research-tasks-web.onrender.com/](https://research-tasks-web.onrender.com/)

### Analytics Dashboard
![Analytics Dashboard](docs/screenshots/dashboard.png)

### Task Management
![Task Management](docs/screenshots/tasks.png)

### Sign In
![Sign In](docs/screenshots/login.png)

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend API** | Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, Uvicorn |
| **Authentication & Security** | `pwdlib[argon2]==0.2.1` (Argon2id), PyJWT (HS256 Bearer tokens), CORS middleware |
| **Database** | PostgreSQL 16 (`CHECK` constraints, UUID primary keys, composite partial indexing) |
| **Frontend Application** | React, TypeScript, Vite 8, Material UI (MUI), MUI X Data Grid, MUI X Charts |
| **Client State & Routing** | TanStack Query (user-scoped cache keys), React Router, `sessionStorage` JWT persistence |
| **Reverse Proxy & Containers** | Docker, Docker Compose, Nginx (`stable-alpine`), non-root backend runtime |
| **Testing & Quality** | `pytest`, `ruff`, Vitest, React Testing Library, ESLint, TypeScript (`tsc`) |
| **CI/CD & Hosting** | GitLab CI/CD (`.gitlab-ci.yml`), Render Blueprint (`render.yaml`), AWS EC2 runbook |

---

## System Architecture and Data Model

### Layered Backend Structure
The FastAPI service follows a strict separation of concerns:
1. **Routers (`app/api/`):** HTTP request parsing, dependency injection, status codes, and OpenAPI schema generation.
2. **Services (`app/services/`):** Business rules, Argon2id password verification, JWT issuance, server-controlled `completed_at` transitions, statistics aggregation, and 28-day moving average forecasting.
3. **Repositories (`app/repositories/`):** Parameterized SQLAlchemy 2.0 queries scoped by `user_id` so cross-user data access is impossible at the data-access layer.
4. **Models & Migrations (`app/models/`, `alembic/`):** Declarative ORM models backed by versioned Alembic migrations.

### Database Schema
- **`users`**: `id` (UUID PK), `email` (unique, normalized lowercase), `hashed_password` (Argon2id), `created_at` (UTC).
- **`tasks`**: `id` (UUID PK), `user_id` (FK to `users.id`), `title` (`VARCHAR(200)`), `description` (`TEXT`, nullable), `status` (`todo`, `in-progress`, `done` enforced via PostgreSQL enum), `priority` (`low`, `medium`, `high` enforced via PostgreSQL enum), `created_at` (UTC), `completed_at` (UTC, nullable).
- **Partial Index (`idx_tasks_user_completed`)**: Covering composite index on `(user_id, completed_at) WHERE status = 'done'`, enabling index-only scans for 28-day UTC completion window queries.

---

## Repository Structure

```text
research-task-analytics/
├── backend/
│   ├── alembic/                # Database schema migrations
│   ├── app/
│   │   ├── api/                # FastAPI routers and auth dependencies
│   │   ├── core/               # Settings and SQLAlchemy database/session management
│   │   ├── models/             # User and Task ORM models
│   │   ├── repositories/       # Tenant-scoped database query layer
│   │   ├── schemas/            # Pydantic request/response contracts
│   │   └── services/           # Business logic, stats, and forecasting
│   ├── scripts/
│   │   └── seed_demo.py        # Interactive synthetic demo data generator
│   ├── tests/                  # 21 backend unit, integration, and security tests
│   ├── Dockerfile              # Multi-stage Python 3.12 runtime image
│   └── entrypoint.sh           # Runs Alembic migrations and starts Uvicorn
├── benchmarks/                 # Reproducible PostgreSQL benchmark
├── frontend/
│   ├── src/
│   │   ├── api/                # Typed HTTP client with auth headers & 401 handling
│   │   ├── components/         # AppLayout, KpiCard, TaskFormDialog, etc.
│   │   ├── context/            # AuthContext with cache clearing on login/logout
│   │   ├── pages/              # DashboardPage, TasksPage, LoginPage, RegisterPage
│   │   └── test/               # Vitest component test suites
│   ├── Dockerfile              # Multi-stage Node 26 build + Nginx runtime
│   └── nginx.conf              # SPA fallback, /api reverse proxy, security headers
├── docs/
│   ├── ARCHITECTURE.md         # System topology, schema, and forecasting math
│   ├── PERFORMANCE.md          # Benchmark methodology and EXPLAIN ANALYZE plans
│   ├── DEPLOYMENT.md           # AWS EC2 production deployment and rollback guide
│   └── screenshots/            # Verified UI screenshots from Render deployment
├── .gitlab-ci.yml              # Two-stage test and container build pipeline
├── docker-compose.yml          # Local multi-container orchestration
└── render.yaml                 # Render Infrastructure-as-Code Blueprint
```

---

## Quick Start (Docker Compose)

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env and set a strong JWT_SECRET_KEY and POSTGRES_PASSWORD
   ```

2. **Build and start PostgreSQL, FastAPI, and Nginx:**
   ```bash
   docker compose up -d --build
   ```

3. **Verify container health:**
   ```bash
   docker compose ps
   curl -i http://127.0.0.1:8080/api/health
   ```

- **Web Application (Nginx):** `http://127.0.0.1:8080`
- **Interactive API Docs (Swagger UI):** `http://127.0.0.1:8000/api/docs`

### Environment Variables

| Variable | Service | Description | Default |
| :--- | :--- | :--- | :--- |
| `POSTGRES_HOST` | Backend | PostgreSQL hostname | `db` |
| `POSTGRES_PORT` | Backend | PostgreSQL port | `5432` |
| `POSTGRES_USER` | Backend / DB | Database user | `research_user` |
| `POSTGRES_PASSWORD` | Backend / DB | Database password | Required in `.env` |
| `POSTGRES_DB` | Backend / DB | Database name | `research_tasks` |
| `JWT_SECRET_KEY` | Backend | HMAC signing secret for JWTs | Required in `.env` |
| `JWT_ALGORITHM` | Backend | JWT signing algorithm | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Backend | Access token lifetime in minutes | `60` |
| `CORS_ORIGINS` | Backend | Allowed frontend origins | `http://localhost:8080` |
| `VITE_API_BASE_URL` | Frontend | Base path for API requests | `/api` |

---

## Seeding Synthetic Demo Data

`backend/scripts/seed_demo.py` creates isolated demonstration accounts populated with realistic research tasks distributed over a 45-day window (`~68%` done, `~14%` in-progress, `~18%` to-do).

From the repository root with Docker Compose running:

```bash
docker compose exec backend python scripts/seed_demo.py --email demo-researcher@example.com --tasks 120
docker compose exec backend python scripts/seed_demo.py --email demo-collaborator@example.com --tasks 30
```

- Passwords are entered privately via interactive terminal prompt (`getpass`) rather than hardcoded in source control.
- The script refuses to overwrite or modify existing accounts and is never executed automatically during container startup.
- For host-based execution against a local or remote PostgreSQL instance, activate `backend/.venv` and pass `POSTGRES_*` (and `PGSSLMODE=require` for managed cloud databases) inline.

---

## Local Development and Automated Testing

### Backend (Python 3.12 + PostgreSQL 16)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

ruff check app tests
alembic upgrade head
POSTGRES_DB=research_tasks_test alembic upgrade head
pytest -v
```

### Frontend (Node 26 LTS + Vite + TypeScript)
```bash
cd frontend
npm ci
npm run lint
npm run typecheck
npm test
npm run build
npm run dev   # http://localhost:5173 (proxies /api -> 127.0.0.1:8000)
```

---

## Verified Automated Test Results

Executed locally on commit `9ca7c06` against PostgreSQL 16, Python 3.12.16, and Node 26:

| Suite | Command | Coverage Scope | Result | Duration |
| :--- | :--- | :--- | :--- | :--- |
| **Backend Lint** | `ruff check app tests` | PEP 8, import sorting, bugbear rules | Passed (0 issues) | < 1s |
| **Backend Test Suite** | `pytest -v` | Auth (`6`), Forecast (`4`), Security (`2`), Stats (`4`), Tasks (`5`) | **21 passed, 0 failed** | 1.89s |
| **Frontend Lint** | `npm run lint` | ESLint TypeScript & React hooks rules | Passed (0 errors) | < 1s |
| **Frontend Typecheck** | `npm run typecheck` | Strict TypeScript compilation (`tsc -b --noEmit`) | Passed (0 errors) | < 1s |
| **Frontend Unit Tests** | `npm test` | `DashboardPage`, `TaskFormDialog`, `LoginPage` | **3 files, 9 passed, 0 failed** | 1.72s |
| **Frontend Build** | `npm run build` | TypeScript + Vite 8.4.2 production bundle | Succeeded | 0.36s |

---

## Performance Benchmark Summary (50,000 Synthetic Rows)

Measured via `python benchmarks/benchmark_forecast.py` on PostgreSQL 16 (`seed=42`, 30,000 target user rows + 20,000 across 4 other users spanning 180 days; 3,256 rows in the 28-day UTC window, 120 measured HTTP requests per implementation after warm-up). All three implementations verified identical JSON outputs (`daily_moving_average=116.29`, `predicted_7_day_total=814.0`).

### Database Execution Plan Comparison
| Implementation | Scan Strategy | Rows Filtered Out | Heap Fetches | Shared Buffers | DB Execution Time |
| :--- | :--- | ---: | ---: | ---: | ---: |
| 1. Python-side aggregation (unindexed) | Bitmap Heap Scan | 26,744 | 421 blocks | 446 | 1.985 ms |
| 2. PostgreSQL-side aggregation (unindexed) | Bitmap Heap Scan + GroupAggregate | 26,744 | 421 blocks | 449 | 2.656 ms |
| 3. PostgreSQL-side aggregation + `idx_tasks_user_completed` | **Index Only Scan** + GroupAggregate | **0** | **0** | **20** | **0.808 ms** |

### End-to-End HTTP Endpoint Latency (`GET /api/forecast`)
| Implementation | Mean | Median | P95 | P99 |
| :--- | ---: | ---: | ---: | ---: |
| 1. Python-side aggregation (unindexed) | 8.66 ms | 7.27 ms | 20.03 ms | 20.50 ms |
| 2. PostgreSQL-side aggregation (unindexed) | 11.47 ms | 12.20 ms | 15.62 ms | 16.12 ms |
| 3. PostgreSQL-side aggregation + `idx_tasks_user_completed` | 12.53 ms | 13.33 ms | 18.69 ms | 20.75 ms |

- **Database Improvement:** Adding `idx_tasks_user_completed` achieved a **3.29x faster database execution time** (`2.656 ms` to `0.808 ms`), eliminated all `26,744` post-scan row filters and `421` heap fetches, and reduced shared buffer accesses by **95.5%** (`449` to `20`).
- **HTTP Latency Interpretation:** While database execution time dropped significantly, end-to-end HTTP mean latency in the local Docker Compose benchmark (`12.53 ms`) was higher than the Python baseline (8.66 ms). Framework, serialization, scheduling and networking overhead are possible contributors but were not independently profiled.
- Full methodology and `EXPLAIN (ANALYZE, BUFFERS)` summary are documented in [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md).

---

## API Reference

All routes are served under the `/api` prefix. Interactive OpenAPI documentation is available at `/api/docs` (raw schema at `/api/openapi.json`). Protected routes require `Authorization: Bearer <access_token>`.

| Method | Route | Auth | Purpose & Query Parameters |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Service and database connectivity check (`200`) |
| `POST` | `/auth/register` | Public | Create user account with email and password (`201`) |
| `POST` | `/auth/login` | Public | Authenticate credentials and return JWT + user profile (`200`) |
| `GET` | `/auth/me` | Bearer | Return currently authenticated user profile (`200`) |
| `GET` | `/tasks` | Bearer | List authenticated user's tasks (`status`, `priority`, `search`, `sort_by`, `sort_order`) |
| `POST` | `/tasks` | Bearer | Create a new task owned by the authenticated user (`201`) |
| `GET` | `/tasks/{task_id}` | Bearer | Retrieve a single task owned by the authenticated user (`200`) |
| `PATCH` | `/tasks/{task_id}` | Bearer | Partially update title, description, status, or priority (`200`) |
| `DELETE` | `/tasks/{task_id}` | Bearer | Delete a task owned by the authenticated user (`204`) |
| `GET` | `/stats` | Bearer | Total, completed, and pending counts, average completion hours, and status/priority breakdowns |
| `GET` | `/forecast` | Bearer | 28-day historical daily completion counts and 7-day moving average predictions |

### Validation and Error Semantics
- **Task Field Constraints:** `title` (1–200 characters, required), `description` (up to 5,000 characters, optional), `status` (`todo`, `in-progress`, `done`), `priority` (`low`, `medium`, `high`). `id`, `user_id`, `created_at`, and `completed_at` are exclusively server-managed.
- **HTTP Error Codes:** `401 Unauthorized` (missing, invalid, or expired JWT), `404 Not Found` (non-existent task or task belonging to another user, preventing ID enumeration), `409 Conflict` (duplicate email registration), `422 Unprocessable Entity` (schema or constraint validation failure).

---

## Forecasting Methodology, Assumptions, and Limitations

- **Observation Window:** Aggregates tasks with `status = 'done'` and non-null `completed_at` grouped by UTC calendar date across the preceding **28 complete UTC days** (excluding the current incomplete UTC day). Days with zero completions are explicitly included as `0`.
- **Forecast Calculation:** Computes the arithmetic mean $\text{SMA}_{28} = \frac{1}{28} \sum_{d=1}^{28} c_d$ and projects that unrounded daily rate uniformly across the next 7 UTC calendar days starting today UTC ($\text{Forecast}_{7\text{d}} = \text{SMA}_{28} \times 7$).
- **Model Limitations:**
  - Predictions are flat across the 7-day horizon and do not model day-of-week seasonality, confidence intervals, or sudden workload shifts.
  - Because the system models current task state rather than an immutable completion event log, reopening or deleting a previously completed task retroactively alters historical daily counts.

---

## Security Architecture and Trade-Offs

- **Password Hashing:** Uses `pwdlib[argon2]` (`PasswordHash.recommended()`) for memory-hard Argon2id password hashing; password hashes are never returned in API responses.
- **Client Token Storage (`sessionStorage` vs. `HttpOnly` Cookies):** Access tokens are stored in `sessionStorage` so sessions clear automatically when the browser tab closes and stateless Bearer requests avoid CSRF complexity. In a higher-sensitivity production deployment sharing a single apex domain, migrating to `HttpOnly; Secure; SameSite=Lax` cookies with anti-CSRF tokens would further harden against XSS token exfiltration.
- **Client Cache Isolation:** Authenticated TanStack Query keys include the active `user.id`, and `queryClient.clear()` executes on login, logout, and `401` unauthorized responses so cached data never bleeds across sessions.
- **Server-Owned Timestamps and Ownership:** `user_id` is derived strictly from the verified JWT subject, and `completed_at` is set or cleared automatically on the server when `status` transitions to or from `done`.

---

## Generative AI Disclosure

I used generative AI tools, including ChatGPT, during the development of this technical assessment. AI assistance included architecture and implementation planning, code generation and refinement, debugging, UI design, test development, performance-analysis guidance, and documentation. I also used AI-assisted tools to review and modify repository files. I ran local verification commands, deployed the application, populated synthetic demo data, and verified the GitLab pipelines, mobile layout and account switching. AI assistance is disclosed here in accordance with the assessment instructions.

---

## Deployment and CI/CD

- **Render Cloud Deployment (`render.yaml`):** Provisions a managed PostgreSQL 16 database (`research-tasks-db`), an always-on Docker FastAPI service (`research-tasks-api` with `/api/health` zero-downtime checks), and a CDN-backed React Static Site (`research-tasks-web`) with rewrite rules proxying `/api/*` to the backend and `/*` to `/index.html`.
- **GitLab CI/CD (`.gitlab-ci.yml`):** Executes automated backend linting (`ruff`), PostgreSQL-backed integration tests (`pytest`), frontend linting (`eslint`), TypeScript checks (`tsc`), Vitest unit tests, production bundle builds, and Docker image builds on pushes to the configured GitLab project.
- **AWS EC2 Production Runbook:** Step-by-step single-host Docker Compose deployment, TLS termination, backup, and rollback procedures are documented in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

---

**GitLab verification:** [Pipeline #3175576029](https://gitlab.com/personal-group7795950/research-task-analytics/-/pipelines/3175576029) passed for the cache-isolation changes; [pipeline #3175628341](https://gitlab.com/personal-group7795950/research-task-analytics/-/pipelines/3175628341) also passed, as shown in the applicant's pipeline verification. These refer to those specific revisions, not subsequent commits.

## Documentation Index

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — System topology, layered backend design, data model, and forecasting math
- [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) — 50,000-row benchmark methodology, latency percentiles, and `EXPLAIN (ANALYZE, BUFFERS)` analysis
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — AWS EC2 production deployment and rollback runbook
