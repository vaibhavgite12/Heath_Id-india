from datetime import date

from sqlalchemy import Boolean, CheckConstraint, Date, Index, SmallInteger, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.encryption import EncryptedText
from app.database.base import Base, SoftDelete, Timestamps, UUIDPk
from app.models._common import enum, fk


class MedicalCondition(UUIDPk, Timestamps, Base):
    """Catalogue: one row per condition name."""
    __tablename__ = "medical_conditions"
    name: Mapped[str] = mapped_column(String(200), unique=True)
    icd10_code: Mapped[str | None] = mapped_column(String(10), index=True)


class _PatientRecord(UUIDPk, Timestamps, SoftDelete):
    pass


class MedicalHistory(_PatientRecord, Base):
    __tablename__ = "medical_history"
    __table_args__ = (
        Index(None, "patient_id", "entry_type", "status"),
        CheckConstraint("resolved_on IS NULL OR onset_on IS NULL OR resolved_on >= onset_on", name="dates"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id")
    condition_id: Mapped[str | None] = fk("medical_conditions.id", index=True)
    recorded_by_user_id: Mapped[str] = fk("users.id", index=True)
    entry_type: Mapped[str] = mapped_column(enum("history_type", "disease", "chronic_condition", "medical_note"))
    status: Mapped[str] = mapped_column(
        enum("history_status", "active", "resolved", "unknown"), server_default="unknown"
    )
    onset_on: Mapped[date | None] = mapped_column(Date)
    resolved_on: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(EncryptedText)
    condition: Mapped[MedicalCondition | None] = relationship()


class Allergy(UUIDPk, Timestamps, Base):
    __tablename__ = "allergies"
    name: Mapped[str] = mapped_column(String(150), unique=True)
    category: Mapped[str] = mapped_column(enum("allergy_category", "drug", "food", "environmental", "other"))


class PatientAllergy(_PatientRecord, Base):
    __tablename__ = "patient_allergies"
    __table_args__ = (UniqueConstraint("patient_id", "allergy_id"),)
    patient_id: Mapped[str] = fk("patient_profiles.id")
    allergy_id: Mapped[str] = fk("allergies.id", index=True)
    severity: Mapped[str] = mapped_column(
        enum("severity", "mild", "moderate", "severe", "unknown"), server_default="unknown"
    )
    reaction: Mapped[str | None] = mapped_column(String(500))
    noted_on: Mapped[date | None] = mapped_column(Date)
    allergy: Mapped[Allergy] = relationship()


class Surgery(_PatientRecord, Base):
    __tablename__ = "surgeries"
    patient_id: Mapped[str] = fk("patient_profiles.id", index=True)
    procedure_name: Mapped[str] = mapped_column(String(200))
    performed_on: Mapped[date | None] = mapped_column(Date)
    hospital_name: Mapped[str | None] = mapped_column(String(200))
    surgeon_name: Mapped[str | None] = mapped_column(String(150))
    notes: Mapped[str | None] = mapped_column(EncryptedText)


class Hospitalization(_PatientRecord, Base):
    __tablename__ = "hospitalizations"
    __table_args__ = (
        CheckConstraint("discharged_on IS NULL OR discharged_on >= admitted_on", name="dates"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id", index=True)
    hospital_name: Mapped[str] = mapped_column(String(200))
    reason: Mapped[str] = mapped_column(String(500))
    admitted_on: Mapped[date] = mapped_column(Date)
    discharged_on: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(EncryptedText)


class Vaccination(_PatientRecord, Base):
    __tablename__ = "vaccinations"
    patient_id: Mapped[str] = fk("patient_profiles.id", index=True)
    vaccine_name: Mapped[str] = mapped_column(String(150))
    dose_number: Mapped[int | None] = mapped_column(SmallInteger)
    administered_on: Mapped[date] = mapped_column(Date)
    next_due_on: Mapped[date | None] = mapped_column(Date, index=True)
    provider: Mapped[str | None] = mapped_column(String(200))


class FamilyMedicalHistory(_PatientRecord, Base):
    __tablename__ = "family_medical_history"
    patient_id: Mapped[str] = fk("patient_profiles.id", index=True)
    condition_id: Mapped[str] = fk("medical_conditions.id", index=True)
    relation: Mapped[str] = mapped_column(String(50))
    age_at_onset: Mapped[int | None] = mapped_column(SmallInteger)
    notes: Mapped[str | None] = mapped_column(EncryptedText)
