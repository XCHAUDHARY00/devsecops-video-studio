from pathlib import Path
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
p=Path("docs/postmortem.md")
raw=p.read_text()
parts=raw.split("## 3. Corrective actions",1)
second,third=parts[1].split("## 4. Credit recovery and communications",1)
pages=[parts[0],"# Corrective actions\n"+second,"# Credit recovery and prevention\n"+third]
md=MarkdownIt().enable("table")
style="""@page {size:A4;margin:16mm 15mm} body{font-family:Arial,sans-serif;color:#1d3448;font-size:11pt;line-height:1.42} h1{font-size:23pt;color:#163b57;margin:0 0 12px} h2{font-size:16pt;color:#16756e;margin-top:20px} p{margin:0 0 10px} table{width:100%;border-collapse:collapse;font-size:9.4pt;margin:12px 0} th{background:#245675;color:white;text-align:left} td,th{padding:8px;border:1px solid #dce6ee;vertical-align:top} tr:nth-child(even){background:#f2f7fa} .sheet{break-after:page}.sheet:last-child{break-after:auto}.meta{font-size:10pt;color:#657b8d;text-transform:uppercase;letter-spacing:1px;margin-bottom:18px}.foot{margin-top:20px;border-top:2px solid #e0e8ee;padding-top:8px;font-size:9pt;color:#657b8d}"""
html="<!doctype html><html><meta charset='utf-8'><title>Fictional incident postmortem</title><style>"+style+"</style><body>"
for i,part in enumerate(pages,1):html+=f'<section class="sheet"><div class="meta">Fictional Video Studio • Incident Postmortem</div>{md.render(part)}<div class="foot">Fictional case supplied in assessment • {i}/3</div></section>'
html+="</body></html>"
Path("docs/postmortem.html").write_text(html)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",headless=True)
    page=b.new_page()
    page.goto(Path("docs/postmortem.html").resolve().as_uri())
    page.pdf(path="docs/postmortem.pdf",format="A4",print_background=True,prefer_css_page_size=True)
    b.close()
print("Created postmortem.pdf")
