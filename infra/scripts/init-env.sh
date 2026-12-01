#!/bin/sh
# Creates infra/.env from .env.example with fresh random secrets. Never overwrites an existing .env.
set -eu
cd "$(dirname "$0")/.."
if [ -f .env ]; then echo "infra/.env already exists; leaving it alone."; exit 0; fi
rand() { od -An -N24 -tx1 /dev/urandom | tr -d ' \n'; }
while IFS= read -r line; do
  case "$line" in
    DEMO_API_KEY=) echo "DEMO_API_KEY=boli_live_$(rand)" ;;
    PUBLIC_APP_URL=*) echo "PUBLIC_APP_URL=${PUBLIC_APP_URL:-http://localhost:4910}" ;;
    APP_ENV=*) echo "APP_ENV=${APP_ENV:-dev}" ;;
    [A-Z_]*=) echo "${line}$(rand)" ;;
    *) echo "$line" ;;
  esac
done < .env.example > .env
chmod 600 .env
echo "Wrote infra/.env with generated secrets."
