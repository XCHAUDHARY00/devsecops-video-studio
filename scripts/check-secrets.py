"""Basic preflight for project files. CI runs gitleaks for broader checks."""
import pathlib,re,sys
root=pathlib.Path(".")
patterns=[r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",r"AKIA[0-9A-Z]{16}",r"gh[pousr]_[A-Za-z0-9]{30,}",r"AIza[0-9A-Za-z_-]{35}"]
matched=[]
for f in root.rglob("*"):
 if not f.is_file() or any(part in (".git",".venv",".audit-venv","__pycache__","raw") for part in f.parts) or f.name in (".env","check-secrets.py"):continue
 if f.stat().st_size>2_000_000:continue
 try:s=f.read_text()
 except (UnicodeError,OSError):continue
 if any(re.search(p,s) for p in patterns):matched.append(str(f))
if matched:print("Suspicious files:",matched);sys.exit(1)
print("Basic secret preflight passed.")
