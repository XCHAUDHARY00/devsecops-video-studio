#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# One temporary, loopback-only container of our own app disables ONLY catalog quota.
# It does not expose external systems, and is removed even if the test fails.
NAME=demo-video-studio-negative-control
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT
docker compose run -d --name "$NAME" --no-deps -p 127.0.0.1:8089:8000 api python -c 'import studio.api as a, uvicorn; original=a.limit; a.limit=lambda key,cap,window: None if key.startswith("catalog:") else original(key,cap,window); uvicorn.run(a.app,host="0.0.0.0",port=8000)' >/dev/null
for i in $(seq 1 20); do if curl -fsS http://127.0.0.1:8089/health >/dev/null 2>&1; then break; fi; sleep 1; done
set -a
. ./.env
set +a
python3 tests/catalog_comparison.py
