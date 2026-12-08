# AGENTS.md

Repository-level conventions for AI coding assistants working on `research-task-analytics`.

## Architecture & Stack
- **Style:** Modular monolith. Do not introduce microservices, Kubernetes, or Redis.
- **Backend:** Python 3.12, FastAPI, synchronous SQLAlchemy 2.0, Pydantic v2, Alembic, PostgreSQL 16 (Docker Compose only), PyJWT, `pwdlib` (Argon2).
- **Frontend:** React + TypeScript, Vite, Material UI (MUI), MUI X Data Grid (Community), MUI X Charts (Community), Axios, TanStack Query, React Router.
- **UI Constraint:** Use MUI native theming and `sx` styling exclusively. Do not add Tailwind CSS, shadcn/ui, Recharts, or paid MUI X Pro/Premium features.

## Separation of Concerns
- Keep routers thin; place business logic in `services/` (`AuthService`, `TaskService`, `StatsService`, `ForecastService`) and queries in SQLAlchemy data access modules.
- Use FastAPI dependency injection for DB sessions and `get_current_user`.
- Keep `ForecastService`'s statistical calculation pure and independently unit-testable.

## Database & Business Rules
- Primary keys: UUID. Timestamps: UTC (`TIMESTAMPTZ`).
- Schema changes must go through Alembic migrations.
- `created_at` and `completed_at` are strictly server-controlled:
  - Set `completed_at = now(UTC)` when transitioning to `done`.
  - Preserve `completed_at` when editing an already `done` task.
  - Clear `completed_at = NULL` when reopening a `done` task.
- Return `null` for average completion time when a user has zero completed tasks.

## Security Rules
- Always enforce ownership in DB queries (`WHERE id = :task_id AND user_id = :current_user_id`).
- Return `401` for missing, invalid, or expired JWTs.
- Return `404` for nonexistent tasks or tasks owned by another user (prevent IDOR).
- Never expose `hashed_password` in API responses.
- Never commit `.env`, real secrets, or real user data. Use synthetic data only.

## Testing & Verification
- Run backend integration tests against PostgreSQL (never substitute SQLite).
- Never fabricate test outputs or benchmark measurements.
- Keep `docs/diagrams/*.mmd` synchronized with any architectural changes.