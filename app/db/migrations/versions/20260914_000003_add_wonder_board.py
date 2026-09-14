"""add wonder board to game players

Revision ID: 20260914_000003
Revises: 20251215_000002
Create Date: 2026-09-14 00:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260914_000003"
down_revision = "20251215_000002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("game_players") as batch_op:
        batch_op.add_column(sa.Column("wonder_board", sa.String(length=120), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("game_players") as batch_op:
        batch_op.drop_column("wonder_board")
