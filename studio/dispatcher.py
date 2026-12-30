import os,time
from redis import Redis
from .db import connection
from .worker import celery
from .logging_utils import event

def dispatch():
    with connection() as db:
        # Backstop: stale running jobs are requeued up to three attempts. A run token fences old completions.
        expired=db.execute("SELECT id,user_id,attempts FROM jobs WHERE state='running' AND updated_at < now()-interval '3 minutes' FOR UPDATE SKIP LOCKED").fetchall()
        for job in expired:
            if job["attempts"]>=3:
                db.execute("UPDATE wallets SET reserved=reserved-1 WHERE user_id=%s",(job["user_id"],))
                db.execute("UPDATE jobs SET state='failed',error_code='ABANDONED',run_token=NULL,updated_at=now() WHERE id=%s",(job["id"],))
            else:
                db.execute("UPDATE jobs SET state='queued',run_token=NULL,updated_at=now() WHERE id=%s",(job["id"],))
                db.execute("UPDATE queue_outbox SET published_at=NULL WHERE job_id=%s",(job["id"],))
        abandoned=db.execute("SELECT id,user_id FROM jobs WHERE state='queued' AND created_at < now()-interval '30 minutes' FOR UPDATE SKIP LOCKED").fetchall()
        for job in abandoned:
            db.execute("UPDATE wallets SET reserved=reserved-1 WHERE user_id=%s",(job["user_id"],))
            db.execute("UPDATE jobs SET state='failed',error_code='QUEUE_EXPIRED',updated_at=now() WHERE id=%s",(job["id"],))
        # Re-publish queued messages if broker loses them; worker's atomic claim makes delivery idempotent.
        pending=db.execute("SELECT o.job_id FROM queue_outbox o JOIN jobs j ON j.id=o.job_id WHERE j.state='queued' AND (o.published_at IS NULL OR o.published_at < now()-interval '5 minutes') ORDER BY j.created_at LIMIT 100 FOR UPDATE OF o SKIP LOCKED").fetchall()
        for row in pending:
            celery.send_task("studio.generate",args=[str(row["job_id"])],queue="video")
            db.execute("UPDATE queue_outbox SET published_at=now(),attempts=attempts+1 WHERE job_id=%s",(row["job_id"],))
def main():
    r=Redis.from_url(os.environ["REDIS_URL"])
    while True:
        try:
            dispatch()
            r.set("dispatcher_heartbeat",1,ex=15)
            # Celery ping is independent of worker task execution.
            if celery.control.ping(timeout=1):r.set("worker_heartbeat",1,ex=15)
        except Exception as exc:
            event("dispatcher_error",error=type(exc).__name__)
        time.sleep(2)
if __name__=="__main__":main()
