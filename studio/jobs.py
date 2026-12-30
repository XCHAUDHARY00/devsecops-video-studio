from .db import connection
from fastapi import HTTPException

def create(user,key,product,fail=False):
    with connection(user) as db:
        wallet=db.execute("SELECT credits,reserved FROM wallets WHERE user_id=%s FOR UPDATE",(user,)).fetchone()
        existing=db.execute("SELECT id,state,product,simulate_failure FROM jobs WHERE user_id=%s AND idempotency_key=%s",(user,key)).fetchone()
        if existing:
            if existing["product"]!=product or existing["simulate_failure"]!=fail: raise HTTPException(409,"Idempotency key already used for a different request")
            return str(existing["id"]),existing["state"],False
        if not wallet or wallet["credits"]-wallet["reserved"]<1: raise HTTPException(402,"Insufficient available credits")
        row=db.execute("INSERT INTO jobs(user_id,idempotency_key,product,simulate_failure) VALUES (%s,%s,%s,%s) RETURNING id,state",(user,key,product,fail)).fetchone()
        db.execute("UPDATE wallets SET reserved=reserved+1 WHERE user_id=%s",(user,))
        db.execute("INSERT INTO queue_outbox(job_id) VALUES (%s)",(row["id"],))
        return str(row["id"]),row["state"],True
