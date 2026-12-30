"""Authentication and registration Pydantic schemas."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import (
    BloodGroupLiteral,
    FullName,
    GenderLiteral,
    NormalizedEmail,
    NormalizedPhone,
    OptionalAddress,
    StrongPassword,
    ValidDOB,
)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    phone: str | None
    role: str
    status: str
    email_verified_at: datetime | None
    last_login_at: datetime | None
    created_at: datetime


class PatientProfileSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    medical_id: str
    full_name: str
    date_of_birth: date
    gender: GenderLiteral
    blood_group: BloodGroupLiteral
    address: str | None
    created_at: datetime
    updated_at: datetime


class PatientRegisterRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "Aarav Sharma",
                "email": "aarav.sharma@example.com",
                "phone": "+919876543210",
                "password": "StrongPass!2026",
                "date_of_birth": "1996-05-14",
                "gender": "male",
                "blood_group": "O+",
                "address": "221B MG Road, Bengaluru",
            }
        }
    )

    full_name: FullName
    email: NormalizedEmail
    phone: NormalizedPhone
    password: StrongPassword
    date_of_birth: ValidDOB
    gender: GenderLiteral
    blood_group: BloodGroupLiteral = "unknown"
    address: OptionalAddress = None


class PatientRegisterResponse(BaseModel):
    message: str = "Patient registered successfully"
    user: UserOut
    profile: PatientProfileSummaryOut


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "aarav.sharma@example.com",
                "password": "StrongPass!2026",
            }
        }
    )

    email: NormalizedEmail
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=512)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class AuthMeResponse(BaseModel):
    user: UserOut
    permissions: list[str]
    patient_profile: PatientProfileSummaryOut | None = None


class ErrorResponse(BaseModel):
    detail: str
