"""add faction politics

Revision ID: e5f6g7h8i9j0
Revises: d4e5f6g7h8i9
Create Date: 2026-12-01 08:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e5f6g7h8i9j0'
down_revision: Union[str, None] = 'd4e5f6g7h8i9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('factions') as batch:
        batch.add_column(sa.Column('parent_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_factions_parent', 'factions', ['parent_id'], ['id'])

    op.create_table(
        'faction_relations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('faction_a_id', sa.Integer(), nullable=False),
        sa.Column('faction_b_id', sa.Integer(), nullable=False),
        sa.Column('relation_type', sa.String(length=20), nullable=False),
        sa.Column('value', sa.Integer(), nullable=False),
        sa.Column('world_day', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['faction_a_id'], ['factions.id']),
        sa.ForeignKeyConstraint(['faction_b_id'], ['factions.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('faction_a_id', 'faction_b_id'),
    )
    op.create_index('ix_faction_relations_a', 'faction_relations', ['faction_a_id'], unique=False)
    op.create_index('ix_faction_relations_b', 'faction_relations', ['faction_b_id'], unique=False)

    op.create_table(
        'player_faction_reputation',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('player_id', sa.Integer(), nullable=False),
        sa.Column('faction_id', sa.Integer(), nullable=False),
        sa.Column('value', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['player_id'], ['player_profiles.id']),
        sa.ForeignKeyConstraint(['faction_id'], ['factions.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('player_id', 'faction_id'),
    )
    op.create_index('ix_player_faction_reputation_faction_id', 'player_faction_reputation', ['faction_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_player_faction_reputation_faction_id', table_name='player_faction_reputation')
    op.drop_table('player_faction_reputation')
    op.drop_index('ix_faction_relations_b', table_name='faction_relations')
    op.drop_index('ix_faction_relations_a', table_name='faction_relations')
    op.drop_table('faction_relations')
    with op.batch_alter_table('factions') as batch:
        batch.drop_constraint('fk_factions_parent', type_='foreignkey')
        batch.drop_column('parent_id')