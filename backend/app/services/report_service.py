"""Business logic for report categories and patient medical report upload/management."""
from datetime import date, datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import BadRequestError, NotFoundError
from app.core.security import utcnow
from app.core.storage import (
    delete_private_file,
    generate_storage_key,
    get_existing_private_file,
    save_private_file,
    validate_uploaded_file,
)
from app.models import AuditLog, MedicalReport, PatientProfile, ReportAccessLog, ReportCategory, User
from app.repositories import report_repository as repo


def list_report_categories(db: Session) -> list[ReportCategory]:
    return repo.list_report_categories(db)


def _validate_title(title: str) -> str:
    cleaned = " ".join(title.strip().split())
    if len(cleaned) < 2 or len(cleaned) > 200:
        raise BadRequestError("Title must be between 2 and 200 characters")
    return cleaned


def _validate_report_date(report_date: date | None) -> date | None:
    if report_date is not None and report_date > datetime.now(timezone.utc).date():
        raise BadRequestError("report_date cannot be in the future")
    return report_date


def _validate_description(description: str | None) -> str | None:
    if description is None:
        return None
    cleaned = description.strip()
    if not cleaned:
        return None
    if len(cleaned) > 1000:
        raise BadRequestError("Description must be 1000 characters or fewer")
    return cleaned


def upload_patient_report(
    db: Session,
    user: User,
    profile: PatientProfile,
    *,
    category_id: str,
    title: str,
    description: str | None = None,
    report_date: date | None,
    filename: str | None,
    content_type: str | None,
    data: bytes,
    ip_address: str | None = None,
) -> MedicalReport:
    cleaned_title = _validate_title(title)
    cleaned_description = _validate_description(description)
    validated_date = _validate_report_date(report_date)

    category = repo.get_report_category_by_id(db, category_id.strip())
    if category is None:
        raise NotFoundError("Report category not found")

    validated = validate_uploaded_file(
        filename=filename,
        content_type=content_type,
        data=data,
    )

    settings = get_settings()
    storage_key = generate_storage_key(profile.id, validated.canonical_ext)
    save_private_file(validated.data, storage_key)

    try:
        record = MedicalReport(
            patient_id=profile.id,
            category_id=category.id,
            uploaded_by_user_id=user.id,
            title=cleaned_title,
            report_date=validated_date,
            storage_bucket=settings.storage_bucket,
            storage_key=storage_key,
            original_filename=validated.original_filename,
            mime_type=validated.mime_type,
            file_size_bytes=validated.file_size_bytes,
            sha256=validated.sha256,
            file_metadata={"description": cleaned_description} if cleaned_description else None,
            status="available",
        )
        db.add(record)
        db.flush()

        db.add(
            AuditLog(
                actor_user_id=user.id,
                action="medical_report.uploaded",
                entity_type="medical_report",
                entity_id=record.id,
                details={
                    "category_id": category.id,
                    "mime_type": record.mime_type,
                    "file_size_bytes": record.file_size_bytes,
                },
                ip_address=ip_address,
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        delete_private_file(storage_key)
        raise

    db.refresh(record)
    record.category = category
    return record


def list_patient_reports(db: Session, profile: PatientProfile) -> list[MedicalReport]:
    return repo.list_patient_reports(db, profile.id)


def get_patient_report(db: Session, profile: PatientProfile, report_id: str) -> MedicalReport:
    record = repo.get_patient_report(db, profile.id, report_id)
    if record is None:
        raise NotFoundError("Medical report not found")
    return record


def get_patient_report_download(
    db: Session,
    user: User,
    profile: PatientProfile,
    report_id: str,
    *,
    ip_address: str | None = None,
) -> tuple[MedicalReport, Path]:
    record = get_patient_report(db, profile, report_id)
    file_path = get_existing_private_file(record.storage_key)

    db.add(
        ReportAccessLog(
            patient_id=profile.id,
            report_id=record.id,
            actor_user_id=user.id,
            consent_id=None,
            resource="report",
            action="download",
            allowed=True,
            ip_address=ip_address,
        )
    )
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return record, file_path


def delete_patient_report(
    db: Session,
    user: User,
    profile: PatientProfile,
    report_id: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_patient_report(db, profile, report_id)
    record.deleted_at = utcnow()
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="medical_report.deleted",
            entity_type="medical_report",
            entity_id=record.id,
            ip_address=ip_address,
        )
    )
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
