"""Vaccination Pydantic schemas."""
from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.schemas.medical_history import PastOrTodayDate
from app.schemas.surgery import strip_optional_text, strip_text

VaccineName = Annotated[str, AfterValidator(strip_text(2, 150, "Vaccine name"))]
OptionalProvider = Annotated[str | None, AfterValidator(strip_optional_text(200, "Provider"))]


class VaccinationCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "vaccine_name": "Hepatitis B",
                "dose_number": 2,
                "administered_on": "2024-06-01",
                "next_due_on": "2024-12-01",
                "provider": "Community Immunization Clinic",
            }
        }
    )

    vaccine_name: VaccineName
    dose_number: int | None = Field(default=None, ge=1, le=20)
    administered_on: PastOrTodayDate
    next_due_on: date | None = None
    provider: OptionalProvider = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.next_due_on is not None and self.next_due_on < self.administered_on:
            raise ValueError("next_due_on cannot be earlier than administered_on")
        return self


class VaccinationUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dose_number": 3,
                "next_due_on": "2025-06-01",
                "provider": "Metro Health Clinic",
            }
        }
    )

    vaccine_name: VaccineName | None = None
    dose_number: int | None = Field(default=None, ge=1, le=20)
    administered_on: PastOrTodayDate | None = None
    next_due_on: date | None = None
    provider: OptionalProvider = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for attr in ("vaccine_name", "administered_on"):
            if attr in self.model_fields_set and getattr(self, attr) is None:
                raise ValueError(f"Field '{attr}' cannot be null")
        if self.administered_on is not None and self.next_due_on is not None:
            if self.next_due_on < self.administered_on:
                raise ValueError("next_due_on cannot be earlier than administered_on")
        return self


class VaccinationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    vaccine_name: str
    dose_number: int | None
    administered_on: date
    next_due_on: date | None
    provider: str | None
    created_at: datetime
    updated_at: datetime
