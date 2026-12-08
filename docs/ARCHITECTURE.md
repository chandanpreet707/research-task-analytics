# Architecture Summary

## Overview
`research-task-analytics` is a modular monolithic web application containerized with Docker Compose.

![System Architecture](diagrams/architecture.png)

## Components
1. **Frontend Container (Nginx + React SPA):** Nginx serves the compiled TypeScript/Material UI bundle and reverse-proxies `/api/*` requests to the FastAPI backend over the internal Docker network.
2. **Backend Container (FastAPI):** Organized into thin API routers, a JWT authentication dependency, dedicated domain services (`AuthService`, `TaskService`, `StatsService`, `ForecastService`), and a synchronous SQLAlchemy 2.0 data access layer.
3. **Database Container (PostgreSQL 16):** Stores `users` and `tasks` with UTC timestamps, UUID primary keys, foreign key constraints, and a composite partial index (`idx_tasks_user_completed`) supporting completion analytics.

## Domain Model & Request Flows
![Class Diagram](diagrams/class-diagram.png)

![Sequence Diagram](diagrams/sequence-diagram.png)