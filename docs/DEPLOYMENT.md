# AWS EC2 Deployment and Rollback (Proposed)

The live demo is deployed on Render. This document describes an alternative AWS EC2 deployment as requested by Task 5; it has not been executed on AWS.

## Infrastructure

Use an Ubuntu EC2 instance with Docker Engine and Compose v2. Allow HTTPS (443) and HTTP (80, redirect to HTTPS) through a host reverse proxy such as Caddy or Nginx, forwarding to the frontend on 127.0.0.1:8080. Restrict SSH (22) to the administrator IP. Do not expose PostgreSQL publicly. Use a DNS name and TLS certificate.

## Initial deployment

Install Docker and Compose using the official Docker installation instructions. Clone the repository, copy .env.example to .env, set a strong database password and JWT secret, set production CORS origins, and restrict the environment file permissions.

```bash
git clone https://github.com/chandanpreet707/research-task-analytics.git
cd research-task-analytics
cp .env.example .env
chmod 600 .env
# Edit .env before proceeding
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:8080/api/health
```

The backend entrypoint applies Alembic migrations before starting Uvicorn. PostgreSQL data persists in the named volume.

## Release and rollback

Deploy only a revision with passing tests and record the current known-good commit before upgrading.

```bash
git rev-parse HEAD
git fetch origin
mkdir -p backups
set -o pipefail
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > "backups/pre-release-$(date -u +%Y%m%dT%H%M%SZ).sql.gz"
# Check that the backup succeeded before proceeding.
git checkout origin/main
docker compose up -d --build
curl -fsS http://127.0.0.1:8080/api/health
docker compose logs --tail=50 backend
```

If smoke checks fail, inspect the logs and identify the previously recorded commit. For backward-compatible schemas, check out the previous revision and rebuild the application containers without deleting the database volume:

```bash
git checkout PREVIOUS_GOOD_COMMIT
docker compose up -d --build
curl -fsS http://127.0.0.1:8080/api/health
```

Replace PREVIOUS_GOOD_COMMIT with the actual SHA. If migrations are incompatible, first review the exact Alembic revisions and choose a tested downgrade or a controlled backup restore; do not blindly downgrade one revision or remove the database volume. Restoring a backup may lose writes since the backup. Prefer backward-compatible migrations and, for larger deployments, registry-hosted immutable images referenced explicitly by Compose.

This is a proposed single-host deployment and recovery procedure, not evidence of an AWS deployment.
