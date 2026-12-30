"""Generate editable SVG diagrams from the implemented architecture."""
from pathlib import Path
from html import escape
OUT=Path("docs");OUT.mkdir(exist_ok=True)
def svg(name,title,sub,boxes,arrows,width=1400,height=760):
    a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">','<defs><marker id="arr" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto"><path d="M0,0 L9,3 L0,6 Z" fill="#416685"/></marker></defs>','<rect width="100%" height="100%" fill="#f4f8fc"/>',f'<text x="42" y="52" font-size="31" font-weight="700" fill="#16324a" font-family="Arial">{escape(title)}</text>',f'<text x="42" y="84" font-size="17" fill="#536d82" font-family="Arial">{escape(sub)}</text>']
    for x1,y1,x2,y2,label in arrows:
        a.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="#416685" stroke-width="2.6" fill="none" marker-end="url(#arr)"/>')
        if label:a.append(f'<text x="{(x1+x2)//2}" y="{(y1+y2)//2-9}" font-family="Arial" font-size="12" text-anchor="middle" fill="#31516e">{escape(label)}</text>')
    for x,y,w,h,head,lines,color in boxes:
        a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="white" stroke="{color}" stroke-width="2"/>')
        a.append(f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="12" fill="{color}"/>')
        a.append(f'<rect x="{x}" y="{y+25}" width="{w}" height="13" fill="{color}"/>')
        a.append(f'<text x="{x+15}" y="{y+25}" font-family="Arial" font-size="17" font-weight="bold" fill="white">{escape(head)}</text>')
        for i,line in enumerate(lines):a.append(f'<text x="{x+15}" y="{y+61+i*22}" font-family="Arial" font-size="14" fill="#1f3445">{escape(line)}</text>')
    a.append('<text x="42" y="735" font-family="Arial" font-size="14" fill="#536d82">Fictional local system • no paid model, real customer data or production network</text></svg>')
    (OUT/name).write_text("\n".join(a))
navy="#235778";teal="#147d77";purple="#65529d";gold="#a06e28"
svg("system-architecture.svg","Fictional video studio | system architecture","Credential-safe asynchronous generation, observable and recoverable",[
(40,145,240,126,"Client",["Fictional product request","Session token + polling"],navy),
(340,145,240,126,"Nginx edge",["Loopback :8088","Rate, body, route controls"],teal),
(640,145,280,126,"FastAPI",["Validate + authenticate","HTTP 202 / status / wallet"],navy),
(980,145,360,126,"PostgreSQL",["Atomic reservation + job + outbox","RLS and unique success ledger"],purple),
(980,355,360,126,"Outbox dispatcher",["Durable handoff to broker","Lease-based reconciliation"],purple),
(640,355,280,126,"Redis / Celery",["Private job queue","Idempotent worker claims"],teal),
(340,355,240,126,"Worker",["30s generation simulation","Success debit / failure release"],navy),
(40,555,240,126,"Frontend canary",["Validate same-origin API","No-credit reachability probe"],gold),
(640,555,280,126,"Prometheus",["Rates, latency, queue, health","Six actionable local alerts"],gold),
(980,555,360,126,"Grafana",["Live operations dashboard","Loopback operator UI"],gold)],
[(280,208,340,208,"request"),(580,208,640,208,"proxy"),(920,208,980,208,"transaction"),(1160,271,1160,355,"outbox"),(980,418,920,418,"publish"),(640,418,580,418,"consume"),(280,618,340,271,"probe"),(780,271,780,355,"rate quota"),(980,618,920,618,"query")])
svg("security-boundaries.svg","Security architecture | trust boundaries","Browser-visible information is separated from private execution and operator evidence",[
(40,145,270,140,"Untrusted client",["Public HTML and API paths","Signed session only","No embedded model/key"],navy),
(390,145,270,140,"Edge boundary",["Loopback exposure only","Nginx rate/body limits","Blocks metrics/debug routes"],teal),
(740,145,300,140,"Application boundary",["Auth + RBAC + scoped IDs","Per-account request quota","Validated input / 404 isolation"],navy),
(1090,145,270,140,"Private broker",["No host port","Redis + Celery","Worker claims with lease"],purple),
(740,405,300,155,"Data boundary",["API: own rows by FORCE RLS","Worker: restricted job grants","No account credential reads","Ledger uniqueness"],purple),
(1090,405,270,155,"Worker boundary",["Internal principal","Only job and credit access","Fences stale completions"],purple),
(40,405,610,155,"Operator-only observability",["Prometheus + Grafana loopback","Structured request and job IDs; never log secrets","Six alert rules and measured synthetic tests"],gold)],
[(310,215,390,215,""),(660,215,740,215,""),(1040,215,1090,215,"queue"),(890,285,890,405,"scoped DB"),(1225,285,1225,405,"execute"),(1090,480,1040,480,"commit"),(650,480,740,285,"scrape API")])
svg("risk-assessment.svg","Security assessment | measured controls","Local fictional test findings, negative controls and measured retest evidence",[
(40,145,400,145,"HIGH • Cross-account data",["Owner negative control: bob wallet visible = 1","Restricted API role: visible = 0","HTTP cross-account job read = 404","Owner: backend engineer"],"#b34a42"),
(500,145,400,145,"HIGH • Credit integrity",["Duplicate same key returned same job","1 success + 1 failure: credits 10 → 9","Reservations returned to baseline","Owner: backend engineer"],"#b34a42"),
(960,145,400,145,"MEDIUM • Bulk extraction",["Without catalog quota: 24/24 allowed","With quota: 12/24 allowed, 12 denied","Security alert fired","Owner: platform engineer"],gold),
(40,390,400,145,"HIGH • Privileged routes",["Anonymous wallet: 401","Ordinary user/admin summary: 403","Operator: 200; metrics edge: 404","Owner: application engineer"],"#b34a42"),
(500,390,400,145,"HIGH • Broken deployment",["Same-origin canary with timed alert","Drill evidence in incident report","Restore and validate known-good config","Owner: release engineer"],"#b34a42"),
(960,390,400,145,"REVIEW • Supply chain",["Private .env and placeholder example","Dependency / secret / image gates","Actual scan results reported separately","Owner: CI release maintainer"],teal)],
[])

# Orthogonal operational edges routed through whitespace; arrows indicate direction of calls.
with (OUT/'system-architecture.svg').open() as f: sys_svg=f.read()
extra='''<path d="M460,355 L460,310 L1160,310 L1160,271" stroke="#416685" stroke-width="2.6" fill="none" marker-end="url(#arr)"/>
<text x="925" y="301" font-family="Arial" font-size="14" text-anchor="middle" fill="#31516e">atomic finalization</text>
<path d="M640,617 L610,617 L610,235 L640,235" stroke="#416685" stroke-width="2.6" fill="none" marker-end="url(#arr)"/>
<text x="600" y="540" font-family="Arial" font-size="12" text-anchor="end" fill="#31516e">scrape API</text>
<path d="M640,650 L280,650" stroke="#416685" stroke-width="2.6" fill="none" marker-end="url(#arr)"/>
<text x="480" y="640" font-family="Arial" font-size="12" text-anchor="middle" fill="#31516e">scrape canary</text>'''
(OUT/'system-architecture.svg').write_text(sys_svg.replace('</svg>',extra+'</svg>'))
