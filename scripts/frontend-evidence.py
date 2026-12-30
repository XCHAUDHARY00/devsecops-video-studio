from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import json
env=dict(line.split("=",1) for line in Path(".env").read_text().splitlines() if "=" in line)
secret_values=[v for k,v in env.items() if k.endswith(("PASSWORD","SECRET"))]
events=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",headless=True)
    page=b.new_page(viewport={"width":1280,"height":900})
    def capture(req):
        u=urlsplit(req.url)
        if u.scheme in ("http","https"):events.append({"method":req.method,"origin":u.scheme+"://"+u.netloc,"path":u.path})
    page.on("request",capture)
    res=page.goto("http://127.0.0.1:8088/",wait_until="domcontentloaded")
    html=res.text()
    assert "const API_BASE = '/api'" in html and "http://localhost:8000/api" not in html
    assert all(v not in html for v in secret_values)
    page.locator("#username").fill("alice")
    page.locator("#password").fill(env["DEMO_PASSWORD"])
    page.locator("#login").click()
    page.get_by_text("Credits:",exact=False).wait_for(timeout=15000)
    page.locator("#product").fill("Fictional product demonstration")
    page.locator("#generate").click()
    page.get_by_text("Accepted:",exact=False).wait_for(timeout=10000)
    page.screenshot(path="evidence/frontend-demo.png")
    assert all(x["origin"]=="http://127.0.0.1:8088" for x in events)
    print(json.dumps({"html_secret_matches":0,"same_origin_only":True,"observed_requests":events},indent=2))
    b.close()
