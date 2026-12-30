"""Patient profile Pydantic schemas."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, model_validator

from app.schemas.common import (
    BloodGroupLiteral,
    FullName,
    GenderLiteral,
    NormalizedPhone,
    OptionalAddress,
    ValidDOB,
)


class PatientProfileOut(BaseModel):
    id: str
    user_id: str
    medical_id: str
    email: str
    phone: str | None
    status: str
    full_name: str
    date_of_birth: date
    gender: GenderLiteral
    blood_group: BloodGroupLiteral
    address: str | None
    created_at: datetime
    updated_at: datetime


class PatientProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "Aarav K. Sharma",
                "phone": "+919876543211",
                "date_of_birth": "1996-05-14",
                "gender": "male",
                "blood_group": "O+",
                "address": "42 Indiranagar, Bengaluru",
            }
        }
    )

    full_name: FullName | None = None
    phone: NormalizedPhone | None = None
    date_of_birth: ValidDOB | None = None
    gender: GenderLiteral | None = None
    blood_group: BloodGroupLiteral | None = None
    address: OptionalAddress = None

    @model_validator(mode="after")
    def require_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one profile field to update")
        for non_nullable in ("full_name", "phone", "date_of_birth", "gender", "blood_group"):
            if non_nullable in self.model_fields_set and getattr(self, non_nullable) is None:
                raise ValueError(f"Field '{non_nullable}' cannot be null")
        return self
