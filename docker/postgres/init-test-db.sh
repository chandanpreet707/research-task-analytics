#!/bin/bash
set -euo pipefail

if [ -n "${POSTGRES_TEST_DB:-}" ]; then
    echo "Ensuring test database exists: ${POSTGRES_TEST_DB}"
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
        SELECT format('CREATE DATABASE %I', '${POSTGRES_TEST_DB}')
        WHERE NOT EXISTS (
            SELECT FROM pg_database WHERE datname = '${POSTGRES_TEST_DB}'
        )\gexec
EOSQL
fi