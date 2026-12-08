# Performance Engineering & Benchmark Methodology

## Objective
Measure and optimize `GET /api/forecast` latency on a reproducible synthetic dataset while verifying identical forecast outputs across all implementations.

## Compared Implementations
1. **Baseline (Python-side aggregation, unindexed):** Query only `completed_at` timestamps for the target user, `status = 'done'`, and the 28-day UTC historical window, then bucket counts by UTC date in Python.
2. **PostgreSQL-side aggregation (unindexed):** Push filtering and `DATE_TRUNC('day', completed_at AT TIME ZONE 'UTC')` grouping into PostgreSQL, returning only daily totals.
3. **PostgreSQL-side aggregation + Composite Partial Index:** Run the same PostgreSQL aggregation query with:
   ```sql
   CREATE INDEX idx_tasks_user_completed
   ON tasks (user_id, completed_at)
   WHERE status = 'done';