import time, re
from collections import defaultdict, deque
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError, VerificationError
import jwt
from .schema import User, SessionToken, get_db, record
from .settings import SECRET
ph=PasswordHasher()
oauth=OAuth2PasswordBearer(tokenUrl='/api/v1/auth/token')
attempts=defaultdict(deque)
def email_normalize(email):
    email=email.strip().lower()
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or len(email)>254:raise HTTPException(422,'Adresse e-mail invalide')
    return email
def safe_user(user):return {k:v for k,v in record(user).items() if k!='password_hash'}
def login(db,email,password,request):
    ip=request.client.host if request.client else 'unknown'
    q=attempts[ip]; now=time.time()
    while q and now-q[0]>60:q.popleft()
    if len(q)>=20:raise HTTPException(429,'Trop de tentatives, réessayez dans une minute')
    q.append(now)
    user=db.scalar(select(User).where(User.email==email.strip().lower()))
    try:ok=bool(user and ph.verify(user.password_hash,password))
    except (VerifyMismatchError,InvalidHashError,VerificationError):ok=False
    if not ok:raise HTTPException(401,'Identifiants incorrects')
    expires=int(now)+8*3600
    session=SessionToken(user_id=user.id,expires_at=expires);db.add(session);db.flush()
    token=jwt.encode({'sub':user.id,'sid':session.id,'iat':int(now),'exp':expires,'iss':'telcosmart'},SECRET,algorithm='HS256')
    db.commit();return {'access_token':token,'token_type':'bearer','user':safe_user(user),'expires_in':28800}
def identity(token=Depends(oauth),db:Session=Depends(get_db)):
    try:
        claims=jwt.decode(token,SECRET,algorithms=['HS256'],issuer='telcosmart',options={'require':['sub','sid','exp','iat','iss']})
        session=db.get(SessionToken,claims['sid']);user=db.get(User,claims['sub'])
        if not session or not user or session.revoked or session.user_id!=user.id or session.expires_at<=time.time():raise ValueError()
        return user,session
    except (jwt.PyJWTError,ValueError,KeyError):raise HTTPException(401,'Session invalide ou expirée',headers={'WWW-Authenticate':'Bearer'})
def current(pair=Depends(identity)):return pair[0]
def roles(*roles_allowed):
    def guard(user=Depends(current)):
        if user.role not in roles_allowed:raise HTTPException(403,'Droits insuffisants')
        return user
    return guard
