"""Exercise real PostgreSQL locking/CAS with overlapping HTTP requests."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from sqlalchemy import select
from backend.models import User, Ticket
import pytest
from backend.db import engine, SessionLocal
from backend.models import Message, Draft, Audit
from tests.helpers import account, ticket, client

pytestmark = pytest.mark.skipif(engine.dialect.name != 'postgresql', reason='Real PostgreSQL concurrency acceptance')


@pytest.mark.parametrize('first',['assignment','demotion'])
def test_assignment_racing_staff_demotion_preserves_invariant(monkeypatch,first):
    import backend.workflow as workflow
    import backend.operations as operations
    owner=account(); admin=account('admin@example.test','admin')
    account('agent@example.test','agent')
    id=ticket(owner).json()['id']
    with SessionLocal() as db:
        agent_id=db.scalar(select(User.id).where(User.email=='agent@example.test'))
    paused=Event(); release=Event(); started=Event()
    module=workflow if first=='assignment' else operations
    original=module.audit
    def pause_before_commit(*args,**kwargs):
        original(*args,**kwargs)
        paused.set()
        assert release.wait(10)
    monkeypatch.setattr(module,'audit',pause_before_commit)
    def assignment():
        return client.patch(f'/api/tickets/{id}',headers=admin,json={'version':1,'assignee_id':agent_id})
    def demotion():
        return client.patch(f'/api/admin/users/{agent_id}',headers=admin,json={'role':'customer'})
    first_call,second_call=(assignment,demotion) if first=='assignment' else (demotion,assignment)
    def competing():
        started.set()
        return second_call()
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(first_call)
        assert paused.wait(10)
        b=pool.submit(competing)
        assert started.wait(10)
        try:
            b.result(timeout=0.5)
        except TimeoutError:
            pass
        finally:
            release.set()
        responses=[a.result(timeout=10),b.result(timeout=10)]
    assert [r.status_code for r in responses]==[200,422]
    with SessionLocal() as db:
        assignee=db.get(Ticket,id).assignee_id
        assert assignee is None or db.get(User,assignee).role in ('agent','admin')



def test_overlapping_draft_approvals_send_exactly_one_message(monkeypatch):
    import backend.ai as ai
    owner=account(); agent=account('agent@example.test','agent')
    id=ticket(owner).json()['id']; base=f'/api/tickets/{id}'
    draft=client.post(base+'/draft',headers=agent).json()
    barrier=Barrier(2); original=ai.scoped
    def simultaneous_load(*args):
        result=original(*args)
        barrier.wait(timeout=10)
        return result
    monkeypatch.setattr(ai,'scoped',simultaneous_load)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:client.post(base+f"/drafts/{draft['id']}/approve",headers=agent,json={'version':1}), range(2)))
    assert sorted(r.status_code for r in results)==[200,409]
    with SessionLocal() as db:
        assert db.query(Message).filter_by(ticket_id=id).count()==1
        assert db.query(Audit).filter_by(ticket_id=id,action='ai.draft.approved').count()==1
        assert db.get(Draft,draft['id']).approved


def test_overlapping_ticket_updates_have_one_winner_and_one_audit(monkeypatch):
    import backend.workflow as workflow
    owner=account(); id=ticket(owner).json()['id']; base=f'/api/tickets/{id}'
    barrier=Barrier(2); original=workflow.check_version
    def simultaneous_check(*args):
        original(*args); barrier.wait(timeout=10)
    monkeypatch.setattr(workflow,'check_version',simultaneous_check)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda title:client.patch(base,headers=owner,json={'version':1,'title':title}), ['First writer','Second writer']))
    assert sorted(r.status_code for r in results)==[200,409]
    with SessionLocal() as db:
        assert db.query(Audit).filter_by(ticket_id=id).count()==2  # create + winner
