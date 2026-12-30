import json, logging
from datetime import datetime, timezone
log=logging.getLogger("studio")
logging.basicConfig(level=logging.INFO,format="%(message)s")
def event(kind, **fields):
    log.info(json.dumps({"ts":datetime.now(timezone.utc).isoformat(),"event":kind,**fields},default=str))
