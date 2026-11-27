from datetime import timedelta,timezone
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,Field
from sqlalchemy import select,func,or_
from sqlalchemy.orm.exc import StaleDataError
from .db import get_db
from .models import Ticket,Message,Audit,User,utcnow
from .security import current,staff
Category=Literal['billing','technical','account','general']
Priority=Literal['low','medium','high','urgent']
Status=Literal['open','in_progress','pending','resolved','closed']
router=APIRouter(prefix='/api/tickets',tags=['Tickets'])
def serialize(obj):
    result={c.name:getattr(obj,c.name) for c in obj.__table__.columns}
    for k,v in result.items():
        if hasattr(v,'isoformat'): result[k]=v.replace(tzinfo=v.tzinfo or timezone.utc).isoformat()
    return result
def scoped(db,user,id):
    t=db.get(Ticket,id)
    if not t or (user.role=='customer' and t.customer_id!=user.id): raise HTTPException(404,'Ticket not found')
    return t
def audit(db,user,action,t=None): db.add(Audit(actor_id=user.id,action=action,ticket_id=t.id if t else None))
def commit(db):
    try: db.commit()
    except StaleDataError:
        db.rollback(); raise HTTPException(409,'Ticket changed. Refresh and retry.')
class CreateTicket(BaseModel):
    title:str=Field(min_length=3,max_length=200)
    description:str=Field(min_length=10,max_length=10000)
    category:Category='general'
    priority:Priority='medium'
@router.post('',status_code=201)
def create(body:CreateTicket,user=Depends(current),db=Depends(get_db)):
    t=Ticket(**body.model_dump(),customer_id=user.id,sla_due_at=utcnow()+timedelta(hours={'urgent':4,'high':8,'medium':24,'low':48}[body.priority]))
    db.add(t); db.flush(); audit(db,user,'ticket.created',t); commit(db)
    return serialize(t)
@router.get('')
def listing(user=Depends(current),db=Depends(get_db),search:str=Query('',max_length=200),status:Status|None=None,category:Category|None=None,priority:Priority|None=None,assignee_id:int|None=None,sort:Literal['newest','oldest','priority']='newest',page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100)):
    q=select(Ticket)
    if user.role=='customer': q=q.where(Ticket.customer_id==user.id)
    if search: q=q.where(or_(Ticket.title.ilike('%'+search+'%'),Ticket.description.ilike('%'+search+'%')))
    for field,value in [('status',status),('category',category),('priority',priority),('assignee_id',assignee_id)]:
        if value is not None: q=q.where(getattr(Ticket,field)==value)
    total=db.scalar(select(func.count()).select_from(q.subquery()))
    from sqlalchemy import case
    order=Ticket.created_at.asc() if sort=='oldest' else case((Ticket.priority=='urgent',0),(Ticket.priority=='high',1),(Ticket.priority=='medium',2),else_=3) if sort=='priority' else Ticket.created_at.desc()
    rows=db.scalars(q.order_by(order,Ticket.id.desc()).offset((page-1)*page_size).limit(page_size)).all()
    return {'items':[serialize(t) for t in rows],'total':total,'page':page,'page_size':page_size}
@router.get('/{id}')
def detail(id:int,user=Depends(current),db=Depends(get_db)):
    t=scoped(db,user,id); result=serialize(t)
    messages=select(Message).where(Message.ticket_id==id)
    if user.role=='customer': messages=messages.where(Message.internal==False)
    result['messages']=[serialize(m) for m in db.scalars(messages.order_by(Message.id))]
    result['audits']=[serialize(a) for a in db.scalars(select(Audit).where(Audit.ticket_id==id).order_by(Audit.id))] if user.role!='customer' else []
    return result
