"""add npc system

Revision ID: c3d4e5f6g7h8
Revises: b2c3d4e5f6g7
Create Date: 2026-12-01 06:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c3d4e5f6g7h8'
down_revision: Union[str, None] = 'b2c3d4e5f6g7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'npc_goals',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('npc_id', sa.Integer(), nullable=False),
        sa.Column('goal_text', sa.Text(), nullable=False),
        sa.Column('goal_type', sa.String(length=50), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('world_day_created', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['npc_id'], ['characters.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_npc_goals_npc_id', 'npc_goals', ['npc_id'], unique=False)

    op.create_table(
        'npc_profiles',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('npc_id', sa.Integer(), nullable=False),
        sa.Column('personality', sa.Text(), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('current_goal_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['npc_id'], ['characters.id']),
        sa.ForeignKeyConstraint(['current_goal_id'], ['npc_goals.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('npc_id'),
    )

    op.create_table(
        'npc_schedules',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('npc_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('start_hour', sa.Integer(), nullable=False),
        sa.Column('end_hour', sa.Integer(), nullable=False),
        sa.Column('activity', sa.String(length=255), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['npc_id'], ['characters.id']),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_npc_schedules_npc_id', 'npc_schedules', ['npc_id'], unique=False)

    with op.batch_alter_table('npc_memory') as batch:
        batch.add_column(sa.Column('memory_type', sa.String(length=10), nullable=False, server_default='short'))
        batch.add_column(sa.Column('location_id', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('participant_ids', sa.Text(), nullable=True))
        batch.add_column(sa.Column('decay_at_day', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('promoted', sa.Integer(), nullable=False, server_default='0'))
        batch.create_index('ix_npc_memory_npc_id_type', ['npc_id', 'memory_type'], unique=False)
        batch.create_index('ix_npc_memory_npc_id_importance', ['npc_id', 'importance'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('npc_memory') as batch:
        batch.drop_index('ix_npc_memory_npc_id_importance')
        batch.drop_index('ix_npc_memory_npc_id_type')
        batch.drop_column('promoted')
        batch.drop_column('decay_at_day')
        batch.drop_column('participant_ids')
        batch.drop_column('location_id')
        batch.drop_column('memory_type')

    op.drop_index('ix_npc_schedules_npc_id', table_name='npc_schedules')
    op.drop_table('npc_schedules')
    op.drop_table('npc_profiles')
    op.drop_index('ix_npc_goals_npc_id', table_name='npc_goals')
    op.drop_table('npc_goals')