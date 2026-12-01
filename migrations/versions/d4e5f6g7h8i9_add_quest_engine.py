"""add quest engine

Revision ID: d4e5f6g7h8i9
Revises: c3d4e5f6g7h8
Create Date: 2026-12-01 07:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd4e5f6g7h8i9'
down_revision: Union[str, None] = 'c3d4e5f6g7h8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('quests') as batch:
        batch.add_column(sa.Column('objectives', sa.Text(), nullable=True))
        batch.add_column(sa.Column('prerequisites', sa.Text(), nullable=True))
        batch.add_column(sa.Column('rewards', sa.Text(), nullable=True))
        batch.add_column(sa.Column('failure_conditions', sa.Text(), nullable=True))
        batch.add_column(sa.Column('branches', sa.Text(), nullable=True))
        batch.add_column(sa.Column('time_window', sa.Text(), nullable=True))

    with op.batch_alter_table('quest_objectives') as batch:
        batch.add_column(sa.Column('objective_type', sa.String(length=30), nullable=False, server_default='flag'))
        batch.add_column(sa.Column('target_id', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('required_count', sa.Integer(), nullable=False, server_default='1'))
        batch.add_column(sa.Column('current_count', sa.Integer(), nullable=False, server_default='0'))
        batch.add_column(sa.Column('objective_group', sa.String(length=50), nullable=True))
        batch.create_index('ix_quest_objectives_instance_group', ['quest_instance_id', 'objective_group'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('quest_objectives') as batch:
        batch.drop_index('ix_quest_objectives_instance_group')
        batch.drop_column('objective_group')
        batch.drop_column('current_count')
        batch.drop_column('required_count')
        batch.drop_column('target_id')
        batch.drop_column('objective_type')

    with op.batch_alter_table('quests') as batch:
        batch.drop_column('time_window')
        batch.drop_column('branches')
        batch.drop_column('failure_conditions')
        batch.drop_column('rewards')
        batch.drop_column('prerequisites')
        batch.drop_column('objectives')