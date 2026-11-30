#!/bin/sh
# R1: workers import only from workers/_contract; never packages/db, billing, or any DB driver.
set -eu
if grep -rnE "^\s*(from|import)\s+(boli_billing|boli_db|asyncpg|sqlalchemy|psycopg)" workers/; then
  echo "R1 violation: workers must not import database or billing code" >&2
  exit 1
fi
echo "import-lint ok"
