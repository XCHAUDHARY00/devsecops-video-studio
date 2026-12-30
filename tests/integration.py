"""Execute only against the local fictional Compose stack."""
import json,os,sys,time,uuid,urllib.request,urllib.error
BASE=os.getenv("DEMO_URL","http://127.0.0.1:8088")
if BASE!="http://127.0.0.1:8088":raise SystemExit("Refusing non-demo destination")
PW=os.environ["DEMO_PASSWORD"]
results=[]
def request(path,token=None,data=None,key=None):
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    if key:headers["Idempotency-Key"]=key
    req=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=10) as res:return res.status,json.load(res)
    except urllib.error.HTTPError as exc:return exc.code,json.loads(exc.read()) if exc.headers.get("Content-Type","").startswith("application/json") else {}
def check(name,condition,detail=None):
    results.append({"test":name,"passed":bool(condition),"detail":detail})
    print(("PASS" if condition else "FAIL"),name,detail or "")
def login(name):
    code,body=request("/api/login",data={"username":name,"password":PW})
    assert code==200,(code,body)
    return body["access_token"]
def await_job(token,job_id):
    end=time.monotonic()+145
    while time.monotonic()<end:
        code,j=request("/api/jobs/"+job_id,token)
        if code==200 and j["state"] in ("succeeded","failed"):return j
        time.sleep(2)
    return {"state":"timeout"}
alice,bob,operator=login("alice"),login("bob"),login("operator")
check("Unauthenticated request denied",request("/api/wallet")[0]==401)
check("Admin role enforced",request("/api/admin/summary",alice)[0]==403)
check("Operator has summary",request("/api/admin/summary",operator)[0]==200)
before=request("/api/wallet",alice)[1]
key="test-"+uuid.uuid4().hex
start=time.monotonic()
code,job=request("/api/generate",alice,{"product":"Fictional fan"},key)
elapsed=round(time.monotonic()-start,3)
check("HTTP 202 returns promptly",code==202 and elapsed<5,{"elapsed_s":elapsed})
j=job["job_id"]
check("Other user cannot read job",request("/api/jobs/"+j,bob)[0]==404)
check("Same idempotency key returns same job",request("/api/generate",alice,{"product":"Fictional fan"},key)[1].get("job_id")==j)
check("Idempotency key mismatch rejected",request("/api/generate",alice,{"product":"Different"},key)[0]==409)
reserved=request("/api/wallet",alice)[1]
check("Credit reserved not deducted",reserved["credits"]==before["credits"] and reserved["reserved"]==before["reserved"]+1)
failed_code,failed_job=request("/api/generate",alice,{"product":"Fictional lamp","simulate_failure":True},"test-"+uuid.uuid4().hex)
check("Failure submission accepted in isolated test mode",failed_code==202)
success=await_job(alice,j)
failure=await_job(alice,failed_job["job_id"])
after=request("/api/wallet",alice)[1]
check("Successful job completes",success["state"]=="succeeded")
check("Failed job releases reservation",failure["state"]=="failed" and after["reserved"]==before["reserved"])
check("Exactly one credit deducted across successful duplicate and failed job",after["credits"]==before["credits"]-1,{"before":before,"after":after})
codes=[request("/api/catalog",alice)[0] for _ in range(24)]
check("Bounded bulk access denied",codes.count(429)>=8,{"200":codes.count(200),"429":codes.count(429)})
# Synthetic authorization denials to exercise actionable alert.
auth_codes=[request("/api/admin/summary",alice)[0] for _ in range(8)]
check("Repeated unauthorized admin attempts denied",all(c==403 for c in auth_codes))
check("Private metrics not accessible via edge",request("/metrics")[0]==404)
check("Production debug docs not exposed",request("/docs")[0]==404)
print(json.dumps({"passed":sum(x["passed"] for x in results),"total":len(results),"results":results},indent=2))
sys.exit(0 if all(x["passed"] for x in results) else 1)
