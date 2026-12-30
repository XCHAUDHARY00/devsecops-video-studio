import os,time,uuid
from celery import Celery
from .db import connection
from .logging_utils import event
from redis import Redis

redis_url=os.environ.get("REDIS_URL","redis://localhost:6379/0")
celery=Celery("studio",broker=redis_url)
celery.conf.update(task_acks_late=True,task_reject_on_worker_lost=True,worker_prefetch_multiplier=1,broker_transport_options={"visibility_timeout":300},task_ignore_result=True,task_default_queue="video")
r=Redis.from_url(redis_url)
def claim(job_id,url=None):
    token=uuid.uuid4()
    with connection(url=url) as db:
        row=db.execute("UPDATE jobs SET state='running',attempts=attempts+1,run_token=%s,updated_at=now() WHERE id=%s AND state='queued' AND attempts<3 RETURNING id,user_id,simulate_failure,attempts",(token,job_id)).fetchone()
        return (row,token) if row else (None,None)
def finalize(job_id,token,success,url=None):
    with connection(url=url) as db:
        row=db.execute("SELECT id,user_id,state,run_token FROM jobs WHERE id=%s FOR UPDATE",(job_id,)).fetchone()
        if not row or row["state"]!="running" or row["run_token"]!=token:return False
        if success:
            db.execute("INSERT INTO credit_ledger(job_id,user_id,amount) VALUES(%s,%s,1)",(job_id,row["user_id"]))
            db.execute("UPDATE wallets SET credits=credits-1,reserved=reserved-1 WHERE user_id=%s",(row["user_id"],))
            db.execute("UPDATE jobs SET state='succeeded',result=%s,updated_at=now(),run_token=NULL WHERE id=%s",("Fictional video generated (simulation only)",job_id))
        else:
            db.execute("UPDATE wallets SET reserved=reserved-1 WHERE user_id=%s",(row["user_id"],))
            db.execute("UPDATE jobs SET state='failed',error_code='SIMULATION_FAILED',updated_at=now(),run_token=NULL WHERE id=%s",(job_id,))
        return True

@celery.task(name="studio.generate",bind=True,max_retries=3)
def generate(self,job_id):
    try:
        row,token=claim(job_id)
        if not row:return
        event("generation_started",job_id=job_id,attempt=row["attempts"])
        time.sleep(int(os.environ.get("GENERATION_SECONDS","30")))
        ok=not row["simulate_failure"]
        finalized=finalize(job_id,token,ok)
        if finalized:event("generation_completed",job_id=job_id,outcome="succeeded" if ok else "failed")
    except Exception as exc:
        event("worker_error",job_id=job_id,error=type(exc).__name__)
        raise self.retry(exc=exc,countdown=5)
