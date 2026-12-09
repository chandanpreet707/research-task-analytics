# Performance Engineering & Benchmark Methodology

## Objective
Measure and optimize `GET /api/forecast` on a reproducible 50,000-row synthetic dataset while verifying identical forecast outputs across all implementations.

## Test Conditions
- **Hardware / Runtime:** MacBook Air M3 (ARM64, 16 GB RAM), Python 3.12.16, PostgreSQL 16.16 (Docker Compose)
- **Dataset:** 50,000 synthetic task records (`seed=42`; 30,000 for target user, 20,000 across 4 other users spanning 180 UTC days; 3,256 completed tasks in the target 28-day UTC window)
- **Protocol:** `VACUUM ANALYZE tasks` before each phase, 15 warm-up HTTP requests, 120 measured HTTP requests per implementation via `benchmarks/benchmark_forecast.py`
- **Equivalence Verification:** All 3 implementations returned identical JSON (`daily_moving_average=116.29`, `predicted_7_day_total=814.0`).

## Measured Results

### Database Execution (`EXPLAIN (ANALYZE, BUFFERS)`)
| Implementation | Scan Strategy | Rows Filtered Out | Heap Fetches | Shared Buffers | DB Execution Time |
|---|---|---:|---:|---:|---:|
| 1. Python-side aggregation (unindexed) | Bitmap Heap Scan (`ix_tasks_user_id`) | 26,744 | 421 blocks | 446 | 1.985 ms |
| 2. PostgreSQL-side aggregation (unindexed) | Bitmap Heap Scan + GroupAggregate | 26,744 | 421 blocks | 449 | 2.656 ms |
| 3. PostgreSQL-side aggregation + `idx_tasks_user_completed` | **Index Only Scan** + GroupAggregate | **0** | **0** | **20** | **0.808 ms** |

### End-to-End HTTP Latency (120 Measured Requests, Localhost)
| Implementation | Mean | Median | P95 | P99 |
|---|---:|---:|---:|---:|
| 1. Python-side aggregation (unindexed) | 8.66 ms | 7.27 ms | 20.03 ms | 20.50 ms |
| 2. PostgreSQL-side aggregation (unindexed) | 11.47 ms | 12.20 ms | 15.62 ms | 16.12 ms |
| 3. PostgreSQL-side aggregation + `idx_tasks_user_completed` | 12.53 ms | 13.33 ms | 18.69 ms | 20.75 ms |

## Engineering Analysis
1. **Why `COUNT(*)` mattered:** Using `COUNT(id)` initially forced PostgreSQL into a 421-block `Bitmap Heap Scan` to verify `id IS NOT NULL`. Switching to `COUNT(*)` enabled a pure `Index Only Scan` (`Heap Fetches: 0`), cutting database execution time by **3.29×** (2.656 ms → 0.808 ms) and shared buffer accesses by **95.5%** (449 → 20).
2. **End-to-end latency trade-off:** The indexed implementation had a higher mean HTTP latency (12.53 ms versus 8.66 ms for the Python baseline) in this run. Networking, authentication, serialization, scheduling and measurement variation are plausible contributors, but were not independently profiled. The benchmark establishes a database execution and buffer-access improvement, not an end-to-end speedup. Production concurrency benefits remain a hypothesis requiring further testing.
