from tests.helpers import client,account,ticket

def test_workflow_versions_assignment_and_private_notes():
    owner=account(); agent=account('agent@example.test','agent')
    t=ticket(owner).json(); url=f"/api/tickets/{t['id']}"
    assert client.patch(url,headers=owner,json={'version':1,'assignee_id':2}).status_code==403
    assert client.patch(url,headers=agent,json={'version':1,'status':'closed'}).status_code==422
    r=client.patch(url,headers=agent,json={'version':1,'status':'in_progress','assignee_id':2})
    assert r.status_code==200
    assert r.json()['version']==2
    assert client.patch(url,headers=agent,json={'version':1,'priority':'low'}).status_code==409
    assert client.post(url+'/messages',headers=owner,json={'body':'Secret note','internal':True,'version':2}).status_code==403
    r=client.post(url+'/messages',headers=agent,json={'body':'Internal investigation','internal':True,'version':2})
    assert r.status_code==201
    assert client.get(url,headers=owner).json()['messages']==[]
    assert len(client.get(url,headers=agent).json()['messages'])==1
    r=client.post(url+'/messages',headers=agent,json={'body':'Please review the billing history.','version':3})
    assert r.status_code==201
    detail=client.get(url,headers=agent).json()
    assert detail['first_response_at'] and len(detail['audits'])==4
    assert len(client.get(url,headers=owner).json()['messages'])==1
    assert client.patch(url,headers=agent,json={'version':4,'status':'resolved'}).json()['resolved_at']


def test_create_list_and_customer_isolation():
    owner=account(); other=account('other@example.test')
    r=ticket(owner)
    assert r.status_code==201
    t=r.json()
    assert t['version']==1 and t['sla_due_at']
    assert client.get('/api/tickets',headers=owner).json()['total']==1
    assert client.get('/api/tickets',headers=other).json()['total']==0
    assert client.get(f"/api/tickets/{t['id']}",headers=other).status_code==404
