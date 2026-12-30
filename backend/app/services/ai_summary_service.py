"""Business logic for AI-powered medical report summary generation and retrieval."""
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.core.security import utcnow
from app.core.storage import get_existing_private_file
from app.models import (
    AIAnalysis,
    AIAnalysisParameter,
    AuditLog,
    PatientProfile,
    ReportAccessLog,
    User,
)
from app.repositories import report_repository
from app.services.ai_provider import generate_report_summary
from app.services.report_processor import extract_report_content


def _to_decimal_or_none(value_str: str | None) -> Decimal | None:
    if not value_str:
        return None
    cleaned = value_str.strip().replace(",", "")
    try:
        dec = Decimal(cleaned)
    except InvalidOperation:
        return None
    if dec.is_nan() or dec.is_infinite():
        return None
    return dec


def generate_patient_report_summary(
    db: Session,
    user: User,
    profile: PatientProfile,
    report_id: str,
    *,
    language: str = "en",
    ip_address: str | None = None,
) -> AIAnalysis:
    report = report_repository.get_patient_report(db, profile.id, report_id)
    if report is None:
        raise NotFoundError("Medical report not found")

    file_path = get_existing_private_file(report.storage_key)
    content = extract_report_content(file_path, report.mime_type)

    settings = get_settings()
    now = utcnow()
    analysis = AIAnalysis(
        report_id=report.id,
        status="processing",
        language=language,
        model_name=(settings.ai_provider or "gemini").strip().lower(),
        model_version=(settings.ai_model or "gemini-3.5-flash-lite").strip(),
        started_at=now,
        ocr_text=content.extracted_text,
    )
    db.add(analysis)
    db.flush()

    try:
        result = generate_report_summary(
            content=content,
            language=language,
            report_title=report.title,
            category_name=report.category.name if report.category else None,
        )
    except AppError as exc:
        analysis.status = "failed"
        analysis.error_message = exc.message[:1000]
        analysis.completed_at = utcnow()
        db.commit()
        raise

    analysis.status = "completed"
    analysis.model_name = result.model_name
    analysis.model_version = result.model_version
    analysis.summary = result.report_overview
    analysis.explanation = result.simple_explanation
    analysis.completed_at = utcnow()
    analysis.structured_summary = {
        "report_overview": result.report_overview,
        "report_type": result.report_type,
        "normal_values": result.normal_values,
        "abnormal_values": result.abnormal_values,
        "reference_ranges": result.reference_ranges,
        "simple_explanation": result.simple_explanation,
        "questions_for_doctor": result.questions_for_doctor,
        "disclaimer": result.disclaimer,
        "extraction_method": content.extraction_method,
    }

    seen_names: set[str] = set()
    for p in result.important_parameters:
        key = p.name.strip().lower()
        if not key or key in seen_names:
            continue
        seen_names.add(key)
        db.add(
            AIAnalysisParameter(
                analysis_id=analysis.id,
                name=p.name,
                value_numeric=_to_decimal_or_none(p.value),
                value_text=p.value,
                unit=p.unit,
                reference_text=p.reference_range,
                abnormal_flag=p.status,
            )
        )

    db.add(
        ReportAccessLog(
            patient_id=profile.id,
            report_id=report.id,
            actor_user_id=user.id,
            consent_id=None,
            resource="report",
            action="analyze",
            allowed=True,
            ip_address=ip_address,
        )
    )
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="medical_report.ai_summarized",
            entity_type="ai_analysis",
            entity_id=analysis.id,
            details={"report_id": report.id, "language": language, "model": result.model_version},
            ip_address=ip_address,
        )
    )
    db.commit()
    return get_patient_report_summary_by_id(db, profile.id, analysis.id)


def get_patient_report_summary_by_id(
    db: Session,
    patient_id: str,
    analysis_id: str,
) -> AIAnalysis:
    analysis = db.scalar(
        select(AIAnalysis)
        .options(selectinload(AIAnalysis.parameters))
        .where(AIAnalysis.id == analysis_id)
    )
    if analysis is None:
        raise NotFoundError("AI summary not found")
    return analysis


def get_latest_patient_report_summary(
    db: Session,
    profile: PatientProfile,
    report_id: str,
    *,
    language: str | None = None,
) -> AIAnalysis:
    report = report_repository.get_patient_report(db, profile.id, report_id)
    if report is None:
        raise NotFoundError("Medical report not found")

    stmt = (
        select(AIAnalysis)
        .options(selectinload(AIAnalysis.parameters))
        .where(
            AIAnalysis.report_id == report.id,
            AIAnalysis.status == "completed",
        )
    )
    if language is not None:
        stmt = stmt.where(AIAnalysis.language == language)
    analysis = db.scalar(stmt.order_by(AIAnalysis.created_at.desc()).limit(1))
    if analysis is None:
        raise NotFoundError("No AI summary available for this report yet")
    return analysis
