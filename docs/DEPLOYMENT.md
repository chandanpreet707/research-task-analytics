# Production Deployment & Rollback Guide (AWS EC2)

## Target Topology
- **Compute:** Ubuntu 24.04 LTS EC2 instance (`t3.small` or larger) running Docker Engine and Docker Compose v2.
- **Networking / Security Group:**
  - Inbound `443/TCP` (HTTPS) and `80/TCP` (redirect to HTTPS) from `0.0.0.0/0`.
  - Inbound `22/TCP` (SSH) restricted to your admin IP only.
  - PostgreSQL port `5432` is **never** exposed publicly (internal Docker network only, or private AWS RDS subnet).
- **TLS Termination:** Place an AWS Application Load Balancer (ACM certificate) or host-level reverse proxy (Caddy / Certbot + Nginx) in front of the frontend container on `127.0.0.1:8080`.

---

## Initial Server Provisioning

1. **Install Docker & Compose plugin on EC2:**
   ```bash
   sudo apt-get update && sudo apt-get install -y ca-certificates curl gnupg
   curl -fsSL [https://get.docker.com](https://get.docker.com) | sudo sh
   sudo usermod -aG docker $USER
   newgrp docker
   ```

2. **Clone repository and create production `.env`:**
   ```bash
   git clone <repo-url> /opt/research-task-analytics
   cd /opt/research-task-analytics
   cp .env.example .env
   chmod 600 .env
   ```

3. **Set production secrets in `.env`:**
   - Generate a strong JWT secret:
     ```bash
     python3 -c "import secrets; print(secrets.token_urlsafe(48))"
     ```
   - Set strong `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, and production `CORS_ORIGINS` (e.g., `https://analytics.yourdomain.com`).

---

## Release Deployment Procedure (Immutable SHA Tags)

1. **Pull verified commit (must have a green GitLab CI pipeline):**
   ```bash
   cd /opt/research-task-analytics
   git fetch origin
   export RELEASE_SHA=$(git rev-parse --short origin/main)
   git checkout "$RELEASE_SHA"
   ```

2. **Take a pre-deployment PostgreSQL backup:**
   ```bash
   mkdir -p backups
   docker compose exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
     | gzip > "backups/pre_deploy_${RELEASE_SHA}_$(date -u +%Y%m%dT%H%M%SZ).sql.gz"
   ```

3. **Build and tag immutable release images, then deploy:**
   ```bash
   docker build -t "research-task-analytics-backend:${RELEASE_SHA}" ./backend
   docker build --build-arg VITE_API_BASE_URL=/api \
     -t "research-task-analytics-frontend:${RELEASE_SHA}" ./frontend

   docker compose up -d --build
   ```
   *(The backend container entrypoint automatically runs `alembic upgrade head` before starting Uvicorn.)*

4. **Post-deploy smoke checks:**
   ```bash
   docker compose ps
   curl -fsS [http://127.0.0.1:8080/api/health](http://127.0.0.1:8080/api/health)
   docker compose logs --tail=50 backend
   ```

---

## Deterministic Rollback Procedure

1. **Identify the last known good commit SHA (`PREVIOUS_SHA`):**
   ```bash
   git log -n 5 --oneline
   export PREVIOUS_SHA=<last_good_sha>
   ```

2. **Check whether the failed release included a schema migration:**
   ```bash
   docker compose exec backend alembic current
   git diff "$PREVIOUS_SHA" HEAD -- backend/alembic/versions/
   ```
   - **If no destructive schema migration occurred:** keep the database at current head (expand-and-contract migrations remain backward-compatible).
   - **If a migration must be reverted:** downgrade explicitly *before* switching code:
     ```bash
     docker compose exec backend alembic downgrade -1
     ```
     *(If data corruption occurred, restore from the pre-deploy `pg_dump` backup in `backups/`.)*

3. **Roll back application containers:**
   ```bash
   git checkout "$PREVIOUS_SHA"
   docker compose up -d --build
   curl -fsS [http://127.0.0.1:8080/api/health](http://127.0.0.1:8080/api/health)
   ```