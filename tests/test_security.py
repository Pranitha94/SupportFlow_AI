import pytest,jwt
from starlette.requests import Request
from fastapi import HTTPException
from backend.security import limited
from datetime import datetime,timedelta,timezone
from sqlalchemy.orm.exc import StaleDataError
from backend.config import settings,Settings
from backend.db import SessionLocal
from backend.models import Ticket,Audit,utcnow
from tests.helpers import client,account,ticket


def rate_request(peer,real_ip,path='/api/auth/login'):
    return Request({'type':'http','method':'POST','scheme':'http','server':('test',80),
                    'path':path,'query_string':b'', 'client':(peer,1234),
                    'headers':[(b'x-real-ip',real_ip.encode()),
                               (b'x-forwarded-for',real_ip.encode())]})


def test_trusted_proxy_rate_limits_clients_independently(monkeypatch):
    monkeypatch.setitem(settings.__dict__,'trusted_proxy_ips','192.0.2.10')
    for _ in range(15): limited(rate_request('192.0.2.10','198.51.100.1'))
    with pytest.raises(HTTPException) as exc: limited(rate_request('192.0.2.10','198.51.100.1'))
    assert exc.value.status_code==429
    limited(rate_request('192.0.2.10','198.51.100.2'))


@pytest.mark.parametrize('peer,header',[
    ('203.0.113.2','198.51.100.{}'), # untrusted peer cannot rotate identity
    ('192.0.2.10','not-an-ip-{}'),   # malformed proxy value falls back to peer
    ('192.0.2.10','198.51.100.{}, 203.0.113.2'), # no arbitrary header chains
])
def test_untrusted_or_invalid_proxy_headers_cannot_evade_limit(monkeypatch,peer,header):
    monkeypatch.setitem(settings.__dict__,'trusted_proxy_ips','192.0.2.10')
    for i in range(15): limited(rate_request(peer,header.format(i)))
    with pytest.raises(HTTPException) as exc: limited(rate_request(peer,header.format(99)))
    assert exc.value.status_code==429


def test_proxy_configuration_preserves_transport_peer():
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    assert 'proxy_set_header X-Real-IP $remote_addr;' in (root/'frontend/nginx.conf').read_text()
    assert '--no-proxy-headers' in (root/'Dockerfile').read_text()

@pytest.mark.parametrize('claim', ['expired','issuer','algorithm','missing_exp'])
def test_invalid_tokens_rejected(claim):
    account(); now=datetime.now(timezone.utc)
    payload={'sub':'1','iss':settings.jwt_issuer,'exp':now+timedelta(hours=1),'iat':now}
    if claim=='expired': payload['exp']=now-timedelta(seconds=1)
    if claim=='issuer': payload['iss']='wrong'
    if claim=='missing_exp': del payload['exp']
    encoded=jwt.encode(payload,settings.jwt_secret,algorithm='HS384' if claim=='algorithm' else 'HS256')
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer '+encoded}).status_code==401

def test_database_compare_and_swap_rolls_back_audit():
    h=account(); id=ticket(h).json()['id']
    with SessionLocal() as a, SessionLocal() as b:
        first=a.get(Ticket,id); second=b.get(Ticket,id)
        first.title='Winner'; a.commit()
        second.title='Stale loser'; b.add(Audit(actor_id=1,ticket_id=id,action='must.rollback'))
        with pytest.raises(StaleDataError): b.commit()
        b.rollback()
    with SessionLocal() as db:
        assert db.get(Ticket,id).title=='Winner'
        assert all(a.action!='must.rollback' for a in db.query(Audit).all())

def test_rate_limit_and_duplicate_registration():
    account()
    assert client.post('/api/auth/register',json={'name':'Again','email':'customer@example.test','password':'LocalDemo!123'}).status_code==409
    for _ in range(15):
        assert client.post('/api/auth/login',json={'email':'missing@example.test','password':'LocalDemo!123'}).status_code==401
    assert client.post('/api/auth/login',json={'email':'missing@example.test','password':'LocalDemo!123'}).status_code==429

def test_non_demo_rejects_defaults():
    with pytest.raises(ValueError): Settings(demo_mode=False,jwt_secret='short')
