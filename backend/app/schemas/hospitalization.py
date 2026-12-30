"""Hospitalization Pydantic schemas."""
from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, model_validator

from app.schemas.medical_history import ClinicalNotes, PastOrTodayDate
from app.schemas.surgery import strip_text

HospitalName = Annotated[str, AfterValidator(strip_text(2, 200, "Hospital name"))]
HospitalReason = Annotated[str, AfterValidator(strip_text(2, 500, "Reason"))]


class HospitalizationCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "hospital_name": "Apollo General Hospital",
                "reason": "Community-acquired pneumonia requiring IV antibiotics",
                "admitted_on": "2023-01-18",
                "discharged_on": "2023-01-23",
                "notes": "Completed 5-day inpatient IV course; transitioned to oral antibiotics.",
            }
        }
    )

    hospital_name: HospitalName
    reason: HospitalReason
    admitted_on: PastOrTodayDate
    discharged_on: PastOrTodayDate | None = None
    notes: ClinicalNotes = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.discharged_on is not None and self.discharged_on < self.admitted_on:
            raise ValueError("discharged_on cannot be earlier than admitted_on")
        return self


class HospitalizationUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "discharged_on": "2023-01-24",
                "notes": "Discharged in stable condition with outpatient follow-up.",
            }
        }
    )

    hospital_name: HospitalName | None = None
    reason: HospitalReason | None = None
    admitted_on: PastOrTodayDate | None = None
    discharged_on: PastOrTodayDate | None = None
    notes: ClinicalNotes = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for attr in ("hospital_name", "reason", "admitted_on"):
            if attr in self.model_fields_set and getattr(self, attr) is None:
                raise ValueError(f"Field '{attr}' cannot be null")
        if self.admitted_on is not None and self.discharged_on is not None:
            if self.discharged_on < self.admitted_on:
                raise ValueError("discharged_on cannot be earlier than admitted_on")
        return self


class HospitalizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    hospital_name: str
    reason: str
    admitted_on: date
    discharged_on: date | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
