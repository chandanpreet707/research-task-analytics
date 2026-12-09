# System Architecture

See [architecture diagrams](diagrams/README.md) for the runtime, deployment, domain classes, authentication, forecasting and ownership flows.

## High-Level Topology

```text
Browser (React + MUI SPA)
   |  HTTP/HTTPS (:8080 local / :443 prod)
   v
Nginx Container (Static SPA + Reverse Proxy)
   |-- /          --> /usr/share/nginx/html (try_files SPA fallback)
   |-- /api/*     --> http://backend:8000/api/*
                         |
                         v
                  FastAPI Backend (Uvicorn)
                  |-- API Routers (deps.py, JWT auth, Pydantic schemas)
                  |-- Services (AuthService, TaskService, StatsService, ForecastService)
                  |-- Repositories (UserRepository, TaskRepository, AnalyticsRepository)
                         |
                         v
                  PostgreSQL 16 (Alembic-managed schema)
```

## Backend Design (Layered Architecture)
- **Routers (`app/api/`):** Handle HTTP status codes, query parameter validation, and dependency injection (`get_current_user`). No SQL or business logic lives in routers.
- **Services (`app/services/`):** Enforce domain invariants—password hashing (`pwdlib[argon2]`), JWT signing/verification, `completed_at` lifecycle management, and the database-free moving average algorithm (`build_moving_average_forecast`).
- **Repositories (`app/repositories/`):** Encapsulate all SQLAlchemy 2.0 queries. Every task and analytics query is strictly scoped by `user_id` to guarantee tenant isolation.

## Data Model & Integrity Constraints
- **`users`:** `id (UUID PK)`, `email (unique, normalized lowercase)`, `hashed_password`, `created_at (TIMESTAMPTZ)`.
- **`tasks`:** `id (UUID PK)`, `user_id (FK -> users.id ON DELETE CASCADE)`, `title (VARCHAR 200)`, `description (TEXT)`, `status (ENUM: todo, in-progress, done)`, `priority (ENUM: low, medium, high)`, `created_at (TIMESTAMPTZ)`, `completed_at (TIMESTAMPTZ)`.
- **Database-level `CHECK` constraints:**
  - `ck_tasks_title_not_blank`: `length(btrim(title)) > 0`
  - `ck_tasks_completed_at_matches_status`: enforces `completed_at IS NOT NULL` if and only if `status = 'done'`.
- **Composite Partial Index (`idx_tasks_user_completed`):**
  ```sql
  CREATE INDEX idx_tasks_user_completed
  ON tasks (user_id, completed_at)
  WHERE status = 'done';
  ```
  Paired with sargable UTC range predicates (`completed_at >= start_utc AND completed_at < end_utc`) and `COUNT(*)`, this permits a PostgreSQL **Index-Only Scan** when selected by the query planner, as observed in the benchmark (`Heap Fetches: 0`) for forecasting queries.

## Forecasting Methodology
- **Window:** Last 28 complete UTC calendar days (`[today_utc - 28d, today_utc)`), excluding the current incomplete UTC day to prevent partial-day downward bias.
- **Zero-Fill:** Days with zero completions are explicitly included in the 28-day denominator.
- **Projection:** `daily_moving_average = total_completed_in_window / 28`; `predicted_7_day_total = round(daily_moving_average_raw * 7, 2)` (computed before rounding the daily mean to avoid cumulative rounding drift).

## Frontend Architecture
- **Stack:** Vite, React, TypeScript, Material UI (MUI), MUI X Data Grid, MUI X Charts, TanStack Query, React Router, Axios.
- **State & Caching:** TanStack Query manages server state (user-scoped keys `['tasks', userId, filters]`, `['stats', userId]`, `['forecast', userId]`). Any task mutation (create, update, delete) invalidates all three user-scoped query keys so dashboard metrics stay synchronized immediately.
- **Authentication:** JWTs are stored in `sessionStorage` and attached via an Axios request interceptor. A response interceptor listens for `401` responses and dispatches an `auth:unauthorized` event to sign the user out cleanly.
- **Client isolation:** The authentication provider clears the query cache on sign-out and successful sign-in/registration, and query keys include the authenticated user ID.
