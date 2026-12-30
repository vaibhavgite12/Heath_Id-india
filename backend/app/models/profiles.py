from datetime import date, datetime, time

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, Index, SmallInteger, String, Time, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.encryption import EncryptedText
from app.database.base import Base, SoftDelete, Timestamps, UTCDateTime, UUIDPk
from app.models._common import enum, fk


class PatientProfile(UUIDPk, Timestamps, SoftDelete, Base):
    __tablename__ = "patient_profiles"
    __table_args__ = (Index(None, "full_name"),)
    user_id: Mapped[str] = fk("users.id", unique=True)
    medical_id: Mapped[str] = mapped_column(String(20), unique=True)
    full_name: Mapped[str] = mapped_column(String(150))
    date_of_birth: Mapped[date] = mapped_column(Date)
    gender: Mapped[str] = mapped_column(enum("gender", "female", "male", "other", "undisclosed"))
    blood_group: Mapped[str] = mapped_column(
        enum("blood_group", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "unknown"), server_default="unknown"
    )
    address: Mapped[str | None] = mapped_column(EncryptedText)
    user: Mapped["User"] = relationship(back_populates="patient_profile")
    emergency_contacts: Mapped[list["EmergencyContact"]] = relationship()


class EmergencyContact(UUIDPk, Timestamps, SoftDelete, Base):
    __tablename__ = "emergency_contacts"
    patient_id: Mapped[str] = fk("patient_profiles.id", index=True)
    name: Mapped[str] = mapped_column(String(150))
    relationship_to_patient: Mapped[str] = mapped_column(String(50))
    phone: Mapped[str] = mapped_column(EncryptedText)
    priority: Mapped[int] = mapped_column(SmallInteger, server_default=text("1"))


class DoctorProfile(UUIDPk, Timestamps, SoftDelete, Base):
    __tablename__ = "doctor_profiles"
    __table_args__ = (
        UniqueConstraint("medical_council", "registration_number"),
        CheckConstraint("experience_years BETWEEN 0 AND 80", name="experience"),
    )
    user_id: Mapped[str] = fk("users.id", unique=True)
    full_name: Mapped[str] = mapped_column(String(150))
    specialization: Mapped[str] = mapped_column(String(100), index=True)
    qualifications: Mapped[list] = mapped_column(JSON)
    experience_years: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    medical_council: Mapped[str] = mapped_column(String(150))
    registration_number: Mapped[str] = mapped_column(String(60))
    hospital_name: Mapped[str | None] = mapped_column(String(200))
    hospital_address: Mapped[str | None] = mapped_column(String(500))
    # Current status; the history is kept in doctor_verifications.
    verification_status: Mapped[str] = mapped_column(
        enum("doctor_status", "pending", "verified", "rejected", "suspended"), server_default="pending", index=True
    )
    is_accepting_patients: Mapped[bool] = mapped_column(Boolean, server_default=text("1"))
    user: Mapped["User"] = relationship(back_populates="doctor_profile")


class DoctorVerification(UUIDPk, Timestamps, Base):
    __tablename__ = "doctor_verifications"
    doctor_id: Mapped[str] = fk("doctor_profiles.id", index=True)
    reviewed_by_user_id: Mapped[str | None] = fk("users.id", index=True)
    status: Mapped[str] = mapped_column(
        enum("verification_decision", "submitted", "approved", "rejected", "revoked"), server_default="submitted"
    )
    document_storage_key: Mapped[str | None] = mapped_column(String(512))
    remarks: Mapped[str | None] = mapped_column(String(1000))
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class DoctorAvailability(UUIDPk, Timestamps, Base):
    __tablename__ = "doctor_availability"
    __table_args__ = (
        UniqueConstraint("doctor_id", "day_of_week", "start_time"),
        CheckConstraint("day_of_week BETWEEN 0 AND 6", name="day"),
        CheckConstraint("end_time > start_time", name="time_order"),
        CheckConstraint("slot_minutes BETWEEN 5 AND 240", name="slot"),
    )
    doctor_id: Mapped[str] = fk("doctor_profiles.id", "CASCADE")
    day_of_week: Mapped[int] = mapped_column(SmallInteger)  # 0 = Monday
    start_time: Mapped[time] = mapped_column(Time)  # local time in `timezone`
    end_time: Mapped[time] = mapped_column(Time)
    timezone: Mapped[str] = mapped_column(String(64))
    slot_minutes: Mapped[int] = mapped_column(SmallInteger, server_default=text("15"))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("1"))
