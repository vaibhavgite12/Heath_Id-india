"""The one place that decides whether a doctor may see patient data, and logs the answer."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models import (
    DoctorProfile,
    MedicalReport,
    PatientConsent,
    PatientProfile,
    ReportAccessGrant,
    ReportAccessLog,
    User,
)

FLAGS = {"history": "can_view_history", "report": "can_view_all_reports", "prescriptions": "can_view_prescriptions"}


def _find_active_consent(db: Session, *, actor_user_id: str, patient_id: str) -> PatientConsent | None:
    return db.scalar(
        select(PatientConsent)
        .join(DoctorProfile, DoctorProfile.id == PatientConsent.doctor_id)
        .join(User, User.id == DoctorProfile.user_id)
        .where(
            User.id == actor_user_id,
            User.status == "active",
            User.deleted_at.is_(None),
            DoctorProfile.verification_status == "verified",
            DoctorProfile.deleted_at.is_(None),
            PatientConsent.patient_id == patient_id,
            PatientConsent.status == "active",
            PatientConsent.expires_at > func.utc_timestamp(6),
        )
    )


def authorize_doctor_access(db: Session, *, actor_user_id: str, patient_id: str, resource: str,
                            report_id: str | None = None, action: str = "view", ip: str | None = None) -> bool:
    """Return True if allowed. Adds an access log row either way; the caller must commit."""
    if (resource == "report") != (report_id is not None):
        raise ValueError("report_id is required for, and only for, report access")
    if report_id is not None:
        report = db.get(MedicalReport, report_id)
        if report is None or report.patient_id != patient_id or report.deleted_at is not None:
            raise LookupError("Report not found for this patient")

    consent = _find_active_consent(db, actor_user_id=actor_user_id, patient_id=patient_id)
    allowed = consent is not None and bool(getattr(consent, FLAGS[resource]))
    if consent is not None and not allowed and report_id is not None:
        allowed = db.get(ReportAccessGrant, (consent.id, report_id)) is not None

    db.add(ReportAccessLog(patient_id=patient_id, report_id=report_id, actor_user_id=actor_user_id,
                           consent_id=consent.id if consent else None, resource=resource, action=action,
                           allowed=allowed, ip_address=ip))
    return allowed


def _ensure_active_patient(db: Session, patient_id: str) -> PatientProfile:
    patient = db.scalar(
        select(PatientProfile).where(
            PatientProfile.id == patient_id,
            PatientProfile.deleted_at.is_(None),
        )
    )
    if patient is None:
        raise NotFoundError("Patient not found")
    return patient


def require_doctor_patient_access(
    db: Session,
    *,
    actor_user_id: str,
    patient_id: str,
    resource: str,
    report_id: str | None = None,
    action: str = "view",
    ip: str | None = None,
) -> PatientProfile:
    """Enforce verified-doctor + active-consent authorization and commit the ReportAccessLog."""
    patient = _ensure_active_patient(db, patient_id)
    try:
        allowed = authorize_doctor_access(
            db,
            actor_user_id=actor_user_id,
            patient_id=patient_id,
            resource=resource,
            report_id=report_id,
            action=action,
            ip=ip,
        )
    except LookupError as exc:
        raise NotFoundError(str(exc)) from None
    db.commit()
    if not allowed:
        raise AuthorizationError("Active patient consent covering this resource is required")
    return patient


def authorize_doctor_reports_list(
    db: Session,
    *,
    actor_user_id: str,
    patient_id: str,
    ip: str | None = None,
) -> list[str] | None:
    """
    Authorize listing a patient's reports under active consent.
    Returns None when all reports are permitted, or a list of specifically granted report_ids.
    Commits a ReportAccessLog entry for both allowed and denied attempts.
    """
    _ensure_active_patient(db, patient_id)
    consent = _find_active_consent(db, actor_user_id=actor_user_id, patient_id=patient_id)
    granted_ids: list[str] | None = None
    allowed = False

    if consent is not None:
        if consent.can_view_all_reports:
            allowed = True
            granted_ids = None
        else:
            granted_ids = list(
                db.scalars(
                    select(ReportAccessGrant.report_id).where(
                        ReportAccessGrant.consent_id == consent.id,
                        ReportAccessGrant.patient_id == patient_id,
                    )
                ).all()
            )
            allowed = len(granted_ids) > 0

    db.add(
        ReportAccessLog(
            patient_id=patient_id,
            report_id=None,
            actor_user_id=actor_user_id,
            consent_id=consent.id if consent else None,
            resource="report",
            action="view",
            allowed=allowed,
            ip_address=ip,
        )
    )
    db.commit()
    if not allowed:
        raise AuthorizationError("Active patient consent covering medical reports is required")
    return granted_ids
