"""add character stats

Revision ID: a1b2c3d4e5f6
Revises: 93a5bcc50f68
Create Date: 2026-12-01 05:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '93a5bcc50f68'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('characters', sa.Column('background', sa.String(length=50), nullable=True))
    op.add_column('characters', sa.Column('hp', sa.Integer(), nullable=False, server_default='100'))
    op.add_column('characters', sa.Column('max_hp', sa.Integer(), nullable=False, server_default='100'))
    op.add_column('characters', sa.Column('stamina', sa.Integer(), nullable=False, server_default='100'))
    op.add_column('characters', sa.Column('max_stamina', sa.Integer(), nullable=False, server_default='100'))
    op.add_column('characters', sa.Column('morale', sa.Integer(), nullable=False, server_default='100'))
    op.add_column('characters', sa.Column('max_morale', sa.Integer(), nullable=False, server_default='100'))
    op.add_column('characters', sa.Column('level', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('characters', sa.Column('experience', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('characters', sa.Column('reputation', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('player_inventory', sa.Column('is_equipped', sa.Integer(), nullable=False, server_default='0'))


def downgrade() -> None:
    op.drop_column('player_inventory', 'is_equipped')
    op.drop_column('characters', 'reputation')
    op.drop_column('characters', 'experience')
    op.drop_column('characters', 'level')
    op.drop_column('characters', 'max_morale')
    op.drop_column('characters', 'morale')
    op.drop_column('characters', 'max_stamina')
    op.drop_column('characters', 'stamina')
    op.drop_column('characters', 'max_hp')
    op.drop_column('characters', 'hp')
    op.drop_column('characters', 'background')