"""Explicit local-only fictional seed. Never run automatically against production."""
import json
from pathlib import Path
from datetime import timedelta
from sqlalchemy import select
from .db import SessionLocal
from .models import User,Ticket,Message,Article,Audit,utcnow
from .config import settings
from .security import passwords
KB=[('Billing and invoice review','billing','Check your billing history and invoice dates in Settings > Billing. If a charge appears twice, share the invoice reference with support for investigation. Do not share card numbers. A review does not guarantee a refund.'),('Troubleshooting uploads and API errors','technical','Check the file format and size, refresh the application, and retry once. For API errors, share the status code, request identifier and approximate timestamp. Never include access tokens or private document contents.'),('Recovering account access','account','Use the password reset link on the sign-in page. Check spam folders and request a fresh link if it has expired. For lost two-factor devices, contact support for identity verification. Never share passwords or verification codes.'),('Getting started and product guidance','general','Visit the help center to review onboarding guides, product documentation and available plans. Share your team goals with support for relevant guidance. Feature suggestions are reviewed without release-date commitments.')]
def seed():
    if not settings.demo_mode: raise RuntimeError('Seed requires DEMO_MODE=true; fictional local data only')
    with SessionLocal() as db:
        users={}
        for name,email,role in [('Morgan Demo','admin@example.test','admin'),('Alex Demo','agent@example.test','agent'),('Taylor Demo','customer@example.test','customer'),('Jordan Demo','other@example.test','customer')]:
            user=db.scalar(select(User).where(User.email==email))
            if not user:
                user=User(name=name,email=email,role=role,password_hash=passwords.hash('LocalDemo!123')); db.add(user); db.flush()
            users[role if role!='customer' else email]=user
        for title,category,content in KB:
            if not db.scalar(select(Article).where(Article.title==title)): db.add(Article(title=title,category=category,content=content))
        rows=json.loads((Path(__file__).resolve().parents[1]/'data/synthetic_scenarios.json').read_text())['rows']
        selected=[r for r in rows if int(r['group'].split('-')[-1])<4]
        for i,row in enumerate(selected):
            title=row['text']
            if db.scalar(select(Ticket).where(Ticket.title==title)): continue
            created=utcnow()-timedelta(days=i%7,hours=i%3)
            state=['open','in_progress','pending','resolved'][i%4]
            t=Ticket(title=title,description=title+' This is a fictional support request for the local SupportFlow demonstration.',category=row['category'],priority=['high','medium','low','urgent'][i%4],status=state,customer_id=users['customer@example.test'].id,assignee_id=users['agent'].id if i%3 else None,created_at=created,updated_at=created+timedelta(hours=1),sla_due_at=created+timedelta(hours=24),first_response_at=created+timedelta(hours=1) if state!='open' else None,resolved_at=created+timedelta(hours=3) if state=='resolved' else None)
            db.add(t); db.flush(); db.add(Audit(actor_id=users['admin'].id,ticket_id=t.id,action='demo.seeded.synthetic'))
            if state!='open': db.add(Message(ticket_id=t.id,author_id=users['agent'].id,body='Thanks for the details. We are reviewing this fictional demo request and will share the next steps here.',internal=False,created_at=created+timedelta(hours=1)))
        db.commit()
    print('Demo seed complete: fictional users, knowledge articles and tickets (idempotent).')
if __name__=='__main__': seed()
