from backend.seed import seed
from backend.db import SessionLocal
from backend.models import Ticket,User,Article

def test_explicit_demo_seed_is_idempotent():
    seed(); seed()
    with SessionLocal() as db:
        assert db.query(User).count()==4
        assert db.query(Ticket).count()==16
        assert db.query(Article).count()==4
