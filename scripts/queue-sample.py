import json,urllib.request,time,sys,datetime
def collect():
    with urllib.request.urlopen("http://127.0.0.1:9097/api/v1/query?query=studio_jobs",timeout=4) as f:
        data=json.load(f)["data"]["result"]
    return {v["metric"]["state"]:int(float(v["value"][1])) for v in data}
for i in range(int(sys.argv[1]) if len(sys.argv)>1 else 12):
    try: print(json.dumps({"time":datetime.datetime.now(datetime.timezone.utc).isoformat(),**collect()}),flush=True)
    except Exception: print(json.dumps({"error":"metrics unavailable"}),flush=True)
    time.sleep(5)
