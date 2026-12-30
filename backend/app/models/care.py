from datetime import date, datetime

from sqlalchemy import CheckConstraint, Computed, Date, Index, SmallInteger, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.encryption import EncryptedText
from app.database.base import Base, SoftDelete, Timestamps, UTCDateTime, UUIDPk
from app.models._common import composite_fk, enum, fk


class Appointment(UUIDPk, Timestamps, Base):
    __tablename__ = "appointments"
    __table_args__ = (
        UniqueConstraint("id", "patient_id"),
        UniqueConstraint("id", "patient_id", "doctor_id"),
        UniqueConstraint("doctor_id", "booked_slot"),  # no two live bookings at one start time
        Index(None, "patient_id", "starts_at"),
        Index(None, "doctor_id", "starts_at"),
        CheckConstraint("ends_at > starts_at", name="time_order"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id")
    doctor_id: Mapped[str] = fk("doctor_profiles.id")
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime)
    ends_at: Mapped[datetime] = mapped_column(UTCDateTime)
    status: Mapped[str] = mapped_column(
        enum("appointment_status", "requested", "confirmed", "completed", "cancelled", "rescheduled", "no_show"),
        server_default="requested",
    )
    reason: Mapped[str | None] = mapped_column(String(500))
    rescheduled_from_id: Mapped[str | None] = fk("appointments.id", unique=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    cancelled_by_user_id: Mapped[str | None] = fk("users.id", index=True)
    cancellation_reason: Mapped[str | None] = mapped_column(String(500))
    booked_slot: Mapped[datetime | None] = mapped_column(
        UTCDateTime, Computed("IF(status IN ('requested','confirmed'), starts_at, NULL)", persisted=False)
    )


class Consultation(UUIDPk, Timestamps, SoftDelete, Base):
    __tablename__ = "consultations"
    __table_args__ = (
        UniqueConstraint("id", "patient_id", "doctor_id"),
        Index(None, "patient_id", "consulted_at"),
        composite_fk("fk_consultations_appointment", ["appointment_id", "patient_id", "doctor_id"],
                     "appointments", ["id", "patient_id", "doctor_id"]),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id")
    doctor_id: Mapped[str] = fk("doctor_profiles.id", index=True)
    appointment_id: Mapped[str | None] = mapped_column(Appointment.__table__.c.id.type, unique=True)
    consulted_at: Mapped[datetime] = mapped_column(UTCDateTime)
    chief_complaint: Mapped[str | None] = mapped_column(EncryptedText)
    clinical_notes: Mapped[str | None] = mapped_column(EncryptedText)
    follow_up_on: Mapped[date | None] = mapped_column(Date)


class Medication(UUIDPk, Timestamps, Base):
    __tablename__ = "medications"
    __table_args__ = (UniqueConstraint("name", "strength", "form"),)
    name: Mapped[str] = mapped_column(String(200))
    generic_name: Mapped[str | None] = mapped_column(String(200), index=True)
    strength: Mapped[str] = mapped_column(String(60), server_default="")
    form: Mapped[str] = mapped_column(String(60), server_default="")


class Prescription(UUIDPk, Timestamps, SoftDelete, Base):
    __tablename__ = "prescriptions"
    __table_args__ = (
        Index(None, "patient_id", "status"),
        composite_fk("fk_prescriptions_consultation", ["consultation_id", "patient_id", "doctor_id"],
                     "consultations", ["id", "patient_id", "doctor_id"]),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id")
    doctor_id: Mapped[str] = fk("doctor_profiles.id", index=True)
    consultation_id: Mapped[str | None] = mapped_column(Consultation.__table__.c.id.type, index=True)
    issued_at: Mapped[datetime] = mapped_column(UTCDateTime)
    status: Mapped[str] = mapped_column(
        enum("prescription_status", "draft", "active", "completed", "cancelled"), server_default="draft"
    )
    notes: Mapped[str | None] = mapped_column(EncryptedText)
    items: Mapped[list["PrescriptionItem"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class PrescriptionItem(UUIDPk, Timestamps, Base):
    __tablename__ = "prescription_items"
    __table_args__ = (
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="dates"),
        CheckConstraint("duration_days IS NULL OR duration_days > 0", name="duration"),
    )
    prescription_id: Mapped[str] = fk("prescriptions.id", "CASCADE", index=True)
    medication_id: Mapped[str | None] = fk("medications.id", index=True)
    medicine_name: Mapped[str] = mapped_column(String(200))  # exactly as written; legal record
    dosage: Mapped[str] = mapped_column(String(100))
    frequency: Mapped[str] = mapped_column(String(100))
    duration_days: Mapped[int | None] = mapped_column(SmallInteger)
    instructions: Mapped[str | None] = mapped_column(String(1000))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
