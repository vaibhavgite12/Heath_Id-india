"""Pydantic schemas for AI-powered medical report summaries."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.ai_provider import DEFAULT_DISCLAIMERS

SummaryLanguageLiteral = Literal["en", "mr"]


class AISummaryRequest(BaseModel):
    language: SummaryLanguageLiteral = "en"


class AIParameterItemOut(BaseModel):
    name: str
    value: str | None = None
    unit: str | None = None
    reference_range: str | None = None
    status: str = "unknown"


class AIReportSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    report_id: str
    patient_id: str
    status: str
    language: SummaryLanguageLiteral | str
    model_name: str
    model_version: str
    report_overview: str | None = None
    report_type: str | None = None
    important_parameters: list[AIParameterItemOut] = Field(default_factory=list)
    normal_values: list[str] = Field(default_factory=list)
    abnormal_values: list[str] = Field(default_factory=list)
    reference_ranges: list[str] = Field(default_factory=list)
    simple_explanation: str | None = None
    questions_for_doctor: list[str] = Field(default_factory=list)
    disclaimer: str
    review_status: str
    error_message: str | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_analysis(cls, analysis: Any, *, patient_id: str) -> "AIReportSummaryOut":
        structured = (
            analysis.structured_summary
            if isinstance(analysis.structured_summary, dict)
            else {}
        )
        lang = analysis.language if analysis.language in DEFAULT_DISCLAIMERS else "en"

        params: list[AIParameterItemOut] = []
        if getattr(analysis, "parameters", None):
            for p in analysis.parameters:
                params.append(
                    AIParameterItemOut(
                        name=p.name,
                        value=p.value_text
                        or (str(p.value_numeric) if p.value_numeric is not None else None),
                        unit=p.unit,
                        reference_range=p.reference_text,
                        status=p.abnormal_flag,
                    )
                )
        elif isinstance(structured.get("important_parameters"), list):
            for p in structured["important_parameters"]:
                if isinstance(p, dict) and p.get("name"):
                    params.append(AIParameterItemOut(**p))

        return cls(
            id=analysis.id,
            report_id=analysis.report_id,
            patient_id=patient_id,
            status=analysis.status,
            language=analysis.language,
            model_name=analysis.model_name,
            model_version=analysis.model_version,
            report_overview=structured.get("report_overview") or analysis.summary,
            report_type=structured.get("report_type"),
            important_parameters=params,
            normal_values=structured.get("normal_values") or [],
            abnormal_values=structured.get("abnormal_values") or [],
            reference_ranges=structured.get("reference_ranges") or [],
            simple_explanation=structured.get("simple_explanation") or analysis.explanation,
            questions_for_doctor=structured.get("questions_for_doctor") or [],
            disclaimer=structured.get("disclaimer") or DEFAULT_DISCLAIMERS[lang],
            review_status=analysis.review_status,
            error_message=analysis.error_message,
            completed_at=analysis.completed_at,
            created_at=analysis.created_at,
            updated_at=analysis.updated_at,
        )
