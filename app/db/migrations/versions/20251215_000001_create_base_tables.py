"""create base tables

Revision ID: 20251215_000001
Revises: 
Create Date: 2025-12-15 00:00:00
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20251215_000001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "players",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("name", name="uq_players_name"),
    )

    op.create_table(
        "games",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("played_at", sa.DateTime(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
    )

    op.create_table(
        "game_players",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("game_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("total_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rank", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["game_id"], ["games.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("game_id", "player_id", name="uq_game_player"),
    )

    op.create_table(
        "score_breakdowns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("game_player_id", sa.Integer(), nullable=False),
        sa.Column("military", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("money", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wonder", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("blue", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("yellow", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("purple", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("green", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["game_player_id"], ["game_players.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("game_player_id"),
    )


def downgrade() -> None:
    op.drop_table("score_breakdowns")
    op.drop_table("game_players")
    op.drop_table("games")
    op.drop_table("players")
