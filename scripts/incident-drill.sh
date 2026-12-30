#!/bin/sh
# Local only. Temporarily alter the running demo container, never repository source.
set -eu
cd "$(dirname "$0")/.."
mkdir -p evidence/raw
BAD="$(mktemp /tmp/studio-bad-frontend.XXXXXX)"
restore() { docker compose cp studio/index.html api:/app/studio/index.html >/dev/null 2>&1 || true; rm -f "$BAD"; }
trap restore EXIT INT TERM
sed "s|const API_BASE = '/api'|const API_BASE = 'http://localhost:8000/api'|" studio/index.html > "$BAD"
chmod 644 "$BAD"
docker compose cp "$BAD" api:/app/studio/index.html >/dev/null
curl -fsS http://127.0.0.1:8088/ | grep -F "const API_BASE = 'http://localhost:8000/api'"
START=$(date +%s)
echo "Local fictional bad frontend deployed at $(date -u +%FT%TZ)"
FIRED=false
for i in $(seq 1 35); do
  curl -fsS http://127.0.0.1:9097/api/v1/alerts > evidence/raw/alerts-incident.json
  if python3 -c 'import json; a=json.load(open("evidence/raw/alerts-incident.json"))["data"]["alerts"]; raise SystemExit(0 if any(x["labels"]["alertname"]=="FrontendGenerationPathBroken" and x["state"]=="firing" for x in a) else 1)'; then
     FIRED=true
     echo "FrontendGenerationPathBroken firing after $(($(date +%s)-START)) seconds"
     '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --headless --disable-gpu --no-first-run --user-data-dir="$(mktemp -d /tmp/studio-incident-browser.XXXXXX)" --window-size=1600,1000 --virtual-time-budget=5000 --screenshot="$PWD/evidence/alerts-incident.png" http://127.0.0.1:9097/alerts >/dev/null 2>&1 || true
     break
  fi
  sleep 5
done
restore
trap - EXIT INT TERM
[ "$FIRED" = true ] || { echo "Alert did not fire"; exit 1; }
echo "Original frontend restored at $(date -u +%FT%TZ)"
curl -fsS http://127.0.0.1:8088/ | grep 'const API_BASE'
for i in $(seq 1 20); do
  curl -fsS http://127.0.0.1:9097/api/v1/alerts > evidence/raw/alerts-recovery.json
  if python3 -c 'import json; a=json.load(open("evidence/raw/alerts-recovery.json"))["data"]["alerts"]; raise SystemExit(0 if not any(x["labels"]["alertname"]=="FrontendGenerationPathBroken" for x in a) else 1)'; then echo "Canary alert cleared after restoration"; exit 0; fi
  sleep 5
done
exit 1
