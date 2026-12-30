"""Solve only OUR OWN synthetic local risk challenge for a defensive regression."""
import hashlib,json,os,time,urllib.request,urllib.error
BASE="http://127.0.0.1:8088"
def call(path,token=None,data=None,more=None):
    h={"Content-Type":"application/json",**(more or {})}
    if token:h["Authorization"]="Bearer "+token
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data else None,headers=h),timeout=5) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
token=call("/api/login",data={"username":"bob","password":os.environ["DEMO_PASSWORD"]})[1]["access_token"]
codes=[call("/api/catalog",token)[0] for _ in range(24)]
assert codes.count(429)>=8
time.sleep(11)
code,body=call("/api/catalog",token)
assert code==429 and "challenge" in body["detail"].lower()
ch=call("/api/challenge",token)[1]
i=0
while not hashlib.sha256((ch["nonce"]+":"+str(i)).encode()).hexdigest().startswith("0"*ch["difficulty"]):i+=1
h={"X-Client-Challenge":ch["challenge"],"X-Challenge-Solution":str(i)}
valid=call("/api/catalog",token,more=h)[0]
replay=call("/api/catalog",token,more=h)[0]
assert valid==200 and replay==429
print(json.dumps({"local_only":True,"bulk_requests":24,"bulk_429":codes.count(429),"no_proof_after_window":code,"valid_proof":valid,"replayed_proof":replay,"difficulty":ch["difficulty"]},indent=2))
