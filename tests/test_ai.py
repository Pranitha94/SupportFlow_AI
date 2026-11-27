from tests.helpers import client,account,ticket
from backend.config import settings

def test_draft_is_grounded_immutable_and_requires_fresh_human_approval():
    owner=account(); agent=account('agent@example.test','agent'); admin=account('admin@example.test','admin')
    client.post('/api/kb',headers=admin,json={'title':'Invoice investigation','content':'Review billing history and invoice dates before requesting a charge investigation. Never promise a refund.','category':'billing'})
    id=ticket(owner).json()['id']; base=f'/api/tickets/{id}'
    assert client.post(base+'/draft',headers=owner).status_code==403
    result=client.post(base+'/classify',headers=agent)
    assert result.status_code==200 and 'confidence' in result.json()
    r=client.post(base+'/draft',headers=agent)
    assert r.status_code==201
    draft=r.json(); assert draft['simulated'] and draft['article_ids']==[1] and not draft['approved']
    assert client.get(base,headers=owner).json()['messages']==[]
    approve=base+f"/drafts/{draft['id']}/approve"
    assert client.post(approve,headers=owner,json={'version':1}).status_code==403
    assert client.post(approve,headers=agent,json={'version':1,'body':'HACK'}).status_code==422
    assert client.post(approve,headers=agent,json={'version':1}).status_code==200
    detail=client.get(base,headers=owner).json(); assert detail['messages'][0]['body']==draft['body']
    assert client.post(approve,headers=agent,json={'version':2}).status_code==409
    newer=client.post(base+'/draft',headers=agent).json()
    client.patch(base,headers=agent,json={'version':2,'priority':'urgent'})
    assert client.post(base+f"/drafts/{newer['id']}/approve",headers=agent,json={'version':3}).status_code==409
    assert client.get('/api/ai/metrics',headers=agent).json()['train_size']==48

def test_stopword_only_knowledge_and_ticket_produce_a_safe_ungrounded_draft():
    owner=account(); agent=account('agent@example.test','agent'); admin=account('admin@example.test','admin')
    assert client.post('/api/kb',headers=admin,json={'title':'The and','content':'The and then or the and','category':'general'}).status_code==201
    created=client.post('/api/tickets',headers=owner,json={'title':'The and','description':'The and then or the and'})
    result=client.post(f"/api/tickets/{created.json()['id']}/draft",headers=agent)
    assert result.status_code==201
    assert result.json()['article_ids']==[]
    assert result.json()['simulated'] is True


def test_ollama_failure_is_explicit_demo_fallback(monkeypatch):
    import httpx
    def fail(*args,**kwargs): raise httpx.ReadTimeout('synthetic timeout')
    monkeypatch.setattr(httpx,'post',fail); monkeypatch.setattr(settings,'ai_provider','ollama')
    owner=account(); agent=account('agent@example.test','agent'); id=ticket(owner).json()['id']
    result=client.post(f'/api/tickets/{id}/draft',headers=agent).json()
    assert result['provider']=='demo-fallback' and result['simulated']
    assert 'unavailable' in result['warning'].lower()
