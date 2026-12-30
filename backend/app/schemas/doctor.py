"""Doctor registration, profile, verification, and admin review Pydantic schemas."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.schemas.auth import UserOut
from app.schemas.common import FullName, NormalizedEmail, NormalizedPhone, StrongPassword
from app.schemas.surgery import strip_optional_text, strip_text

DoctorStatusLiteral = Literal["pending", "verified", "rejected", "suspended"]
VerificationDecisionLiteral = Literal["submitted", "approved", "rejected", "revoked"]


def validate_qualifications(values: list[str]) -> list[str]:
    if not values or len(values) > 20:
        raise ValueError("Provide between 1 and 20 qualifications")
    cleaned = []
    for item in values:
        text = " ".join(item.strip().split())
        if len(text) < 2 or len(text) > 100:
            raise ValueError("Each qualification must be between 2 and 100 characters")
        cleaned.append(text)
    return cleaned


def validate_storage_key(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > 512:
        raise ValueError("document_storage_key must be 512 characters or fewer")
    if "://" in cleaned or cleaned.startswith("/") or ".." in cleaned:
        raise ValueError("document_storage_key must be a relative private storage key, not a URL or path traversal")
    return cleaned


SpecializationText = Annotated[str, AfterValidator(strip_text(2, 100, "Specialization"))]
MedicalCouncilText = Annotated[str, AfterValidator(strip_text(2, 150, "Medical council"))]
RegistrationNumberText = Annotated[str, AfterValidator(strip_text(2, 60, "Registration number"))]
HospitalNameOpt = Annotated[str | None, AfterValidator(strip_optional_text(200, "Hospital name"))]
HospitalAddressOpt = Annotated[str | None, AfterValidator(strip_optional_text(500, "Hospital address"))]
QualificationsList = Annotated[list[str], AfterValidator(validate_qualifications)]
PrivateStorageKey = Annotated[str | None, AfterValidator(validate_storage_key)]
RemarksOpt = Annotated[str | None, AfterValidator(strip_optional_text(1000, "Remarks"))]


class DoctorRegisterRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "Dr. Kavita Rao",
                "email": "kavita.rao@example.com",
                "phone": "+919876540001",
                "password": "DoctorPass!2026",
                "specialization": "Cardiology",
                "qualifications": ["MBBS", "MD (General Medicine)", "DM (Cardiology)"],
                "experience_years": 9,
                "medical_council": "Karnataka Medical Council",
                "registration_number": "KMC-88421",
                "hospital_name": "HeartCare Institute",
                "hospital_address": "18 Cunningham Road, Bengaluru",
            }
        }
    )

    full_name: FullName
    email: NormalizedEmail
    phone: NormalizedPhone
    password: StrongPassword
    specialization: SpecializationText
    qualifications: QualificationsList
    experience_years: int = Field(default=0, ge=0, le=80)
    medical_council: MedicalCouncilText
    registration_number: RegistrationNumberText
    hospital_name: HospitalNameOpt = None
    hospital_address: HospitalAddressOpt = None


class DoctorProfileOut(BaseModel):
    id: str
    user_id: str
    email: str
    phone: str | None
    status: str
    full_name: str
    specialization: str
    qualifications: list[str]
    experience_years: int
    medical_council: str
    registration_number: str
    hospital_name: str | None
    hospital_address: str | None
    verification_status: DoctorStatusLiteral
    is_accepting_patients: bool
    created_at: datetime
    updated_at: datetime


class DoctorRegisterResponse(BaseModel):
    message: str = "Doctor registered successfully. Verification is pending admin review."
    user: UserOut
    profile: DoctorProfileOut


class DoctorProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "Dr. Kavita S. Rao",
                "specialization": "Interventional Cardiology",
                "qualifications": ["MBBS", "MD", "DM (Cardiology)"],
                "experience_years": 10,
                "hospital_name": "HeartCare Superspeciality",
                "is_accepting_patients": True,
            }
        }
    )

    full_name: FullName | None = None
    phone: NormalizedPhone | None = None
    specialization: SpecializationText | None = None
    qualifications: QualificationsList | None = None
    experience_years: int | None = Field(default=None, ge=0, le=80)
    medical_council: MedicalCouncilText | None = None
    registration_number: RegistrationNumberText | None = None
    hospital_name: HospitalNameOpt = None
    hospital_address: HospitalAddressOpt = None
    is_accepting_patients: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for attr in (
            "full_name",
            "phone",
            "specialization",
            "qualifications",
            "experience_years",
            "medical_council",
            "registration_number",
            "is_accepting_patients",
        ):
            if attr in self.model_fields_set and getattr(self, attr) is None:
                raise ValueError(f"Field '{attr}' cannot be null")
        return self


class DoctorVerificationCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "medical_council": "Karnataka Medical Council",
                "registration_number": "KMC-88421",
                "document_storage_key": "doctor-verifications/kmc-88421-cert.pdf",
                "remarks": "Submitted medical council registration certificate for admin review.",
            }
        }
    )

    medical_council: MedicalCouncilText | None = None
    registration_number: RegistrationNumberText | None = None
    document_storage_key: PrivateStorageKey = None
    remarks: RemarksOpt = None


class DoctorVerificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    doctor_id: str
    reviewed_by_user_id: str | None
    status: VerificationDecisionLiteral
    document_storage_key: str | None
    remarks: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DoctorVerificationStatusResponse(BaseModel):
    doctor_id: str
    verification_status: DoctorStatusLiteral
    medical_council: str
    registration_number: str
    note: str = (
        "Verification uses an internal admin-reviewed workflow; no external medical council registry is connected."
    )
    submissions: list[DoctorVerificationOut]


class AdminDoctorPendingOut(BaseModel):
    doctor: DoctorProfileOut
    latest_submission: DoctorVerificationOut | None = None


class AdminDoctorDetailOut(BaseModel):
    doctor: DoctorProfileOut
    submissions: list[DoctorVerificationOut]


class AdminApproveRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"remarks": "Registration certificate reviewed and approved."}}
    )

    remarks: RemarksOpt = None


class AdminRejectRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"reason": "Medical council registration document is illegible."}}
    )

    reason: Annotated[str, AfterValidator(strip_text(3, 1000, "Rejection reason"))]
