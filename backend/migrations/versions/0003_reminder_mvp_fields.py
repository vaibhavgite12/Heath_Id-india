"""Add description, reminder_date, status, completed_at, and extended reminder_type enum to reminders.

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

OLD_REMINDER_TYPES = (
    "medicine",
    "water",
    "walking",
    "exercise",
    "running",
    "sleep",
    "appointment",
    "refill",
)
NEW_REMINDER_TYPES = OLD_REMINDER_TYPES + ("medical_test", "custom")


def upgrade() -> None:
    op.alter_column(
        "reminders",
        "reminder_type",
        existing_type=sa.Enum(*OLD_REMINDER_TYPES, name="reminder_type"),
        type_=sa.Enum(*NEW_REMINDER_TYPES, name="reminder_type"),
        existing_nullable=False,
    )
    op.add_column("reminders", sa.Column("description", sa.String(length=1000), nullable=True))
    op.add_column("reminders", sa.Column("reminder_date", sa.Date(), nullable=True))
    op.add_column(
        "reminders",
        sa.Column(
            "status",
            sa.Enum("pending", "completed", name="reminder_status"),
            server_default="pending",
            nullable=False,
        ),
    )
    op.add_column("reminders", sa.Column("completed_at", mysql.DATETIME(fsp=6), nullable=True))


def downgrade() -> None:
    op.drop_column("reminders", "completed_at")
    op.drop_column("reminders", "status")
    op.drop_column("reminders", "reminder_date")
    op.drop_column("reminders", "description")
    op.alter_column(
        "reminders",
        "reminder_type",
        existing_type=sa.Enum(*NEW_REMINDER_TYPES, name="reminder_type"),
        type_=sa.Enum(*OLD_REMINDER_TYPES, name="reminder_type"),
        existing_nullable=False,
    )
