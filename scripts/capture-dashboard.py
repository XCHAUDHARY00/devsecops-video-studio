"""Local app screenshot. Reads only generated demo credentials, never prints them."""
from pathlib import Path
from playwright.sync_api import sync_playwright
env=dict(line.split("=",1) for line in Path(".env").read_text().splitlines() if "=" in line)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",headless=True)
    page=b.new_page(viewport={"width":1500,"height":1840},device_scale_factor=1)
    page.goto("http://127.0.0.1:3010/login",wait_until="domcontentloaded")
    page.locator("input[name=user]").fill("admin")
    page.locator("input[name=password]").fill(env["GRAFANA_PASSWORD"])
    page.get_by_role("button",name="Log in").click()
    page.wait_for_url(lambda u:"/login" not in u,timeout=20000)
    page.goto("http://127.0.0.1:3010/d/studio-ops",wait_until="domcontentloaded")
    page.get_by_text("Fictional Video Studio",exact=False).first.wait_for(timeout=20000)
    page.get_by_text("Job failure rate (% of completed jobs)",exact=True).wait_for(timeout=30000)
    page.get_by_text("Worker health",exact=True).wait_for(timeout=30000)
    page.wait_for_timeout(5000)
    page.screenshot(path="evidence/grafana-dashboard.png",full_page=True)
    print("Grafana dashboard screenshot captured; page title:",page.title())
    b.close()
