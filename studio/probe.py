"""Fictional frontend synthetic canary. Never fetches an external URL."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.request import urlopen
import re,threading,time,os
from prometheus_client import Gauge,generate_latest,CONTENT_TYPE_LATEST
from .logging_utils import event
HEALTH=Gauge("studio_frontend_probe_healthy","Frontend same-origin API configuration and probe")
LATENCY=Gauge("studio_frontend_probe_seconds","Canary duration")
def check():
    edge=os.getenv("EDGE_URL","http://edge")
    while True:
        start=time.perf_counter()
        try:
            with urlopen(edge+"/",timeout=5) as resp: html=resp.read(100000).decode()
            m=re.search(r"const API_BASE\s*=\s*['\"]([^'\"]+)['\"]",html)
            if not m or m.group(1)!="/api":raise ValueError("frontend API base must be same-origin /api")
            with urlopen(edge+m.group(1)+"/probe",timeout=5) as resp:
                if resp.status!=200:raise ValueError("probe unavailable")
            HEALTH.set(1)
        except Exception as exc:
            HEALTH.set(0)
            event("frontend_probe_failed",reason=type(exc).__name__)
        LATENCY.set(time.perf_counter()-start)
        time.sleep(10)
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!="/metrics":self.send_error(404);return
        self.send_response(200);self.send_header("Content-Type",CONTENT_TYPE_LATEST);self.end_headers();self.wfile.write(generate_latest())
if __name__=="__main__":
    threading.Thread(target=check,daemon=True).start()
    HTTPServer(("0.0.0.0",9101),Handler).serve_forever()
