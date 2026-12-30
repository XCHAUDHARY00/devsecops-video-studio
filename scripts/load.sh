#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-}" in baseline|async|async-patched) MODE="$1";; *) echo "usage: sh scripts/load.sh baseline|async|async-patched";exit 1;;esac
set -a
. ./.env
set +a
export LOAD_TOKEN="$(python3 scripts/get-load-token.py)"
mkdir -p evidence/raw
docker build -q -t demo-video-studio-load:local -f tests/Dockerfile.load tests >/dev/null
docker run --rm --network demo-video-studio_edge -e LOAD_TOKEN -v "$PWD/evidence/raw:/out" demo-video-studio-load:local --headless -u 50 -r 50 -t 20s --host http://edge --csv "/out/$MODE" --only-summary --exit-code-on-error 0
