"""add combat military

Revision ID: g7h8i9j0k1l2
Revises: f6g7h8i9j0k1
Create Date: 2026-12-01 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'g7h8i9j0k1l2'
down_revision: Union[str, None] = 'f6g7h8i9j0k1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('locations') as batch:
        batch.add_column(sa.Column('defense', sa.Integer(), nullable=False, server_default='0'))

    op.create_table(
        'troop_types',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('attack', sa.Integer(), nullable=False),
        sa.Column('defense', sa.Integer(), nullable=False),
        sa.Column('speed', sa.Integer(), nullable=False),
        sa.Column('cost', sa.Integer(), nullable=False),
        sa.Column('counter_vs', sa.String(length=255), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )

    op.create_table(
        'armies',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('faction_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('commander_id', sa.Integer(), nullable=True),
        sa.Column('size', sa.Integer(), nullable=False),
        sa.Column('morale', sa.Integer(), nullable=False),
        sa.Column('composition', sa.Text(), nullable=True),
        sa.Column('created_day', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['faction_id'], ['factions.id']),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id']),
        sa.ForeignKeyConstraint(['commander_id'], ['characters.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_armies_faction_id', 'armies', ['faction_id'], unique=False)
    op.create_index('ix_armies_location_id', 'armies', ['location_id'], unique=False)

    op.create_table(
        'campaigns',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('faction_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('start_day', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['faction_id'], ['factions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_campaigns_faction_id', 'campaigns', ['faction_id'], unique=False)

    op.create_table(
        'battles',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('campaign_id', sa.Integer(), nullable=True),
        sa.Column('attacker_army_id', sa.Integer(), nullable=True),
        sa.Column('defender_army_id', sa.Integer(), nullable=True),
        sa.Column('location_id', sa.Integer(), nullable=True),
        sa.Column('winner', sa.String(length=20), nullable=False),
        sa.Column('attacker_losses', sa.Integer(), nullable=False),
        sa.Column('defender_losses', sa.Integer(), nullable=False),
        sa.Column('world_day', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['campaign_id'], ['campaigns.id']),
        sa.ForeignKeyConstraint(['attacker_army_id'], ['armies.id']),
        sa.ForeignKeyConstraint(['defender_army_id'], ['armies.id']),
        sa.ForeignKeyConstraint(['location_id'], ['locations.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_battles_campaign_id', 'battles', ['campaign_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_battles_campaign_id', table_name='battles')
    op.drop_table('battles')
    op.drop_index('ix_campaigns_faction_id', table_name='campaigns')
    op.drop_table('campaigns')
    op.drop_index('ix_armies_location_id', table_name='armies')
    op.drop_index('ix_armies_faction_id', table_name='armies')
    op.drop_table('armies')
    op.drop_table('troop_types')
    with op.batch_alter_table('locations') as batch:
        batch.drop_column('defense')