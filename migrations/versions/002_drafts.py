"""Immutable source snapshots for human reviewed drafts."""
from alembic import op
import sqlalchemy as sa
revision='002'
down_revision='001'
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('drafts',sa.Column('id',sa.Integer,primary_key=True),sa.Column('ticket_id',sa.Integer,sa.ForeignKey('tickets.id'),nullable=False),sa.Column('ticket_version',sa.Integer,nullable=False),sa.Column('body',sa.Text,nullable=False),sa.Column('source_snapshot',sa.Text,nullable=False),sa.Column('article_ids',sa.Text,nullable=False),sa.Column('provider',sa.String(30),nullable=False),sa.Column('simulated',sa.Boolean,nullable=False),sa.Column('warning',sa.Text,nullable=False),sa.Column('approved',sa.Boolean,nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
def downgrade(): op.drop_table('drafts')
