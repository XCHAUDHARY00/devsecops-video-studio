"""Local duplicate submission and credit integrity regression."""
import os,json,uuid,time,urllib.request,urllib.error,concurrent.futures
BASE="http://127.0.0.1:8088"
def req(path,data=None,token=None,key=None):
    h={"Content-Type":"application/json"}
    if token:h["Authorization"]="Bearer "+token
    if key:h["Idempotency-Key"]=key
    with urllib.request.urlopen(urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers=h),timeout=10) as r:return r.status,json.load(r)
token=req("/api/login",{"username":"bob","password":os.environ["DEMO_PASSWORD"]})[1]["access_token"]
before=req("/api/wallet",token=token)[1]
key="concurrent-"+uuid.uuid4().hex
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    out=list(ex.map(lambda _:req("/api/generate",{"product":"Fictional concurrent request"},token,key),range(8)))
ids={j["job_id"] for _,j in out}
assert len(ids)==1 and all(s==202 for s,_ in out)
job_id=ids.pop()
reserved=req("/api/wallet",token=token)[1]
assert reserved["credits"]==before["credits"] and reserved["reserved"]==before["reserved"]+1
for _ in range(60):
    j=req("/api/jobs/"+job_id,token=token)[1]
    if j["state"]=="succeeded":break
    time.sleep(2)
assert j["state"]=="succeeded"
after=req("/api/wallet",token=token)[1]
assert after["credits"]==before["credits"]-1 and after["reserved"]==before["reserved"]
print(json.dumps({"concurrent_requests":len(out),"distinct_job_ids":1,"job_id":job_id,"credits_before":before["credits"],"credits_after":after["credits"],"reserved_after":after["reserved"],"state":j["state"]},indent=2))
