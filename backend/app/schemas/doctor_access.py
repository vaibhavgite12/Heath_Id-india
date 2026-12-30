"""Pydantic schemas for authorized doctor access to patient records."""
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.common import BloodGroupLiteral, GenderLiteral


class ConsentedPatientOut(BaseModel):
    patient_id: str
    medical_id: str
    full_name: str
    date_of_birth: date
    gender: GenderLiteral
    blood_group: BloodGroupLiteral
    consent_id: str
    granted_at: datetime | None
    expires_at: datetime | None
    can_view_history: bool
    can_view_all_reports: bool
    can_view_prescriptions: bool


class DoctorPatientReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    category_id: str
    title: str
    report_date: date | None
    uploaded_at: datetime
    storage_bucket: str
    storage_key: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    status: str


class DoctorPrescriptionItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    medication_id: str | None
    medicine_name: str
    dosage: str
    frequency: str
    duration_days: int | None
    instructions: str | None
    start_date: date
    end_date: date | None


class DoctorPrescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    doctor_id: str
    consultation_id: str | None
    issued_at: datetime
    status: str
    notes: str | None
    items: list[DoctorPrescriptionItemOut]


class DoctorMedicationScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    prescription_item_id: str | None
    medication_name: str
    dose: str
    times_of_day: list[str]
    start_date: date
    end_date: date | None
    quantity_remaining: Decimal | None
    refill_threshold: Decimal | None


class DoctorPatientMedicationsOut(BaseModel):
    patient_id: str
    prescriptions: list[DoctorPrescriptionOut]
    medication_schedules: list[DoctorMedicationScheduleOut]
