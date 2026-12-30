"""50 simultaneous one-job users, not an unbounded stress/DoS test."""
import os,uuid
from locust import HttpUser,task,between
from gevent.event import Event
from gevent.lock import Semaphore
from locust import events

lock=Semaphore()
started=0
barrier=Event()
@events.test_start.add_listener
def reset(environment,**kw):
    global started,barrier
    started=0;barrier=Event()

class StudioUser(HttpUser):
    wait_time=between(1,1)
    def on_start(self):
        global started
        token=os.environ["LOAD_TOKEN"]
        self.headers={"Authorization":"Bearer "+token,"Idempotency-Key":"load-"+uuid.uuid4().hex}
        self.once=False
        with lock:
            started+=1
            if started>=50:barrier.set()
        if not barrier.wait(timeout=20):raise RuntimeError("50-user start barrier not reached")
    @task
    def generation(self):
        if self.once:
            from locust.exception import StopUser
            raise StopUser()
        self.once=True
        with self.client.post("/api/generate",json={"product":"Fictional load-test mug"},headers=self.headers,timeout=5,catch_response=True,name="POST generation") as response:
            if response.status_code!=202: response.failure("Client transport failure: "+str(response.error) if response.status_code==0 else "Unexpected HTTP "+str(response.status_code))
