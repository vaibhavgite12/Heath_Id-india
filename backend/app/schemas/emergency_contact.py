"""Emergency contact Pydantic schemas."""
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, AliasChoices, BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import FullName, NormalizedPhone


def strip_relationship(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2 or len(cleaned) > 50:
        raise ValueError("Relationship must be between 2 and 50 characters")
    return cleaned


RelationshipText = Annotated[str, AfterValidator(strip_relationship)]


class EmergencyContactCreate(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "Meera Sharma",
                "relationship_to_patient": "Mother",
                "phone": "+919876543219",
                "priority": 1,
            }
        },
    )

    name: FullName
    relationship_to_patient: RelationshipText = Field(
        validation_alias=AliasChoices("relationship_to_patient", "relationship")
    )
    phone: NormalizedPhone
    priority: int = Field(default=1, ge=1, le=20)


class EmergencyContactUpdate(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "Meera K. Sharma",
                "phone": "+919876543220",
                "priority": 2,
            }
        },
    )

    name: FullName | None = None
    relationship_to_patient: RelationshipText | None = Field(
        default=None,
        validation_alias=AliasChoices("relationship_to_patient", "relationship"),
    )
    phone: NormalizedPhone | None = None
    priority: int | None = Field(default=None, ge=1, le=20)

    @model_validator(mode="after")
    def validate_non_empty_and_non_null(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for attr in ("name", "relationship_to_patient", "phone", "priority"):
            if attr in self.model_fields_set and getattr(self, attr) is None:
                raise ValueError(f"Field '{attr}' cannot be null")
        return self


class EmergencyContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    name: str
    relationship_to_patient: str
    phone: str
    priority: int
    created_at: datetime
    updated_at: datetime
