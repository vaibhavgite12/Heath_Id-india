"""Authorized doctor read-access services for consented patient records."""
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.core.storage import get_existing_private_file
from app.models import (
    DoctorProfile,
    MedicalHistory,
    MedicalReport,
    PatientAllergy,
    User,
)
from app.repositories import doctor_repository as doc_repo
from app.repositories import medical_records_repository as rec_repo
from app.schemas.doctor_access import (
    ConsentedPatientOut,
    DoctorMedicationScheduleOut,
    DoctorPatientMedicationsOut,
    DoctorPrescriptionOut,
)
from app.services.access import authorize_doctor_reports_list, require_doctor_patient_access


def list_consented_patients(db: Session, doctor: DoctorProfile) -> list[ConsentedPatientOut]:
    rows = doc_repo.list_consented_patients_for_doctor(db, doctor.id, utcnow())
    return [
        ConsentedPatientOut(
            patient_id=patient.id,
            medical_id=patient.medical_id,
            full_name=patient.full_name,
            date_of_birth=patient.date_of_birth,
            gender=patient.gender,
            blood_group=patient.blood_group,
            consent_id=consent.id,
            granted_at=consent.granted_at,
            expires_at=consent.expires_at,
            can_view_history=bool(consent.can_view_history),
            can_view_all_reports=bool(consent.can_view_all_reports),
            can_view_prescriptions=bool(consent.can_view_prescriptions),
        )
        for consent, patient in rows
    ]


def get_consented_medical_history(
    db: Session,
    doctor_user: User,
    patient_id: str,
    *,
    ip_address: str | None = None,
) -> list[MedicalHistory]:
    require_doctor_patient_access(
        db,
        actor_user_id=doctor_user.id,
        patient_id=patient_id,
        resource="history",
        action="view",
        ip=ip_address,
    )
    return rec_repo.list_medical_history(db, patient_id)


def get_consented_allergies(
    db: Session,
    doctor_user: User,
    patient_id: str,
    *,
    ip_address: str | None = None,
) -> list[PatientAllergy]:
    require_doctor_patient_access(
        db,
        actor_user_id=doctor_user.id,
        patient_id=patient_id,
        resource="history",
        action="view",
        ip=ip_address,
    )
    return rec_repo.list_patient_allergies(db, patient_id)


def get_consented_reports(
    db: Session,
    doctor_user: User,
    patient_id: str,
    *,
    ip_address: str | None = None,
) -> list[MedicalReport]:
    granted_ids = authorize_doctor_reports_list(
        db,
        actor_user_id=doctor_user.id,
        patient_id=patient_id,
        ip=ip_address,
    )
    return doc_repo.list_patient_reports(db, patient_id, report_ids=granted_ids)


def get_consented_single_report(
    db: Session,
    doctor_user: User,
    patient_id: str,
    report_id: str,
    *,
    ip_address: str | None = None,
) -> MedicalReport:
    require_doctor_patient_access(
        db,
        actor_user_id=doctor_user.id,
        patient_id=patient_id,
        resource="report",
        report_id=report_id,
        action="view",
        ip=ip_address,
    )
    return doc_repo.get_patient_report(db, patient_id, report_id)


def get_consented_report_download(
    db: Session,
    doctor_user: User,
    patient_id: str,
    report_id: str,
    *,
    ip_address: str | None = None,
) -> tuple[MedicalReport, Path]:
    require_doctor_patient_access(
        db,
        actor_user_id=doctor_user.id,
        patient_id=patient_id,
        resource="report",
        report_id=report_id,
        action="download",
        ip=ip_address,
    )
    report = doc_repo.get_patient_report(db, patient_id, report_id)
    file_path = get_existing_private_file(report.storage_key)
    return report, file_path


def get_consented_medications(
    db: Session,
    doctor_user: User,
    patient_id: str,
    *,
    ip_address: str | None = None,
) -> DoctorPatientMedicationsOut:
    require_doctor_patient_access(
        db,
        actor_user_id=doctor_user.id,
        patient_id=patient_id,
        resource="prescriptions",
        action="view",
        ip=ip_address,
    )
    prescriptions = doc_repo.list_patient_prescriptions(db, patient_id)
    schedules = doc_repo.list_patient_medication_schedules(db, patient_id)
    return DoctorPatientMedicationsOut(
        patient_id=patient_id,
        prescriptions=[DoctorPrescriptionOut.model_validate(p) for p in prescriptions],
        medication_schedules=[DoctorMedicationScheduleOut.model_validate(s) for s in schedules],
    )
