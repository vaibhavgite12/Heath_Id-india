"""Patient reminder Pydantic schemas."""
from datetime import date, datetime, time
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.schemas.surgery import strip_optional_text, strip_text

ReminderCategoryLiteral = Literal[
    "medicine",
    "water",
    "walking",
    "running",
    "exercise",
    "sleep",
    "appointment",
    "medical_test",
    "custom",
]
ReminderCategoryOutLiteral = Literal[
    "medicine",
    "water",
    "walking",
    "running",
    "exercise",
    "sleep",
    "appointment",
    "refill",
    "medical_test",
    "custom",
]
RepeatTypeLiteral = Literal["none", "daily", "weekly"]
ReminderStatusLiteral = Literal["pending", "completed"]

ReminderTitleText = Annotated[str, AfterValidator(strip_text(2, 200, "Title"))]
ReminderDescriptionOpt = Annotated[str | None, AfterValidator(strip_optional_text(1000, "Description"))]
TimezoneText = Annotated[str, AfterValidator(strip_text(1, 64, "Timezone"))]


class ReminderCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Take Morning Blood Pressure Medicine",
                "description": "Amlodipine 5mg after breakfast with water.",
                "category": "medicine",
                "reminder_date": "2026-12-28",
                "reminder_time": "08:30:00",
                "repeat_type": "daily",
                "timezone": "UTC",
            }
        }
    )

    title: ReminderTitleText
    description: ReminderDescriptionOpt = None
    category: ReminderCategoryLiteral
    reminder_date: date
    reminder_time: time
    repeat_type: RepeatTypeLiteral = "none"
    timezone: TimezoneText = "UTC"


class ReminderUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Drink 1 Glass of Water",
                "category": "water",
                "reminder_time": "10:00:00",
                "repeat_type": "daily",
            }
        }
    )

    title: ReminderTitleText | None = None
    description: ReminderDescriptionOpt = None
    category: ReminderCategoryLiteral | None = None
    reminder_date: date | None = None
    reminder_time: time | None = None
    repeat_type: RepeatTypeLiteral | None = None
    status: ReminderStatusLiteral | None = None
    timezone: TimezoneText | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for attr in (
            "title",
            "category",
            "reminder_date",
            "reminder_time",
            "repeat_type",
            "status",
            "timezone",
        ):
            if attr in self.model_fields_set and getattr(self, attr) is None:
                raise ValueError(f"Field '{attr}' cannot be null")
        return self


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    title: str
    description: str | None
    category: ReminderCategoryOutLiteral
    reminder_date: date | None
    reminder_time: time | None
    repeat_type: str
    status: ReminderStatusLiteral
    completed_at: datetime | None
    timezone: str
    next_run_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _from_orm_model(cls, data: Any) -> Any:
        if hasattr(data, "reminder_type"):
            freq = data.frequency
            repeat_type = "none" if freq == "once" else freq
            return {
                "id": data.id,
                "patient_id": data.patient_id,
                "title": data.title,
                "description": data.description,
                "category": data.reminder_type,
                "reminder_date": data.reminder_date,
                "reminder_time": data.time_of_day,
                "repeat_type": repeat_type,
                "status": data.status,
                "completed_at": data.completed_at,
                "timezone": data.timezone,
                "next_run_at": data.next_run_at,
                "created_at": data.created_at,
                "updated_at": data.updated_at,
            }
        return data
