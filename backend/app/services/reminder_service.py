"""Business logic for patient reminder management."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import utcnow
from app.models import AuditLog, PatientProfile, Reminder, User
from app.repositories import reminder_repository as repo
from app.schemas.reminder import ReminderCreate, ReminderUpdate

_REPEAT_TO_FREQ = {
    "none": "once",
    "daily": "daily",
    "weekly": "weekly",
}


def _compute_next_run(reminder_date, reminder_time) -> datetime | None:
    if reminder_date is not None and reminder_time is not None:
        return datetime.combine(reminder_date, reminder_time)
    return None


def create_reminder(
    db: Session,
    user: User,
    profile: PatientProfile,
    payload: ReminderCreate,
    *,
    ip_address: str | None = None,
) -> Reminder:
    record = Reminder(
        patient_id=profile.id,
        reminder_type=payload.category,
        title=payload.title,
        description=payload.description,
        frequency=_REPEAT_TO_FREQ[payload.repeat_type],
        reminder_date=payload.reminder_date,
        time_of_day=payload.reminder_time,
        timezone=payload.timezone,
        next_run_at=_compute_next_run(payload.reminder_date, payload.reminder_time),
        status="pending",
        is_active=True,
    )
    db.add(record)
    db.flush()
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="reminder.created",
            entity_type="reminder",
            entity_id=record.id,
            details={"category": record.reminder_type, "frequency": record.frequency},
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(record)
    return record


def list_reminders(
    db: Session,
    profile: PatientProfile,
    *,
    category: str | None = None,
    status: str | None = None,
) -> list[Reminder]:
    return repo.list_patient_reminders(db, profile.id, category=category, status=status)


def get_reminder(
    db: Session,
    profile: PatientProfile,
    reminder_id: str,
) -> Reminder:
    record = repo.get_patient_reminder(db, profile.id, reminder_id)
    if record is None:
        raise NotFoundError("Reminder not found")
    return record


def update_reminder(
    db: Session,
    user: User,
    profile: PatientProfile,
    reminder_id: str,
    payload: ReminderUpdate,
    *,
    ip_address: str | None = None,
) -> Reminder:
    record = get_reminder(db, profile, reminder_id)
    fields = payload.model_fields_set

    if "title" in fields:
        record.title = payload.title
    if "description" in fields:
        record.description = payload.description
    if "category" in fields:
        record.reminder_type = payload.category
    if "reminder_date" in fields:
        record.reminder_date = payload.reminder_date
    if "reminder_time" in fields:
        record.time_of_day = payload.reminder_time
    if "repeat_type" in fields:
        record.frequency = _REPEAT_TO_FREQ[payload.repeat_type]
    if "timezone" in fields:
        record.timezone = payload.timezone
    if "status" in fields:
        record.status = payload.status
        if payload.status == "completed":
            record.completed_at = utcnow()
            record.is_active = False
        else:
            record.completed_at = None
            record.is_active = True

    record.next_run_at = _compute_next_run(record.reminder_date, record.time_of_day)

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="reminder.updated",
            entity_type="reminder",
            entity_id=record.id,
            details={"updated_fields": sorted(fields)},
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(record)
    return record


def mark_reminder_completed(
    db: Session,
    user: User,
    profile: PatientProfile,
    reminder_id: str,
    *,
    ip_address: str | None = None,
) -> Reminder:
    record = get_reminder(db, profile, reminder_id)
    if record.status != "completed":
        record.status = "completed"
        record.completed_at = utcnow()
        record.is_active = False
        db.add(
            AuditLog(
                actor_user_id=user.id,
                action="reminder.completed",
                entity_type="reminder",
                entity_id=record.id,
                ip_address=ip_address,
            )
        )
        db.commit()
        db.refresh(record)
    return record


def delete_reminder(
    db: Session,
    user: User,
    profile: PatientProfile,
    reminder_id: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_reminder(db, profile, reminder_id)
    record.deleted_at = utcnow()
    record.is_active = False
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="reminder.deleted",
            entity_type="reminder",
            entity_id=record.id,
            ip_address=ip_address,
        )
    )
    db.commit()
