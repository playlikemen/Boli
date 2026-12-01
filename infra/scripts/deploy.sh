#!/bin/sh
# One-command deploy/update for the single-host stack. Idempotent.
set -eu
cd "$(dirname "$0")/.."
. ./.env
docker compose up -d --build postgres valkey
docker compose exec -T postgres sh -c 'until pg_isready -U boli_migrate -d boli >/dev/null; do sleep 1; done'
docker compose exec -T postgres sh /usr/local/bin/boli-migrate
# Role passwords come from env (bind-mounted init scripts cannot exec under this host's docker).
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U boli_migrate -d boli -q \
  -c "ALTER ROLE boli_app PASSWORD '${BOLI_APP_DB_PASSWORD}'" \
  -c "ALTER ROLE boli_web PASSWORD '${BOLI_WEB_DB_PASSWORD}'"
docker compose up -d --build --remove-orphans
docker compose exec -T gateway sh -c 'until python -c "import urllib.request as u; u.urlopen(\"http://localhost:8000/v1/health\")" 2>/dev/null; do sleep 1; done'
docker compose exec -T gateway python -m boli_gateway.admin seed
