import base64, hashlib, hmac, json, os, time
from fastapi import HTTPException

def encode(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")
def decode(data):
    return base64.urlsafe_b64decode(data+"="*(-len(data)%4))
def issue(uid,role):
    body=encode(json.dumps({"sub":str(uid),"role":role,"exp":int(time.time())+3600},separators=(",",":")).encode())
    sig=encode(hmac.new(os.environ["SESSION_SECRET"].encode(),body.encode(),hashlib.sha256).digest())
    return f"{body}.{sig}"
def verify(token):
    try:
        body,sig=token.split(".")
        expected=encode(hmac.new(os.environ["SESSION_SECRET"].encode(),body.encode(),hashlib.sha256).digest())
        if not hmac.compare_digest(sig,expected): raise ValueError()
        claims=json.loads(decode(body))
        if claims["exp"]<time.time() or claims["role"] not in ("user","admin"): raise ValueError()
        return claims
    except (ValueError,KeyError,TypeError):
        raise HTTPException(401,"Invalid or expired session")
