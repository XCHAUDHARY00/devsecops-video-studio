from pathlib import Path
import secrets
p = Path(".env")
if p.exists():
    raise SystemExit(".env exists; not overwritten")
s = Path(".env.example").read_text()
for k in ("POSTGRES_PASSWORD","API_DB_PASSWORD","WORKER_DB_PASSWORD","SESSION_SECRET","DEMO_PASSWORD","GRAFANA_PASSWORD"):
    s=s.replace(k+"=REPLACE_WITH_RANDOM_VALUE", k+"="+secrets.token_urlsafe(32))
p.write_text(s)
p.chmod(0o600)
print("Created private .env with random local-only secrets.")
