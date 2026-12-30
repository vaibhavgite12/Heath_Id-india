"""Add language and structured_summary columns to ai_analyses.

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "ai_analyses",
        sa.Column("language", sa.String(length=20), server_default="en", nullable=False),
    )
    op.add_column(
        "ai_analyses",
        sa.Column("structured_summary", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("ai_analyses", "structured_summary")
    op.drop_column("ai_analyses", "language")
