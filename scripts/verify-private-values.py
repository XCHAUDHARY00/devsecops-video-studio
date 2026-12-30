"""Scan only shareable repo files for exact configured local secret values; print filenames only."""
from pathlib import Path
import sys
root=Path('.')
secrets=[]
for line in (root/'.env').read_text().splitlines():
 if '=' in line:
  k,v=line.split('=',1)
  if k.endswith(('PASSWORD','SECRET')) and len(v)>8:secrets.append(v.encode())
bad=[]
for p in root.rglob('*'):
 if not p.is_file() or p.name=='.env' or any(x in p.parts for x in ('.git','.venv','.audit-venv','__pycache__','raw')):continue
 if p.stat().st_size<10_000_000 and any(s in p.read_bytes() for s in secrets):bad.append(str(p))
print('Exact configured-secret matches:',len(bad))
if bad:print(*bad,sep='\n');sys.exit(1)
