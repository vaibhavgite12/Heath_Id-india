"""Database queries for patient reminders."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Reminder


def list_patient_reminders(
    db: Session,
    patient_id: str,
    *,
    category: str | None = None,
    status: str | None = None,
) -> list[Reminder]:
    stmt = select(Reminder).where(
        Reminder.patient_id == patient_id,
        Reminder.deleted_at.is_(None),
    )
    if category is not None:
        stmt = stmt.where(Reminder.reminder_type == category)
    if status is not None:
        stmt = stmt.where(Reminder.status == status)
    return list(
        db.scalars(
            stmt.order_by(
                Reminder.status.asc(),
                Reminder.reminder_date.asc(),
                Reminder.time_of_day.asc(),
                Reminder.created_at.desc(),
            )
        ).all()
    )


def get_patient_reminder(
    db: Session,
    patient_id: str,
    reminder_id: str,
) -> Reminder | None:
    return db.scalar(
        select(Reminder).where(
            Reminder.id == reminder_id,
            Reminder.patient_id == patient_id,
            Reminder.deleted_at.is_(None),
        )
    )
