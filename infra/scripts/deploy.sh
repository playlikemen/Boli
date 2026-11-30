#!/bin/sh
# One-command deploy/update for the single-host stack. Idempotent.
set -eu
cd "$(dirname "$0")/.."
. ./.env
docker compose up -d --build
docker compose exec -T postgres sh -c 'until pg_isready -U boli_migrate -d boli >/dev/null; do sleep 1; done'
# Set the NOBYPASSRLS app role password from env (bind-mounted init scripts cannot exec under this host's docker).
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U boli_migrate -d boli -q \
  -c "ALTER ROLE boli_app PASSWORD '${BOLI_APP_DB_PASSWORD}'"
docker compose restart gateway
sleep 3
docker compose exec -T gateway python -m boli_gateway.admin seed
