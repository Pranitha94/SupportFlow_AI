"""Initial relational workflow schema."""
from alembic import op
import sqlalchemy as sa
revision='001'
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('users',sa.Column('id',sa.Integer,primary_key=True),sa.Column('name',sa.String(100),nullable=False),sa.Column('email',sa.String(254),nullable=False,unique=True),sa.Column('password_hash',sa.String(255),nullable=False),sa.Column('role',sa.String(20),nullable=False))
    op.create_table('tickets',sa.Column('id',sa.Integer,primary_key=True),sa.Column('title',sa.String(200),nullable=False),sa.Column('description',sa.Text,nullable=False),sa.Column('category',sa.String(20),nullable=False),sa.Column('priority',sa.String(20),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('customer_id',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('assignee_id',sa.Integer,sa.ForeignKey('users.id')),sa.Column('version',sa.Integer,nullable=False),*[sa.Column(n,sa.DateTime(timezone=True),nullable=n in ('first_response_at','resolved_at')) for n in ('created_at','updated_at','sla_due_at','first_response_at','resolved_at')])
    op.create_index('ix_tickets_customer_id','tickets',['customer_id'])
    op.create_index('ix_tickets_status_created','tickets',['status','created_at'])
    op.create_table('messages',sa.Column('id',sa.Integer,primary_key=True),sa.Column('ticket_id',sa.Integer,sa.ForeignKey('tickets.id'),nullable=False),sa.Column('author_id',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('body',sa.Text,nullable=False),sa.Column('internal',sa.Boolean,nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('audits',sa.Column('id',sa.Integer,primary_key=True),sa.Column('ticket_id',sa.Integer,sa.ForeignKey('tickets.id')),sa.Column('actor_id',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('action',sa.String(200),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('articles',sa.Column('id',sa.Integer,primary_key=True),sa.Column('title',sa.String(200),nullable=False),sa.Column('content',sa.Text,nullable=False),sa.Column('category',sa.String(20),nullable=False))
def downgrade():
    for table in ['articles','audits','messages','tickets','users']: op.drop_table(table)
