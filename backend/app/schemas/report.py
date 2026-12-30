"""Medical report and report category Pydantic schemas."""
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator


class ReportCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None


class MedicalReportOut(BaseModel):
    """Patient-facing report metadata. Deliberately omits private storage paths and keys."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    category_id: str
    uploaded_by_user_id: str
    title: str
    description: str | None = None
    report_date: date | None
    uploaded_at: datetime
    original_filename: str
    mime_type: str
    file_size_bytes: int
    status: str
    category: ReportCategoryOut | None = None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _extract_description(cls, data: Any) -> Any:
        if hasattr(data, "file_metadata"):
            meta = data.file_metadata if isinstance(data.file_metadata, dict) else {}
            return {
                "id": data.id,
                "patient_id": data.patient_id,
                "category_id": data.category_id,
                "uploaded_by_user_id": data.uploaded_by_user_id,
                "title": data.title,
                "description": meta.get("description"),
                "report_date": data.report_date,
                "uploaded_at": data.uploaded_at,
                "original_filename": data.original_filename,
                "mime_type": data.mime_type,
                "file_size_bytes": data.file_size_bytes,
                "status": data.status,
                "category": data.category,
                "created_at": data.created_at,
                "updated_at": data.updated_at,
            }
        return data
