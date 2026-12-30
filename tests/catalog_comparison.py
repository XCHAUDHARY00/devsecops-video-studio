"""Bounded comparison of local negative control (no catalog quota) and protected API."""
import json,os,urllib.request,urllib.error
password=os.environ["DEMO_PASSWORD"]
def call(base,path,token=None,data=None):
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(base+path,data=json.dumps(data).encode() if data else None,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=5) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,{}
def test(base):
    code,b=call(base,"/api/login",data={"username":"bob","password":password})
    assert code==200
    codes=[call(base,"/api/catalog",b["access_token"])[0] for _ in range(24)]
    return {"requests":len(codes),"200":codes.count(200),"429":codes.count(429)}
before=test("http://127.0.0.1:8089")
after=test("http://127.0.0.1:8088")
print(json.dumps({"before_negative_control_without_catalog_quota":before,"after_protected_api":after},indent=2))
assert before["200"]==24 and after["429"]>=8
