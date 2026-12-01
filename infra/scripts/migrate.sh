#!/bin/sh
# Apply packages/db/migrations/*.sql in order, once each. Runs inside the postgres container via deploy.sh.
set -eu
PSQL="psql -v ON_ERROR_STOP=1 -U boli_migrate -d boli -q"
$PSQL -c "CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
# 0001 is applied by the image's first-boot init
if [ "$($PSQL -tAc "SELECT to_regclass('public.organizations') IS NOT NULL")" = "t" ]; then
  $PSQL -c "INSERT INTO schema_migrations (name) VALUES ('0001_init.sql') ON CONFLICT DO NOTHING"
fi
for f in /migrations/*.sql; do
  n=$(basename "$f")
  if [ -z "$($PSQL -tAc "SELECT 1 FROM schema_migrations WHERE name = '$n'")" ]; then
    echo "applying $n"
    $PSQL -1 -f "$f"
    $PSQL -c "INSERT INTO schema_migrations (name) VALUES ('$n')"
  fi
done
