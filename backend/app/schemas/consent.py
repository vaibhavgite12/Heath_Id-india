"""Patient consent management Pydantic schemas."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.schemas.surgery import strip_text

ConsentStatusLiteral = Literal["requested", "active", "denied", "revoked", "expired"]
PurposeText = Annotated[str, AfterValidator(strip_text(3, 500, "Purpose"))]


class PatientConsentCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "doctor_id": "33333333-3333-3333-3333-333333333333",
                "purpose": "Cardiology consultation and report review",
                "can_view_history": True,
                "can_view_all_reports": True,
                "can_view_prescriptions": True,
                "expires_in_days": 30,
            }
        }
    )

    doctor_id: str = Field(min_length=36, max_length=36)
    purpose: PurposeText
    can_view_history: bool = False
    can_view_all_reports: bool = False
    can_view_prescriptions: bool = False
    report_ids: list[str] = Field(default_factory=list, max_length=100)
    expires_at: datetime | None = None
    expires_in_days: int | None = Field(default=None, ge=1, le=365)

    @model_validator(mode="after")
    def validate_scope_and_expiry(self):
        if self.expires_at is not None and self.expires_in_days is not None:
            raise ValueError("Provide either expires_at or expires_in_days, not both")
        if not (
            self.can_view_history
            or self.can_view_all_reports
            or self.can_view_prescriptions
            or self.report_ids
        ):
            raise ValueError("Grant at least one access scope or specific report_id")
        return self


class DoctorBriefOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    specialization: str
    hospital_name: str | None
    verification_status: str


class PatientConsentOut(BaseModel):
    id: str
    patient_id: str
    doctor_id: str
    status: ConsentStatusLiteral
    purpose: str
    can_view_history: bool
    can_view_all_reports: bool
    can_view_prescriptions: bool
    granted_report_ids: list[str] = Field(default_factory=list)
    granted_at: datetime | None
    expires_at: datetime | None
    revoked_at: datetime | None
    doctor: DoctorBriefOut | None = None
    created_at: datetime
    updated_at: datetime
