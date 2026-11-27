from fastapi.testclient import TestClient
from backend.main import app
from backend.db import SessionLocal
from backend.models import User
from sqlalchemy import select
client=TestClient(app)
def account(email='customer@example.test',role='customer'):
    data=client.post('/api/auth/register',json={'name':email.split('@')[0],'email':email,'password':'LocalDemo!123'}).json()
    if role!='customer':
        with SessionLocal() as db:
            u=db.scalar(select(User).where(User.email==email)); u.role=role; db.commit()
    return {'Authorization':'Bearer '+data['access_token']}
def ticket(headers):
    return client.post('/api/tickets',headers=headers,json={'title':'Invoice charged twice','description':'A duplicate invoice charge appeared on my billing statement.','category':'billing','priority':'high'})
