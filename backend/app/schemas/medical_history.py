"""Medical history Pydantic schemas."""
from datetime import date, datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

HistoryEntryType = Literal["disease", "chronic_condition", "medical_note"]
HistoryStatus = Literal["active", "resolved", "unknown"]


def validate_past_or_today(value: date) -> date:
    today = datetime.now(timezone.utc).date()
    if value > today:
        raise ValueError("Date cannot be in the future")
    return value


def strip_notes(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > 5000:
        raise ValueError("Notes must be 5000 characters or fewer")
    return cleaned


PastOrTodayDate = Annotated[date, AfterValidator(validate_past_or_today)]
ClinicalNotes = Annotated[str | None, AfterValidator(strip_notes)]


class MedicalConditionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    icd10_code: str | None


class MedicalHistoryCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "condition_id": "11111111-1111-1111-1111-111111111111",
                "entry_type": "chronic_condition",
                "status": "active",
                "onset_on": "2022-03-10",
                "resolved_on": None,
                "notes": "Managed with daily low-dose medication and quarterly monitoring.",
            }
        }
    )

    condition_id: str | None = Field(default=None, min_length=36, max_length=36)
    entry_type: HistoryEntryType
    status: HistoryStatus = "unknown"
    onset_on: PastOrTodayDate | None = None
    resolved_on: PastOrTodayDate | None = None
    notes: ClinicalNotes = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.onset_on and self.resolved_on and self.resolved_on < self.onset_on:
            raise ValueError("resolved_on cannot be earlier than onset_on")
        return self


class MedicalHistoryUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "resolved",
                "resolved_on": "2025-11-01",
                "notes": "Follow-up confirmed full recovery.",
            }
        }
    )

    condition_id: str | None = Field(default=None, min_length=36, max_length=36)
    entry_type: HistoryEntryType | None = None
    status: HistoryStatus | None = None
    onset_on: PastOrTodayDate | None = None
    resolved_on: PastOrTodayDate | None = None
    notes: ClinicalNotes = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for attr in ("entry_type", "status"):
            if attr in self.model_fields_set and getattr(self, attr) is None:
                raise ValueError(f"Field '{attr}' cannot be null")
        if self.onset_on and self.resolved_on and self.resolved_on < self.onset_on:
            raise ValueError("resolved_on cannot be earlier than onset_on")
        return self


class MedicalHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    condition_id: str | None
    recorded_by_user_id: str
    entry_type: HistoryEntryType
    status: HistoryStatus
    onset_on: date | None
    resolved_on: date | None
    notes: str | None
    condition: MedicalConditionSummary | None = None
    created_at: datetime
    updated_at: datetime
