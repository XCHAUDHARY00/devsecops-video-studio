import json,urllib.request,os
req=urllib.request.Request("http://127.0.0.1:8088/api/login",data=json.dumps({"username":"load","password":os.environ["DEMO_PASSWORD"]}).encode(),headers={"Content-Type":"application/json"})
with urllib.request.urlopen(req,timeout=10) as r: print(json.load(r)["access_token"])
