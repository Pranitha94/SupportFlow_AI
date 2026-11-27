"""Focused audit regressions; uses only disposable test databases."""
import pytest
from sqlalchemy.exc import IntegrityError
from backend.db import SessionLocal
from backend.models import Message


def test_storage_rejects_orphan_conversation_message():
    with SessionLocal() as db:
        db.add(Message(ticket_id=999999, author_id=999999, body='Synthetic orphan', internal=False))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_failed_requests_return_safe_errors_and_emit_content_free_logs(monkeypatch, caplog):
    import json
    import logging
    from fastapi.testclient import TestClient
    from backend.main import app, engine

    marker = 'synthetic-sensitive-detail-not-for-logs'
    def unavailable():
        raise RuntimeError(marker)
    monkeypatch.setattr(engine, 'connect', unavailable)
    with caplog.at_level(logging.INFO, logger='supportflow'):
        response = TestClient(app, raise_server_exceptions=False).get('/api/health?search='+marker)
    assert response.status_code == 500
    assert response.headers['content-type'].startswith('application/json')
    assert response.json()['error']['message'] == 'Internal server error'
    assert response.headers.get('X-Request-ID')
    records = [json.loads(r.message) for r in caplog.records if r.name == 'supportflow']
    assert records and records[-1]['status'] == 500
    assert records[-1]['request_id'] == response.headers['X-Request-ID']
    assert marker not in response.text
    assert marker not in '\n'.join(r.message for r in caplog.records)


def test_deployment_disables_request_line_access_logs():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert '--no-access-log' in (root/'Dockerfile').read_text()
    assert 'access_log off;' in (root/'frontend/nginx.conf').read_text()


def test_search_filters_sort_and_pagination_preserve_customer_scope():
    from tests.helpers import client, account
    owner = account()
    other = account('other@example.test')
    for headers, priority, category in [(owner,'low','billing'), (owner,'urgent','technical'), (owner,'medium','billing'), (other,'urgent','technical')]:
        response = client.post('/api/tickets', headers=headers, json={'title':'Audit needle '+priority, 'description':'Synthetic search and pagination coverage.', 'priority':priority, 'category':category})
        assert response.status_code == 201
    first = client.get('/api/tickets?search=needle&sort=priority&page_size=1',headers=owner).json()
    second = client.get('/api/tickets?search=needle&sort=priority&page_size=1&page=2',headers=owner).json()
    assert first['total'] == 3 and first['items'][0]['priority'] == 'urgent'
    assert second['total'] == 3 and second['items'][0]['priority'] == 'medium'
    assert client.get('/api/tickets?category=billing&priority=low',headers=owner).json()['total'] == 1
    assert client.get('/api/tickets?page_size=101',headers=owner).status_code == 422


def test_cross_customer_writes_are_hidden_and_leave_ticket_unchanged():
    from tests.helpers import client, account, ticket
    owner = account()
    other = account('other@example.test')
    created = ticket(owner).json()
    url = '/api/tickets/'+str(created['id'])
    assert client.patch(url,headers=other,json={'version':1,'title':'Unauthorized change'}).status_code == 404
    assert client.post(url+'/messages',headers=other,json={'version':1,'body':'Unauthorized message'}).status_code == 404
    after = client.get(url,headers=owner).json()
    assert after['version'] == 1 and after['title'] == created['title'] and after['messages'] == []


def test_closed_ticket_rejects_messages_and_ai_drafts():
    from tests.helpers import client, account, ticket
    owner = account()
    agent = account('agent@example.test','agent')
    created = ticket(owner).json()
    url = '/api/tickets/'+str(created['id'])
    version = 1
    for status in ('in_progress','resolved','closed'):
        response = client.patch(url,headers=agent,json={'version':version,'status':status})
        assert response.status_code == 200
        version = response.json()['version']
    assert client.post(url+'/messages',headers=owner,json={'version':version,'body':'Closed conversation'}).status_code == 422
    assert client.post(url+'/draft',headers=agent).status_code == 422
