from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, Index, Numeric, String, Time, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, GUID, SoftDelete, Timestamps, UTCDateTime, UUIDPk
from app.models._common import composite_fk, enum, fk


class MedicationSchedule(UUIDPk, Timestamps, SoftDelete, Base):
    """When a patient takes a medicine (prescribed or self-added)."""
    __tablename__ = "medication_schedules"
    __table_args__ = (
        UniqueConstraint("id", "patient_id"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="dates"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id", index=True)
    prescription_item_id: Mapped[str | None] = fk("prescription_items.id", index=True)
    medication_name: Mapped[str] = mapped_column(String(200))
    dose: Mapped[str] = mapped_column(String(100))
    times_of_day: Mapped[list] = mapped_column(JSON)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    quantity_remaining: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    refill_threshold: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))


class Reminder(UUIDPk, Timestamps, SoftDelete, Base):
    __tablename__ = "reminders"
    __table_args__ = (
        Index(None, "is_active", "next_run_at"),
        composite_fk("fk_reminders_schedule", ["medication_schedule_id", "patient_id"],
                     "medication_schedules", ["id", "patient_id"]),
        composite_fk("fk_reminders_appointment", ["appointment_id", "patient_id"],
                     "appointments", ["id", "patient_id"]),
        CheckConstraint("frequency <> 'interval' OR interval_minutes > 0", name="interval"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id", index=True)
    reminder_type: Mapped[str] = mapped_column(
        enum("reminder_type", "medicine", "water", "walking", "exercise", "running", "sleep",
             "appointment", "refill", "medical_test", "custom")
    )
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(1000))
    medication_schedule_id: Mapped[str | None] = mapped_column(GUID)
    appointment_id: Mapped[str | None] = mapped_column(GUID)
    frequency: Mapped[str] = mapped_column(
        enum("reminder_frequency", "once", "daily", "weekly", "monthly", "interval")
    )
    interval_minutes: Mapped[int | None] = mapped_column()
    days_of_week: Mapped[list | None] = mapped_column(JSON)
    reminder_date: Mapped[date | None] = mapped_column(Date)
    time_of_day: Mapped[time | None] = mapped_column(Time)
    timezone: Mapped[str] = mapped_column(String(64))
    next_run_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    voice_enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("0"))
    voice_language: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(
        enum("reminder_status", "pending", "completed"), server_default="pending"
    )
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("1"))


class ReminderDeliveryLog(UUIDPk, Timestamps, Base):
    __tablename__ = "reminder_delivery_logs"
    __table_args__ = (UniqueConstraint("reminder_id", "scheduled_for", "channel"),)
    reminder_id: Mapped[str] = fk("reminders.id", "CASCADE")
    scheduled_for: Mapped[datetime] = mapped_column(UTCDateTime)
    channel: Mapped[str] = mapped_column(enum("channel", "email", "push", "voice"))
    status: Mapped[str] = mapped_column(
        enum("delivery_status", "pending", "sent", "delivered", "failed"), server_default="pending"
    )
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    user_response: Mapped[str | None] = mapped_column(enum("user_response", "completed", "skipped", "snoozed"))
    responded_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    failure_reason: Mapped[str | None] = mapped_column(String(500))
