from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .db import get_db
from .models import User
from .security import passwords, token, current, limited, public_user
router=APIRouter(prefix='/api/auth',tags=['Authentication'])
class Login(BaseModel):
    email:str=Field(max_length=254)
    password:str=Field(min_length=10,max_length=128)
    @field_validator('email')
    @classmethod
    def valid_email(cls,v):
        v=v.strip().lower()
        if '@' not in v or '.' not in v.split('@')[-1]: raise ValueError('Valid email required')
        return v
class Register(Login):
    name:str=Field(min_length=1,max_length=100)
def session(user): return {'access_token':token(user),'token_type':'bearer','user':public_user(user)}
@router.post('/register',status_code=201,dependencies=[Depends(limited)])
def register(body:Register, db=Depends(get_db)):
    user=User(name=body.name,email=body.email,password_hash=passwords.hash(body.password),role='customer')
    db.add(user)
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,'Email already registered')
    return session(user)
@router.post('/login',dependencies=[Depends(limited)])
def login(body:Login,db=Depends(get_db)):
    user=db.scalar(select(User).where(User.email==body.email))
    if not user or not passwords.verify(body.password,user.password_hash): raise HTTPException(401,'Invalid email or password')
    return session(user)
@router.get('/me')
def me(user=Depends(current)): return public_user(user)
