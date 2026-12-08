# Research Task Analytics

A full-stack task management and completion-forecasting platform built with **FastAPI**, **PostgreSQL 16**, **React**, **TypeScript**, and **Material UI**.

## Key Features
- **JWT Authentication & Tenant Isolation:** Bcrypt password hashing, Bearer JWT tokens, and strict `user_id`-scoped queries across all CRUD and analytics endpoints.
- **Task Management Workspace:** Server-backed filtering (`status`, `priority`), case-insensitive search, custom SQL `CASE` priority/status sorting, and full CRUD via MUI X Data Grid.
- **Real-Time Analytics Dashboard:** Live KPI cards, status/priority breakdowns, 28-day UTC historical completion chart, and 7-day moving average forecast via MUI X Charts.
- **Query Optimization & Benchmarking:** Reproducible 50,000-row benchmark demonstrating a PostgreSQL **Index-Only Scan** (`Heap Fetches: 0`) via composite partial indexing.
- **Automated CI/CD & Containerization:** Multi-stage Docker builds, Nginx reverse proxy, and a two-stage GitLab CI/CD pipeline (`.gitlab-ci.yml`).

---

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Edit .env and set a strong JWT_SECRET_KEY and POSTGRES_PASSWORD
docker compose up -d --build
```

Verify the stack:
```bash
docker compose ps
curl -i [http://127.0.0.1:8080/api/health](http://127.0.0.1:8080/api/health)
```

- **Web Application (Nginx):** `http://127.0.0.1:8080`
- **API Documentation (Swagger UI):** `http://127.0.0.1:8000/api/docs`

### Optional: Seed Synthetic Demo Data
With the database running and backend `.venv` active:
```bash
cd backend
python scripts/seed_demo.py
```
Demo credentials (synthetic data only):
- `researcher@example.com` / `DemoPassword123!` (120 tasks)
- `collaborator@example.com` / `DemoPassword123!` (30 tasks)

---

## Local Development & Automated Testing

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
npm run typecheck
npm test
npm run build
npm run dev   # http://localhost:5173 (proxies /api -> 127.0.0.1:8000)
```

---

## Performance Benchmark Summary (50,000 Synthetic Rows)

Measured via `python benchmarks/benchmark_forecast.py` on PostgreSQL 16 (`seed=42`, 30,000 target user rows + 20,000 across 4 other users spanning 180 days; 3,256 rows in the 28-day UTC window). All three implementations verified identical JSON outputs (`daily_moving_average=116.29`, `predicted_7_day_total=814.0`).

| Implementation | Scan Strategy | Rows Filtered Out | Heap Fetches | Shared Buffers | DB Execution Time |
|---|---|---:|---:|---:|---:|
| 1. Python-side aggregation (unindexed) | Bitmap Heap Scan | 26,744 | 421 blocks | 446 | 1.985 ms |
| 2. PostgreSQL-side aggregation (unindexed) | Bitmap Heap Scan + GroupAggregate | 26,744 | 421 blocks | 449 | 2.656 ms |
| 3. PostgreSQL-side aggregation + `idx_tasks_user_completed` | **Index Only Scan** + GroupAggregate | **0** | **0** | **20** | **0.808 ms** |

- **3.29x faster database execution** (2.656 ms to 0.808 ms) and **95.5% reduction in buffer I/O** (449 to 20 shared buffers).
- Full methodology, HTTP latency percentiles, and `EXPLAIN (ANALYZE, BUFFERS)` plans are documented in [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md).

---

## Security & Architectural Trade-Offs
- **JWT in `sessionStorage` vs. `HttpOnly` Cookies:** Tokens are stored in `sessionStorage` so they clear automatically when the browser tab closes and avoid CSRF complexity on stateless Bearer APIs. In a higher-sensitivity production environment behind a shared domain, migrating to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF protection further mitigates XSS token exfiltration.
- **Server-Owned Timestamps & Ownership:** `user_id`, `created_at`, and `completed_at` are exclusively controlled by the backend; client payloads cannot assign tasks to other users or spoof completion timestamps.

## Documentation Index
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — System topology, data model, and forecasting math
- [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) — 50,000-row benchmark methodology and `EXPLAIN (ANALYZE, BUFFERS)` analysis
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — AWS EC2 production deployment and rollback runbook