from datetime import date,datetime,time,timedelta,timezone
from collections import Counter,defaultdict
from statistics import mean
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,Field
from sqlalchemy import select,func
from .models import User,Ticket,Audit,Article,utcnow
from .db import get_db
from .security import current,staff,admin,public_user
from .tickets import Category,serialize,audit,commit
router=APIRouter(prefix='/api',tags=['Operations'])
@router.get('/users/agents')
def agents(user=Depends(staff),db=Depends(get_db)):
    return [public_user(u) for u in db.scalars(select(User).where(User.role.in_(['agent','admin'])).order_by(User.id))]
@router.get('/admin/users')
def users(user=Depends(admin),db=Depends(get_db)):
    return [public_user(u) for u in db.scalars(select(User).order_by(User.id))]
class Role(BaseModel): role:Literal['customer','agent','admin']
@router.patch('/admin/users/{id}')
def change_role(id:int,body:Role,user=Depends(admin),db=Depends(get_db)):
    # Serialize role changes on admins in stable order, then the target. Match
    # assignment's NO KEY UPDATE lock, without blocking unrelated FK inserts.
    admins=list(db.scalars(select(User).where(User.role=='admin').order_by(User.id).with_for_update(key_share=True).execution_options(populate_existing=True)))
    target=db.scalar(select(User).where(User.id==id).with_for_update(key_share=True).execution_options(populate_existing=True))
    if not target: raise HTTPException(404,'User not found')
    if target.id==user.id and body.role!='admin': raise HTTPException(422,'Cannot demote your own account')
    if target.role=='admin' and body.role!='admin' and len(admins)<=1: raise HTTPException(422,'At least one administrator is required')
    if body.role=='customer' and db.scalar(select(func.count()).select_from(Ticket).where(Ticket.assignee_id==id)):
        raise HTTPException(422,'Reassign tickets before removing staff access')
    target.role=body.role; audit(db,user,f'user.role:{id}:{body.role}'); commit(db)
    return public_user(target)
@router.get('/admin/audits')
def audits(user=Depends(admin),db=Depends(get_db),page:int=Query(1,ge=1),page_size:int=Query(30,ge=1,le=100)):
    return {'items':[serialize(a) for a in db.scalars(select(Audit).order_by(Audit.id.desc()).offset((page-1)*page_size).limit(page_size))],'total':db.scalar(select(func.count()).select_from(Audit)),'page':page,'page_size':page_size}
class Knowledge(BaseModel):
    title:str=Field(min_length=3,max_length=200)
    content:str=Field(min_length=10,max_length=15000)
    category:Category
@router.get('/kb')
def articles(user=Depends(current),db=Depends(get_db)):
    return [serialize(a) for a in db.scalars(select(Article).order_by(Article.id))]
@router.post('/kb',status_code=201)
def create_article(body:Knowledge,user=Depends(admin),db=Depends(get_db)):
    article=Article(**body.model_dump()); db.add(article); audit(db,user,'kb.created'); commit(db); return serialize(article)
@router.patch('/kb/{id}')
def edit_article(id:int,body:Knowledge,user=Depends(admin),db=Depends(get_db)):
    article=db.get(Article,id)
    if not article: raise HTTPException(404,'Article not found')
    for k,v in body.model_dump().items(): setattr(article,k,v)
    audit(db,user,f'kb.updated:{id}'); commit(db); return serialize(article)
def aware(t): return t.replace(tzinfo=t.tzinfo or timezone.utc)
@router.get('/analytics')
def analytics(start:date|None=None,end:date|None=None,user=Depends(staff),db=Depends(get_db)):
    if start and end and start>end: raise HTTPException(422,'Start date must precede end date')
    q=select(Ticket)
    if start: q=q.where(Ticket.created_at>=datetime.combine(start,time.min,tzinfo=timezone.utc))
    if end == date.max:
        q=q.where(Ticket.created_at<=datetime.combine(end,time.max,tzinfo=timezone.utc))
    elif end:
        q=q.where(Ticket.created_at<datetime.combine(end+timedelta(days=1),time.min,tzinfo=timezone.utc))
    rows=list(db.scalars(q)); states=Counter(t.status for t in rows); categories=Counter(t.category for t in rows)
    response=[(aware(t.first_response_at)-aware(t.created_at)).total_seconds()/3600 for t in rows if t.first_response_at]
    resolution=[(aware(t.resolved_at)-aware(t.created_at)).total_seconds()/3600 for t in rows if t.resolved_at]
    eligible=[t for t in rows if t.resolved_at or aware(t.sla_due_at)<utcnow()]
    compliance=sum(1 for t in eligible if t.resolved_at and aware(t.resolved_at)<=aware(t.sla_due_at))/len(eligible)*100 if eligible else None
    trends=defaultdict(lambda:{'created':0,'resolved':0})
    for t in rows:
        trends[t.created_at.date().isoformat()]['created']+=1
        if t.resolved_at: trends[t.resolved_at.date().isoformat()]['resolved']+=1
    names={u.id:u.name for u in db.scalars(select(User))}; workloads=Counter(names.get(t.assignee_id,'Unassigned') for t in rows if t.status not in ('closed','resolved'))
    return {'total':len(rows),'open':states['open']+states['in_progress'],'pending':states['pending'],'resolved':states['resolved']+states['closed'],'avg_response_hours':mean(response) if response else None,'avg_resolution_hours':mean(resolution) if resolution else None,'sla_compliance':compliance,'category_distribution':[{'name':k,'value':v} for k,v in sorted(categories.items())],'agent_workloads':[{'name':k,'value':v} for k,v in sorted(workloads.items())],'trends':[{'date':k,**v} for k,v in sorted(trends.items())]}
