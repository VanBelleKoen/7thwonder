"""rename score breakdown color columns

Revision ID: 20251215_000002
Revises: 20251215_000001
Create Date: 2025-12-15 00:30:00
"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "20251215_000002"
down_revision = "20251215_000001"
branch_labels = None
depends_on = None


OLD_TO_NEW = {
    "blue": "culture",
    "yellow": "trade",
    "purple": "guilds",
    "green": "science",
}


def upgrade() -> None:
    with op.batch_alter_table("score_breakdowns") as batch_op:
        for old, new in OLD_TO_NEW.items():
            batch_op.alter_column(old, new_column_name=new)


def downgrade() -> None:
    with op.batch_alter_table("score_breakdowns") as batch_op:
        for old, new in OLD_TO_NEW.items():
            batch_op.alter_column(new, new_column_name=old)
