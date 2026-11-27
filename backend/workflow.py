from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import select
from .tickets import router,Category,Priority,Status,scoped,serialize,audit,commit
from .db import get_db
from .models import User,Message,utcnow
from .security import current
TRANSITIONS={'open':{'in_progress'},'in_progress':{'pending','resolved'},'pending':{'in_progress','resolved'},'resolved':{'in_progress','closed'},'closed':set()}
class Update(BaseModel):
    version:int=Field(ge=1)
    title:str|None=Field(None,min_length=3,max_length=200)
    description:str|None=Field(None,min_length=10,max_length=10000)
    category:Category|None=None
    priority:Priority|None=None
    status:Status|None=None
    assignee_id:int|None=None
class Reply(BaseModel):
    version:int=Field(ge=1)
    body:str=Field(min_length=1,max_length=10000)
    internal:bool=False
def check_version(t,version):
    if t.version!=version: raise HTTPException(409,'Ticket changed. Refresh and retry.')
@router.patch('/{id}')
def update(id:int,body:Update,user=Depends(current),db=Depends(get_db)):
    t=scoped(db,user,id); fields=body.model_dump(exclude_unset=True,exclude={'version'})
    if user.role=='customer' and any(k not in ('title','description') for k in fields): raise HTTPException(403,'Staff fields cannot be changed by customers')
    check_version(t,body.version)
    if any(v is None and k!='assignee_id' for k,v in fields.items()): raise HTTPException(422,'Fields cannot be null')
    if body.status and body.status!=t.status:
        if body.status not in TRANSITIONS[t.status]: raise HTTPException(422,'Invalid status transition')
        if body.status=='resolved': t.resolved_at=utcnow()
        elif body.status=='in_progress': t.resolved_at=None
    if body.assignee_id is not None:
        # Same row lock as role changes, held through assignment commit. NO KEY
        # UPDATE permits FK key-share locks (including the audit actor).
        agent=db.scalar(select(User).where(User.id==body.assignee_id).with_for_update(key_share=True).execution_options(populate_existing=True))
        if not agent or agent.role not in ('agent','admin'): raise HTTPException(422,'Assignee must be staff')
    for k,v in fields.items(): setattr(t,k,v)
    t.updated_at=utcnow(); audit(db,user,'ticket.updated:'+','.join(sorted(fields)),t); commit(db)
    return serialize(t)
def add_message(db,t,user,body,internal=False):
    m=Message(ticket_id=t.id,author_id=user.id,body=body,internal=internal)
    db.add(m); t.updated_at=utcnow()
    if user.role!='customer' and not internal and t.first_response_at is None: t.first_response_at=utcnow()
    audit(db,user,'message.internal' if internal else 'message.sent',t)
    return m
@router.post('/{id}/messages',status_code=201)
def reply(id:int,body:Reply,user=Depends(current),db=Depends(get_db)):
    t=scoped(db,user,id)
    if body.internal and user.role=='customer': raise HTTPException(403,'Internal notes require staff')
    check_version(t,body.version)
    if t.status=='closed': raise HTTPException(422,'Closed ticket cannot receive messages')
    m=add_message(db,t,user,body.body,body.internal); commit(db)
    return serialize(m)
