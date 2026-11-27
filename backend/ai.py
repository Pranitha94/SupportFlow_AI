import json
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field,ConfigDict
from sqlalchemy import select
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .db import get_db
from .models import Draft,Article,utcnow
from .security import staff,limited
from .tickets import scoped,serialize,audit,commit
from .workflow import check_version,add_message
from .config import settings
from . import ml
from .providers import DemoProvider,OllamaProvider
router=APIRouter(prefix='/api',tags=['AI assistance'])
def retrieve(db,text):
    articles=list(db.scalars(select(Article).order_by(Article.id)))
    if not articles: return []
    corpus=[a.title+' '+a.content for a in articles]+[text]
    vectorizer=TfidfVectorizer(stop_words='english')
    analyze=vectorizer.build_analyzer()
    if not any(analyze(document) for document in corpus): return []
    matrix=vectorizer.fit_transform(corpus)
    scores=cosine_similarity(matrix[-1],matrix[:-1])[0]
    indices=sorted(range(len(articles)),key=lambda i:(-scores[i],articles[i].id))[:3]
    return [serialize(articles[i]) for i in indices if scores[i]>0.04]
def public_draft(d):
    result=serialize(d); result['article_ids']=json.loads(d.article_ids); result['source_snapshot']=json.loads(d.source_snapshot)
    return result
@router.get('/ai/metrics')
def model_metrics(user=Depends(staff)):
    return {**ml.metrics(),'status':'ready','provider':settings.ai_provider,'trusted_local_artifact':True}
@router.post('/tickets/{id}/classify',dependencies=[Depends(limited)])
def classify(id:int,user=Depends(staff),db=Depends(get_db)):
    t=scoped(db,user,id)
    return ml.predict(t.title+' '+t.description)
@router.post('/tickets/{id}/draft',status_code=201,dependencies=[Depends(limited)])
def generate(id:int,user=Depends(staff),db=Depends(get_db)):
    t=scoped(db,user,id)
    if t.status=='closed': raise HTTPException(422,'Closed ticket cannot receive drafts')
    articles=retrieve(db,t.title+' '+t.description)
    provider=OllamaProvider() if settings.ai_provider=='ollama' else DemoProvider()
    warning='Simulated template draft. Review carefully before sending.' if provider.name=='demo' else 'Local model draft. Verify every claim before sending.'
    name=provider.name
    try: body=provider.generate({'title':t.title,'description':t.description},articles)
    except Exception:
        body=DemoProvider().generate({},articles); name='demo-fallback'; warning='Ollama unavailable or invalid response. Explicit simulated demo fallback; review before sending.'
    d=Draft(ticket_id=id,ticket_version=t.version,body=body,source_snapshot=json.dumps(articles),article_ids=json.dumps([a['id'] for a in articles]),provider=name,simulated=name!='ollama',warning=warning)
    db.add(d); audit(db,user,'ai.draft.created',t); commit(db)
    return public_draft(d)
class Approve(BaseModel):
    model_config=ConfigDict(extra='forbid')
    version:int=Field(ge=1)
@router.post('/tickets/{id}/drafts/{draft_id}/approve')
def approve(id:int,draft_id:int,body:Approve,user=Depends(staff),db=Depends(get_db)):
    t=scoped(db,user,id); d=db.scalar(select(Draft).where(Draft.id==draft_id,Draft.ticket_id==id).with_for_update())
    if not d: raise HTTPException(404,'Draft not found')
    check_version(t,body.version)
    if d.approved or d.ticket_version!=t.version: raise HTTPException(409,'Draft already approved or invalidated by ticket changes. Generate a new draft.')
    if t.status=='closed': raise HTTPException(422,'Ticket closed')
    add_message(db,t,user,d.body); d.approved=True; audit(db,user,'ai.draft.approved',t); commit(db)
    return public_draft(d)
