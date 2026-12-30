"""Database queries for doctors, verifications, patient consents, and consented record access."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import (
    DoctorProfile,
    DoctorVerification,
    MedicalReport,
    MedicationSchedule,
    PatientConsent,
    PatientProfile,
    Prescription,
    ReportAccessGrant,
    User,
)


def get_doctor_by_user_id(db: Session, user_id: str) -> DoctorProfile | None:
    return db.scalar(
        select(DoctorProfile)
        .options(joinedload(DoctorProfile.user))
        .where(DoctorProfile.user_id == user_id, DoctorProfile.deleted_at.is_(None))
    )


def get_doctor_by_id(db: Session, doctor_id: str) -> DoctorProfile | None:
    return db.scalar(
        select(DoctorProfile)
        .options(joinedload(DoctorProfile.user))
        .where(DoctorProfile.id == doctor_id, DoctorProfile.deleted_at.is_(None))
    )


def get_doctor_by_registration(
    db: Session,
    medical_council: str,
    registration_number: str,
    *,
    exclude_doctor_id: str | None = None,
) -> DoctorProfile | None:
    stmt = select(DoctorProfile).where(
        DoctorProfile.medical_council == medical_council,
        DoctorProfile.registration_number == registration_number,
    )
    if exclude_doctor_id is not None:
        stmt = stmt.where(DoctorProfile.id != exclude_doctor_id)
    return db.scalar(stmt)


def list_doctor_verifications(db: Session, doctor_id: str) -> list[DoctorVerification]:
    return list(
        db.scalars(
            select(DoctorVerification)
            .where(DoctorVerification.doctor_id == doctor_id)
            .order_by(DoctorVerification.created_at.desc())
        ).all()
    )


def get_latest_submitted_verification(db: Session, doctor_id: str) -> DoctorVerification | None:
    return db.scalar(
        select(DoctorVerification)
        .where(
            DoctorVerification.doctor_id == doctor_id,
            DoctorVerification.status == "submitted",
        )
        .order_by(DoctorVerification.created_at.desc())
        .limit(1)
    )


def list_pending_doctors(db: Session) -> list[DoctorProfile]:
    return list(
        db.scalars(
            select(DoctorProfile)
            .options(joinedload(DoctorProfile.user))
            .where(
                DoctorProfile.verification_status == "pending",
                DoctorProfile.deleted_at.is_(None),
            )
            .order_by(DoctorProfile.created_at.asc())
        ).all()
    )


def list_verified_doctors(db: Session) -> list[DoctorProfile]:
    return list(
        db.scalars(
            select(DoctorProfile)
            .join(User, User.id == DoctorProfile.user_id)
            .where(
                DoctorProfile.verification_status == "verified",
                DoctorProfile.deleted_at.is_(None),
                User.status == "active",
                User.deleted_at.is_(None),
            )
            .order_by(DoctorProfile.full_name.asc())
        ).all()
    )


def get_active_consent_for_pair(
    db: Session,
    patient_id: str,
    doctor_id: str,
) -> PatientConsent | None:
    return db.scalar(
        select(PatientConsent).where(
            PatientConsent.patient_id == patient_id,
            PatientConsent.doctor_id == doctor_id,
            PatientConsent.status == "active",
        )
    )


def get_patient_consent(
    db: Session,
    consent_id: str,
    patient_id: str,
) -> PatientConsent | None:
    return db.scalar(
        select(PatientConsent).where(
            PatientConsent.id == consent_id,
            PatientConsent.patient_id == patient_id,
        )
    )


def list_patient_consents(db: Session, patient_id: str) -> list[PatientConsent]:
    return list(
        db.scalars(
            select(PatientConsent)
            .where(PatientConsent.patient_id == patient_id)
            .order_by(PatientConsent.created_at.desc())
        ).all()
    )


def list_consent_report_ids(db: Session, consent_id: str) -> list[str]:
    return list(
        db.scalars(
            select(ReportAccessGrant.report_id).where(ReportAccessGrant.consent_id == consent_id)
        ).all()
    )


def list_consented_patients_for_doctor(
    db: Session,
    doctor_id: str,
    now: datetime,
) -> list[tuple[PatientConsent, PatientProfile]]:
    rows = db.execute(
        select(PatientConsent, PatientProfile)
        .join(PatientProfile, PatientProfile.id == PatientConsent.patient_id)
        .where(
            PatientConsent.doctor_id == doctor_id,
            PatientConsent.status == "active",
            PatientConsent.expires_at > now,
            PatientProfile.deleted_at.is_(None),
        )
        .order_by(PatientConsent.granted_at.desc())
    ).all()
    return [(consent, patient) for consent, patient in rows]


def list_patient_reports(
    db: Session,
    patient_id: str,
    *,
    report_ids: list[str] | None = None,
) -> list[MedicalReport]:
    stmt = select(MedicalReport).where(
        MedicalReport.patient_id == patient_id,
        MedicalReport.deleted_at.is_(None),
    )
    if report_ids is not None:
        if not report_ids:
            return []
        stmt = stmt.where(MedicalReport.id.in_(report_ids))
    return list(db.scalars(stmt.order_by(MedicalReport.uploaded_at.desc())).all())


def get_patient_report(
    db: Session,
    patient_id: str,
    report_id: str,
) -> MedicalReport | None:
    return db.scalar(
        select(MedicalReport).where(
            MedicalReport.id == report_id,
            MedicalReport.patient_id == patient_id,
            MedicalReport.deleted_at.is_(None),
        )
    )


def list_patient_prescriptions(db: Session, patient_id: str) -> list[Prescription]:
    return list(
        db.scalars(
            select(Prescription)
            .options(selectinload(Prescription.items))
            .where(Prescription.patient_id == patient_id, Prescription.deleted_at.is_(None))
            .order_by(Prescription.issued_at.desc())
        ).all()
    )


def list_patient_medication_schedules(db: Session, patient_id: str) -> list[MedicationSchedule]:
    return list(
        db.scalars(
            select(MedicationSchedule)
            .where(
                MedicationSchedule.patient_id == patient_id,
                MedicationSchedule.deleted_at.is_(None),
            )
            .order_by(MedicationSchedule.start_date.desc())
        ).all()
    )
