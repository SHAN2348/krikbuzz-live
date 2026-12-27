"""innings summaries and AI phrase bank commentary

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None

NAME = op.f('ck_balls_commentary_status')


def upgrade() -> None:
    op.add_column('innings', sa.Column('summary', sa.JSON(), nullable=True))
    op.drop_constraint(NAME, 'balls', type_='check')
    op.create_check_constraint(NAME, 'balls',
                               "commentary_status in ('pending','ai','bank','template')")


def downgrade() -> None:
    op.drop_constraint(NAME, 'balls', type_='check')
    op.execute("update balls set commentary_status = 'template' where commentary_status = 'bank'")
    op.create_check_constraint(NAME, 'balls',
                               "commentary_status in ('pending','ai','template')")
    op.drop_column('innings', 'summary')
