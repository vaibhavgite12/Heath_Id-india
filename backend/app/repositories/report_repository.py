"""Database queries for report categories and patient medical reports."""
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import MedicalReport, ReportCategory


def list_report_categories(db: Session) -> list[ReportCategory]:
    return list(db.scalars(select(ReportCategory).order_by(ReportCategory.name.asc())).all())


def get_report_category_by_id(db: Session, category_id: str) -> ReportCategory | None:
    return db.get(ReportCategory, category_id)


def list_patient_reports(db: Session, patient_id: str) -> list[MedicalReport]:
    return list(
        db.scalars(
            select(MedicalReport)
            .options(joinedload(MedicalReport.category))
            .where(
                MedicalReport.patient_id == patient_id,
                MedicalReport.deleted_at.is_(None),
            )
            .order_by(MedicalReport.uploaded_at.desc(), MedicalReport.created_at.desc())
        ).all()
    )


def get_patient_report(db: Session, patient_id: str, report_id: str) -> MedicalReport | None:
    return db.scalar(
        select(MedicalReport)
        .options(joinedload(MedicalReport.category))
        .where(
            MedicalReport.id == report_id,
            MedicalReport.patient_id == patient_id,
            MedicalReport.deleted_at.is_(None),
        )
    )
