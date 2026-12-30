"""Local illustrative risk challenge, not a managed CAPTCHA or production bot service.

A signed short-lived nonce and bounded SHA-256 proof-of-work cost. The challenge
is account-bound, single-use, and does not relax the separate hard quota.
"""
import hashlib,hmac,json,os,secrets,time
from .auth import encode,decode

DIFFICULTY=3
def create_challenge(user_id):
    data={"sub":user_id,"nonce":secrets.token_hex(16),"exp":int(time.time())+90}
    body=encode(json.dumps(data,separators=(",",":")).encode())
    sig=encode(hmac.new(os.environ["SESSION_SECRET"].encode(),("challenge:"+body).encode(),hashlib.sha256).digest())
    return {"challenge":body+"."+sig,"nonce":data["nonce"],"difficulty":DIFFICULTY,"expires_in":90}
def verify_challenge(redis,token,solution,user_id):
    try:
        if len(token)>512 or not solution.isascii() or not solution.isdigit() or len(solution)>12:return False
        body,sig=token.split(".")
        expected=encode(hmac.new(os.environ["SESSION_SECRET"].encode(),("challenge:"+body).encode(),hashlib.sha256).digest())
        if not hmac.compare_digest(sig,expected):return False
        data=json.loads(decode(body))
        if data["sub"]!=user_id or int(data["exp"])<time.time():return False
        proof=hashlib.sha256((data["nonce"]+":"+solution).encode()).hexdigest()
        if not proof.startswith("0"*DIFFICULTY):return False
        return bool(redis.set("used-challenge:"+data["nonce"],1,nx=True,ex=120))
    except (ValueError,KeyError,TypeError):return False
