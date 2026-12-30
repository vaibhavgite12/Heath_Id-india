"""Patient consent grant, listing, and revocation business logic."""
from datetime import timedelta, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import utcnow
from app.models import (
    AuditLog,
    DoctorProfile,
    MedicalReport,
    PatientConsent,
    PatientProfile,
    ReportAccessGrant,
    User,
)
from app.repositories import doctor_repository as doc_repo
from app.schemas.consent import DoctorBriefOut, PatientConsentCreate, PatientConsentOut


def serialize_consent(
    db: Session,
    consent: PatientConsent,
    *,
    doctor: DoctorProfile | None = None,
) -> PatientConsentOut:
    doc = doctor or doc_repo.get_doctor_by_id(db, consent.doctor_id)
    granted_report_ids = doc_repo.list_consent_report_ids(db, consent.id)
    return PatientConsentOut(
        id=consent.id,
        patient_id=consent.patient_id,
        doctor_id=consent.doctor_id,
        status=consent.status,
        purpose=consent.purpose,
        can_view_history=bool(consent.can_view_history),
        can_view_all_reports=bool(consent.can_view_all_reports),
        can_view_prescriptions=bool(consent.can_view_prescriptions),
        granted_report_ids=granted_report_ids,
        granted_at=consent.granted_at,
        expires_at=consent.expires_at,
        revoked_at=consent.revoked_at,
        doctor=DoctorBriefOut.model_validate(doc) if doc is not None else None,
        created_at=consent.created_at,
        updated_at=consent.updated_at,
    )


def grant_patient_consent(
    db: Session,
    user: User,
    patient: PatientProfile,
    payload: PatientConsentCreate,
    *,
    ip_address: str | None = None,
) -> PatientConsentOut:
    doctor = doc_repo.get_doctor_by_id(db, payload.doctor_id)
    if doctor is None or doctor.user.deleted_at is not None or doctor.user.status != "active":
        raise NotFoundError("Verified doctor not found")
    if doctor.verification_status != "verified":
        raise BadRequestError("Consent can only be granted to a verified doctor")

    now = utcnow()
    if payload.expires_at is not None:
        expires_at = (
            payload.expires_at.astimezone(timezone.utc).replace(tzinfo=None)
            if payload.expires_at.tzinfo is not None
            else payload.expires_at
        )
        if expires_at <= now:
            raise BadRequestError("expires_at must be in the future")
    else:
        days = payload.expires_in_days or 30
        expires_at = now + timedelta(days=days)

    # Check if an active consent already exists for this (patient, doctor) pair.
    existing = doc_repo.get_active_consent_for_pair(db, patient.id, doctor.id)
    if existing is not None:
        if existing.expires_at is not None and existing.expires_at <= now:
            existing.status = "expired"
            db.flush()
        else:
            raise ConflictError("An active consent already exists for this doctor")

    # Validate any specific report_ids belong to this patient before inserting.
    unique_report_ids = list(dict.fromkeys(payload.report_ids))
    for rid in unique_report_ids:
        report = db.get(MedicalReport, rid)
        if report is None or report.patient_id != patient.id or report.deleted_at is not None:
            raise NotFoundError(f"Medical report '{rid}' not found for this patient")

    consent = PatientConsent(
        patient_id=patient.id,
        doctor_id=doctor.id,
        status="active",
        purpose=payload.purpose,
        can_view_history=payload.can_view_history,
        can_view_all_reports=payload.can_view_all_reports,
        can_view_prescriptions=payload.can_view_prescriptions,
        granted_at=now,
        expires_at=expires_at,
    )
    db.add(consent)
    db.flush()

    for rid in unique_report_ids:
        db.add(ReportAccessGrant(consent_id=consent.id, report_id=rid, patient_id=patient.id))

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="patient_consent.granted",
            entity_type="patient_consent",
            entity_id=consent.id,
            details={
                "doctor_id": doctor.id,
                "can_view_history": consent.can_view_history,
                "can_view_all_reports": consent.can_view_all_reports,
                "can_view_prescriptions": consent.can_view_prescriptions,
                "granted_report_count": len(unique_report_ids),
            },
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(consent)
    return serialize_consent(db, consent, doctor=doctor)


def list_patient_consents(db: Session, patient: PatientProfile) -> list[PatientConsentOut]:
    consents = doc_repo.list_patient_consents(db, patient.id)
    return [serialize_consent(db, c) for c in consents]


def get_patient_consent(db: Session, patient: PatientProfile, consent_id: str) -> PatientConsentOut:
    consent = doc_repo.get_patient_consent(db, consent_id, patient.id)
    if consent is None:
        raise NotFoundError("Patient consent not found")
    return serialize_consent(db, consent)


def revoke_patient_consent(
    db: Session,
    user: User,
    patient: PatientProfile,
    consent_id: str,
    *,
    ip_address: str | None = None,
) -> PatientConsentOut:
    consent = doc_repo.get_patient_consent(db, consent_id, patient.id)
    if consent is None:
        raise NotFoundError("Patient consent not found")
    if consent.status in ("revoked", "denied", "expired"):
        raise ConflictError(f"Cannot revoke consent with status '{consent.status}'")

    now = utcnow()
    consent.status = "revoked"
    consent.revoked_at = now
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="patient_consent.revoked",
            entity_type="patient_consent",
            entity_id=consent.id,
            details={"doctor_id": consent.doctor_id},
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(consent)
    return serialize_consent(db, consent)
