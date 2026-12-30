#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
  --set=api_password="$API_DB_PASSWORD" --set=worker_password="$WORKER_DB_PASSWORD" --set=demo_password="$DEMO_PASSWORD" -f /schema.sql
