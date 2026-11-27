from datetime import datetime,timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text
def utcnow(): return datetime.now(timezone.utc)
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
class User(Base):
    __tablename__='users'
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(100))
    email: Mapped[str]=mapped_column(String(254), unique=True)
    password_hash: Mapped[str]=mapped_column(String(255))
    role: Mapped[str]=mapped_column(String(20),default='customer')

class Ticket(Base):
    __tablename__='tickets'
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(200))
    description:Mapped[str]=mapped_column(Text)
    category:Mapped[str]=mapped_column(String(20))
    priority:Mapped[str]=mapped_column(String(20))
    status:Mapped[str]=mapped_column(String(20),default='open')
    customer_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
    assignee_id:Mapped[int|None]=mapped_column(ForeignKey('users.id'),nullable=True)
    version:Mapped[int]=mapped_column(default=1,nullable=False)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    sla_due_at:Mapped[datetime]=mapped_column(DateTime(timezone=True))
    first_response_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    resolved_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    __mapper_args__={'version_id_col':version}

class Message(Base):
    __tablename__='messages'
    id:Mapped[int]=mapped_column(primary_key=True)
    ticket_id:Mapped[int]=mapped_column(ForeignKey('tickets.id'))
    author_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
    body:Mapped[str]=mapped_column(Text)
    internal:Mapped[bool]=mapped_column(default=False)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class Draft(Base):
    __tablename__='drafts'
    id:Mapped[int]=mapped_column(primary_key=True)
    ticket_id:Mapped[int]=mapped_column(ForeignKey('tickets.id'))
    ticket_version:Mapped[int]=mapped_column()
    body:Mapped[str]=mapped_column(Text)
    source_snapshot:Mapped[str]=mapped_column(Text)
    article_ids:Mapped[str]=mapped_column(Text)
    provider:Mapped[str]=mapped_column(String(30))
    simulated:Mapped[bool]=mapped_column()
    warning:Mapped[str]=mapped_column(Text)
    approved:Mapped[bool]=mapped_column(default=False)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class Article(Base):
    __tablename__='articles'
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(200))
    content:Mapped[str]=mapped_column(Text)
    category:Mapped[str]=mapped_column(String(20))

class Audit(Base):
    __tablename__='audits'
    id:Mapped[int]=mapped_column(primary_key=True)
    ticket_id:Mapped[int|None]=mapped_column(ForeignKey('tickets.id'),nullable=True)
    actor_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
    action:Mapped[str]=mapped_column(String(200))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
