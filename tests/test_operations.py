from tests.helpers import client,account,ticket

def test_analytics_maximum_end_date_is_inclusive():
    owner=account(); agent=account('agent@example.test','agent')
    ticket(owner)
    response=client.get('/api/analytics?end=9999-12-31',headers=agent)
    assert response.status_code==200
    assert response.json()['total']==1

def test_administration_knowledge_and_analytics():
    customer=account(); admin=account('admin@example.test','admin'); agent=account('agent@example.test','agent')
    assert client.get('/api/admin/users',headers=customer).status_code==403
    assert client.patch('/api/admin/users/2',headers=admin,json={'role':'customer'}).status_code==422
    assert client.patch('/api/admin/users/1',headers=admin,json={'role':'agent'}).status_code==200
    assert len(client.get('/api/users/agents',headers=agent).json())==3
    r=client.post('/api/kb',headers=admin,json={'title':'Duplicate invoice','content':'Review billing history before requesting an invoice investigation.','category':'billing'})
    assert r.status_code==201
    assert client.patch('/api/kb/1',headers=customer,json={'title':'Unsafe','content':'changed content','category':'billing'}).status_code==403
    assert client.get('/api/kb',headers=customer).json()[0]['title']=='Duplicate invoice'
    ticket(customer)
    analytics=client.get('/api/analytics',headers=agent).json()
    assert analytics['total']==1 and analytics['open']==1
    assert analytics['avg_response_hours'] is None
    assert client.get('/api/analytics?start=2099-01-01',headers=agent).json()['total']==0
    assert client.get('/api/analytics',headers=account('new@example.test')).status_code==403
    assert client.get('/api/admin/audits',headers=admin).json()['total']>=3
