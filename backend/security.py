from collections import defaultdict, deque
from datetime import datetime,timedelta,timezone
from time import monotonic
from ipaddress import ip_address
from threading import Lock
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pwdlib import PasswordHash
from sqlalchemy import select
from .config import settings
from .db import get_db
from .models import User
passwords=PasswordHash.recommended()
bearer=HTTPBearer(auto_error=False)
attempts=defaultdict(deque)
_attempts_lock=Lock()

def client_address(request:Request):
    # The ASGI server must preserve the transport peer (--no-proxy-headers).
    # Only our allowlisted edge may supply a single, overwritten X-Real-IP.
    peer=request.client.host if request.client else 'unknown'
    try:
        address=ip_address(peer)
        trusted={ip_address(value.strip()) for value in settings.trusted_proxy_ips.split(',') if value.strip()}
        if address in trusted:
            return str(ip_address(request.headers.get('x-real-ip','')))
        return str(address)
    except ValueError:
        return peer

def limited(request:Request):
    key=(client_address(request),request.url.path)
    with _attempts_lock:
        now=monotonic(); q=attempts[key]
        while q and q[0]<now-60: q.popleft()
        if len(q)>=15: raise HTTPException(429,'Rate limit exceeded. Retry in one minute.')
        q.append(now)
def token(user):
    now=datetime.now(timezone.utc)
    return jwt.encode({'sub':str(user.id),'iat':now,'exp':now+timedelta(hours=2),'iss':settings.jwt_issuer},settings.jwt_secret,algorithm='HS256')
def current(credentials:HTTPAuthorizationCredentials=Depends(bearer),db=Depends(get_db)):
    try:
        if not credentials: raise ValueError()
        claims=jwt.decode(credentials.credentials,settings.jwt_secret,algorithms=['HS256'],issuer=settings.jwt_issuer,options={'require':['exp','iss','sub','iat']})
        user=db.get(User,int(claims['sub']))
        if not user: raise ValueError()
        return user
    except (jwt.PyJWTError, ValueError, TypeError): raise HTTPException(401,'Authentication required')
def staff(user=Depends(current)):
    if user.role not in ('agent','admin'): raise HTTPException(403,'Staff access required')
    return user
def admin(user=Depends(current)):
    if user.role!='admin': raise HTTPException(403,'Administrator access required')
    return user
def public_user(user): return {k:getattr(user,k) for k in ('id','name','email','role')}
