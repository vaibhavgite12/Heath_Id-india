"""Patient allergy Pydantic schemas."""
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.schemas.medical_history import PastOrTodayDate

AllergySeverity = Literal["mild", "moderate", "severe", "unknown"]
AllergyCategory = Literal["drug", "food", "environmental", "other"]


def strip_reaction(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        return None
    if len(cleaned) > 500:
        raise ValueError("Reaction must be 500 characters or fewer")
    return cleaned


ReactionText = Annotated[str | None, AfterValidator(strip_reaction)]


class AllergyCatalogSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category: AllergyCategory


class PatientAllergyCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "allergy_id": "22222222-2222-2222-2222-222222222222",
                "severity": "severe",
                "reaction": "Hives and airway swelling",
                "noted_on": "2020-07-15",
            }
        }
    )

    allergy_id: str = Field(min_length=36, max_length=36)
    severity: AllergySeverity = "unknown"
    reaction: ReactionText = None
    noted_on: PastOrTodayDate | None = None


class PatientAllergyUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "severity": "moderate",
                "reaction": "Localized skin rash",
                "noted_on": "2024-02-10",
            }
        }
    )

    severity: AllergySeverity | None = None
    reaction: ReactionText = None
    noted_on: PastOrTodayDate | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        if "severity" in self.model_fields_set and self.severity is None:
            raise ValueError("Field 'severity' cannot be null")
        return self


class PatientAllergyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    allergy_id: str
    severity: AllergySeverity
    reaction: str | None
    noted_on: date | None
    allergy: AllergyCatalogSummary
    created_at: datetime
    updated_at: datetime
