"""Surgery record Pydantic schemas."""
from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, model_validator

from app.schemas.medical_history import ClinicalNotes, PastOrTodayDate


def strip_text(min_len: int, max_len: int, label: str):
    def _validate(value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < min_len or len(cleaned) > max_len:
            raise ValueError(f"{label} must be between {min_len} and {max_len} characters")
        return cleaned

    return _validate


def strip_optional_text(max_len: int, label: str):
    def _validate(value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            return None
        if len(cleaned) > max_len:
            raise ValueError(f"{label} must be {max_len} characters or fewer")
        return cleaned

    return _validate


ProcedureName = Annotated[str, AfterValidator(strip_text(2, 200, "Procedure name"))]
OptionalHospitalName = Annotated[str | None, AfterValidator(strip_optional_text(200, "Hospital name"))]
OptionalSurgeonName = Annotated[str | None, AfterValidator(strip_optional_text(150, "Surgeon name"))]


class SurgeryCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "procedure_name": "Laparoscopic Appendectomy",
                "performed_on": "2021-09-12",
                "hospital_name": "City Care Hospital",
                "surgeon_name": "Dr. R. Menon",
                "notes": "Uncomplicated procedure; discharged after 48 hours.",
            }
        }
    )

    procedure_name: ProcedureName
    performed_on: PastOrTodayDate | None = None
    hospital_name: OptionalHospitalName = None
    surgeon_name: OptionalSurgeonName = None
    notes: ClinicalNotes = None


class SurgeryUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "hospital_name": "City Care Multispeciality Hospital",
                "notes": "Post-op recovery completed without complications.",
            }
        }
    )

    procedure_name: ProcedureName | None = None
    performed_on: PastOrTodayDate | None = None
    hospital_name: OptionalHospitalName = None
    surgeon_name: OptionalSurgeonName = None
    notes: ClinicalNotes = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        if "procedure_name" in self.model_fields_set and self.procedure_name is None:
            raise ValueError("Field 'procedure_name' cannot be null")
        return self


class SurgeryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    procedure_name: str
    performed_on: date | None
    hospital_name: str | None
    surgeon_name: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
