import asyncio, os, re, time, uuid
from fastapi import FastAPI, Request, Depends, HTTPException, Header
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from redis import Redis
from .auth import issue, verify
from .db import connection
from .jobs import create
from .challenge import create_challenge, verify_challenge
from .logging_utils import event

app=FastAPI(title="Fictional Video Studio",docs_url=None,redoc_url=None,openapi_url=None)
r=Redis.from_url(os.environ["REDIS_URL"],socket_timeout=2)
TEST_MODE=os.getenv("TEST_MODE")=="true"
BASELINE=os.getenv("BASELINE_SYNC")=="true"
REQUESTS=Counter("studio_requests_total","HTTP requests",["route","method","status"])
LATENCY=Histogram("studio_request_seconds","HTTP duration",["route"],buckets=(.01,.025,.05,.1,.25,.5,1,2,5,10,30,60,120))
AUTH_FAIL=Counter("studio_authorization_failures_total","HTTP authorization denials")
THROTTLED=Counter("studio_throttled_total","Application rate limit denials")
JOBS=Gauge("studio_jobs","Jobs by current state",["state"])
WORKER=Gauge("studio_worker_healthy","Worker responding to control ping")
DISPATCHER=Gauge("studio_dispatcher_healthy","Dispatcher heartbeat")
BROKER=Gauge("studio_broker_queue_length","Redis ready messages")
def route_name(path):
    if path.startswith("/api/jobs/"):return "/api/jobs/{id}"
    if path in ("/api/generate","/api/login","/api/wallet","/api/catalog","/api/admin/summary","/api/challenge","/","/health","/api/probe"):return path
    return "other"

@app.middleware("http")
async def request_log(request:Request,call_next):
    rid=request.headers.get("x-request-id","")
    if not re.fullmatch(r"[a-f0-9-]{8,64}",rid):rid=str(uuid.uuid4())
    request.state.request_id=rid
    start=time.perf_counter()
    try:
        response=await call_next(request)
    except Exception as exc:
        event("request_error",request_id=rid,error=type(exc).__name__)
        response=JSONResponse({"detail":"Internal service error","request_id":rid},status_code=500)
    if request.url.path!="/metrics":
        route=route_name(request.url.path)
        REQUESTS.labels(route,request.method,str(response.status_code)).inc()
        LATENCY.labels(route).observe(time.perf_counter()-start)
        if response.status_code in (401,403):AUTH_FAIL.inc()
        event("http_request",request_id=rid,route=route,method=request.method,status=response.status_code,elapsed_ms=round((time.perf_counter()-start)*1000,1))
    response.headers["X-Request-ID"]=rid
    response.headers["Cache-Control"]="no-store"
    return response

class Login(BaseModel):
    username:str=Field(min_length=1,max_length=40)
    password:str=Field(min_length=1,max_length=120)
class Generate(BaseModel):
    product:str=Field(min_length=1,max_length=200)
    simulate_failure:bool=False

def limit(key,cap,window):
    # Atomic fixed-window limiter: no user-controlled key from headers.
    n=r.eval("local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]) end; return n",1,"limit:"+key,window)
    if n>cap:
        THROTTLED.inc()
        raise HTTPException(429,"Rate limit; retry later",headers={"Retry-After":str(window)})

def user(authorization:str=Header(default="")):
    if not authorization.startswith("Bearer "):raise HTTPException(401,"Session required")
    return verify(authorization[7:])

@app.post("/api/login")
def login(body:Login,request:Request):
    limit("login:"+request.client.host,100,60)
    with connection() as db:
        u=db.execute("SELECT * FROM authenticate(%s,%s)",(body.username,body.password)).fetchone()
    if not u:raise HTTPException(401,"Invalid credentials")
    return {"access_token":issue(u["id"],u["role"]),"role":u["role"]}

@app.get("/api/wallet")
def wallet(claims=Depends(user)):
    with connection(claims["sub"]) as db:
        row=db.execute("SELECT credits,reserved FROM wallets WHERE user_id=%s",(claims["sub"],)).fetchone()
    return {**row,"available":row["credits"]-row["reserved"]}

@app.get("/api/jobs/{job_id}")
def job_status(job_id:uuid.UUID,claims=Depends(user)):
    with connection(claims["sub"]) as db:
        row=db.execute("SELECT id,state,attempts,result,error_code,created_at,updated_at FROM jobs WHERE id=%s AND user_id=%s",(job_id,claims["sub"])).fetchone()
    if not row:raise HTTPException(404,"Job not found")
    return row

@app.post("/api/generate",status_code=202)
async def generate(body:Generate,request:Request,idempotency_key:str=Header(...,min_length=8,max_length=100),claims=Depends(user)):
    if not re.fullmatch(r"[a-zA-Z0-9_.:-]+",idempotency_key):raise HTTPException(422,"Invalid idempotency key")
    if body.simulate_failure and not TEST_MODE:raise HTTPException(403,"Failure simulation disabled")
    limit("generate:"+claims["sub"],120,60)
    job_id,state,new=await asyncio.to_thread(create,claims["sub"],idempotency_key,body.product,body.simulate_failure)
    event("job_accepted",request_id=request.state.request_id,job_id=job_id,new=new)
    if BASELINE:
        # The baseline intentionally waits for generation in the HTTP request.
        # Same job persistence/worker/credit logic, only the response strategy changes.
        for _ in range(120):
            row=await asyncio.to_thread(job_status,uuid.UUID(job_id),claims)
            if row["state"] in ("succeeded","failed"):return {"job_id":job_id,"state":row["state"]}
            await asyncio.sleep(.5)
    return {"job_id":job_id,"state":state}

@app.get("/api/challenge")
def challenge(claims=Depends(user)):
    limit("challenge:"+claims["sub"],5,60)
    return create_challenge(claims["sub"])

@app.get("/api/catalog")
def catalog(claims=Depends(user),x_client_challenge:str=Header(default=""),x_challenge_solution:str=Header(default="")):
    uid=claims["sub"]
    risk="risk:catalog:"+uid
    try:
        limit("catalog:"+uid,12,10)
    except HTTPException as exc:
        if exc.status_code==429:r.set(risk,1,ex=90)
        raise
    if r.exists(risk):
        if not verify_challenge(r,x_client_challenge,x_challenge_solution,uid):
            THROTTLED.inc()
            raise HTTPException(429,"Risk challenge required; obtain /api/challenge after quota resets")
        # Keep the short risk window active: each high-risk allowed request uses a fresh proof.
    return {"items":[{"id":1,"name":"Fictional mug"},{"id":2,"name":"Fictional lamp"}]}

@app.get("/api/admin/summary")
def admin(claims=Depends(user)):
    if claims["role"]!="admin":raise HTTPException(403,"Admin only")
    with connection() as db:
        return {"jobs":db.execute("SELECT * FROM job_summary()").fetchall()}

@app.get("/health")
def health():
    with connection() as db:db.execute("SELECT 1")
    return {"status":"ok","redis":bool(r.ping())}

@app.get("/api/probe")
def probe():
    # Same-origin canary verifies API + queue reachability without creating paid jobs.
    try:
        with connection() as db:db.execute("SELECT 1")
        if not r.ping():raise RuntimeError()
        return {"ready":True}
    except Exception:raise HTTPException(503,"Generation path unavailable")

@app.get("/metrics")
def metrics():
    with connection() as db:counts=db.execute("SELECT * FROM job_summary()").fetchall()
    by={x["state"]:x["total"] for x in counts}
    for state in ("queued","running","succeeded","failed"):JOBS.labels(state).set(by.get(state,0))
    BROKER.set(r.llen("video"))
    WORKER.set(int(r.exists("worker_heartbeat")))
    DISPATCHER.set(int(r.exists("dispatcher_heartbeat")))
    # The external blackbox E2E canary checks the frontend's actual configured route.
    return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)

@app.get("/",response_class=HTMLResponse)
def frontend():
    from pathlib import Path
    return Path(__file__).with_name("index.html").read_text()
