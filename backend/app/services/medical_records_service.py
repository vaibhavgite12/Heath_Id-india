"""Business logic for emergency contacts, medical history, allergies, surgeries, hospitalizations, and vaccinations."""
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import utcnow
from app.models import (
    AuditLog,
    EmergencyContact,
    Hospitalization,
    MedicalHistory,
    PatientAllergy,
    PatientProfile,
    Surgery,
    User,
    Vaccination,
)
from app.repositories import medical_records_repository as repo
from app.schemas.allergy import PatientAllergyCreate, PatientAllergyUpdate
from app.schemas.emergency_contact import EmergencyContactCreate, EmergencyContactUpdate
from app.schemas.hospitalization import HospitalizationCreate, HospitalizationUpdate
from app.schemas.medical_history import MedicalHistoryCreate, MedicalHistoryUpdate
from app.schemas.surgery import SurgeryCreate, SurgeryUpdate
from app.schemas.vaccination import VaccinationCreate, VaccinationUpdate


def _audit(
    db: Session,
    *,
    user: User,
    action: str,
    entity_type: str,
    entity_id: str,
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=ip_address,
        )
    )


def _commit_and_refresh(db: Session, obj: Any) -> Any:
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(obj)
    return obj


def _get_or_404(record: Any, label: str) -> Any:
    if record is None:
        raise NotFoundError(f"{label} not found")
    return record


def _apply_updates(record: Any, payload: Any, attrs: tuple[str, ...]) -> list[str]:
    fields = payload.model_fields_set
    updated = []
    for attr in attrs:
        if attr in fields:
            setattr(record, attr, getattr(payload, attr))
            updated.append(attr)
    return sorted(updated)


def _soft_delete_record(
    db: Session,
    *,
    user: User,
    record: Any,
    entity_type: str,
    action: str,
    ip_address: str | None = None,
) -> None:
    record.deleted_at = utcnow()
    _audit(db, user=user, action=action, entity_type=entity_type, entity_id=record.id, ip_address=ip_address)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise


def _check_date_order(start: date | None, end: date | None, message: str) -> None:
    if start is not None and end is not None and end < start:
        raise BadRequestError(message)


# ---------------------------------------------------------------------------
# Emergency Contacts
# ---------------------------------------------------------------------------

def create_emergency_contact(
    db: Session,
    user: User,
    profile: PatientProfile,
    payload: EmergencyContactCreate,
    *,
    ip_address: str | None = None,
) -> EmergencyContact:
    record = EmergencyContact(
        patient_id=profile.id,
        name=payload.name,
        relationship_to_patient=payload.relationship_to_patient,
        phone=payload.phone,
        priority=payload.priority,
    )
    db.add(record)
    db.flush()
    _audit(
        db,
        user=user,
        action="emergency_contact.created",
        entity_type="emergency_contact",
        entity_id=record.id,
        ip_address=ip_address,
    )
    return _commit_and_refresh(db, record)


def list_emergency_contacts(db: Session, profile: PatientProfile) -> list[EmergencyContact]:
    return repo.list_emergency_contacts(db, profile.id)


def get_emergency_contact(db: Session, profile: PatientProfile, contact_id: str) -> EmergencyContact:
    return _get_or_404(
        repo.get_patient_record(db, EmergencyContact, profile.id, contact_id),
        "Emergency contact",
    )


def update_emergency_contact(
    db: Session,
    user: User,
    profile: PatientProfile,
    contact_id: str,
    payload: EmergencyContactUpdate,
    *,
    ip_address: str | None = None,
) -> EmergencyContact:
    record = get_emergency_contact(db, profile, contact_id)
    updated = _apply_updates(record, payload, ("name", "relationship_to_patient", "phone", "priority"))
    _audit(
        db,
        user=user,
        action="emergency_contact.updated",
        entity_type="emergency_contact",
        entity_id=record.id,
        ip_address=ip_address,
        details={"updated_fields": updated},
    )
    return _commit_and_refresh(db, record)


def delete_emergency_contact(
    db: Session,
    user: User,
    profile: PatientProfile,
    contact_id: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_emergency_contact(db, profile, contact_id)
    _soft_delete_record(
        db,
        user=user,
        record=record,
        entity_type="emergency_contact",
        action="emergency_contact.deleted",
        ip_address=ip_address,
    )


# ---------------------------------------------------------------------------
# Medical History
# ---------------------------------------------------------------------------

def create_medical_history(
    db: Session,
    user: User,
    profile: PatientProfile,
    payload: MedicalHistoryCreate,
    *,
    ip_address: str | None = None,
) -> MedicalHistory:
    condition = None
    if payload.condition_id is not None:
        condition = _get_or_404(
            repo.get_medical_condition(db, payload.condition_id),
            "Medical condition",
        )
    record = MedicalHistory(
        patient_id=profile.id,
        condition_id=payload.condition_id,
        recorded_by_user_id=user.id,
        entry_type=payload.entry_type,
        status=payload.status,
        onset_on=payload.onset_on,
        resolved_on=payload.resolved_on,
        notes=payload.notes,
    )
    db.add(record)
    db.flush()
    _audit(
        db,
        user=user,
        action="medical_history.created",
        entity_type="medical_history",
        entity_id=record.id,
        ip_address=ip_address,
        details={"entry_type": record.entry_type, "condition_id": record.condition_id},
    )
    _commit_and_refresh(db, record)
    if condition is not None:
        record.condition = condition
    return record


def list_medical_history(db: Session, profile: PatientProfile) -> list[MedicalHistory]:
    return repo.list_medical_history(db, profile.id)


def get_medical_history(db: Session, profile: PatientProfile, history_id: str) -> MedicalHistory:
    return _get_or_404(repo.get_medical_history(db, profile.id, history_id), "Medical history record")


def update_medical_history(
    db: Session,
    user: User,
    profile: PatientProfile,
    history_id: str,
    payload: MedicalHistoryUpdate,
    *,
    ip_address: str | None = None,
) -> MedicalHistory:
    record = get_medical_history(db, profile, history_id)
    fields = payload.model_fields_set

    if "condition_id" in fields and payload.condition_id is not None:
        _get_or_404(repo.get_medical_condition(db, payload.condition_id), "Medical condition")

    next_onset = payload.onset_on if "onset_on" in fields else record.onset_on
    next_resolved = payload.resolved_on if "resolved_on" in fields else record.resolved_on
    _check_date_order(next_onset, next_resolved, "resolved_on cannot be earlier than onset_on")

    updated = _apply_updates(
        record, payload, ("condition_id", "entry_type", "status", "onset_on", "resolved_on", "notes")
    )
    _audit(
        db,
        user=user,
        action="medical_history.updated",
        entity_type="medical_history",
        entity_id=record.id,
        ip_address=ip_address,
        details={"updated_fields": updated},
    )
    _commit_and_refresh(db, record)
    return get_medical_history(db, profile, record.id)


def delete_medical_history(
    db: Session,
    user: User,
    profile: PatientProfile,
    history_id: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_medical_history(db, profile, history_id)
    _soft_delete_record(
        db,
        user=user,
        record=record,
        entity_type="medical_history",
        action="medical_history.deleted",
        ip_address=ip_address,
    )


# ---------------------------------------------------------------------------
# Patient Allergies
# ---------------------------------------------------------------------------

def create_patient_allergy(
    db: Session,
    user: User,
    profile: PatientProfile,
    payload: PatientAllergyCreate,
    *,
    ip_address: str | None = None,
) -> PatientAllergy:
    catalog = _get_or_404(repo.get_allergy_catalog(db, payload.allergy_id), "Allergy")
    existing = repo.get_patient_allergy_by_pair(db, profile.id, payload.allergy_id)

    if existing is not None and existing.deleted_at is None:
        raise ConflictError("This allergy is already associated with the patient")

    if existing is not None:
        existing.deleted_at = None
        existing.severity = payload.severity
        existing.reaction = payload.reaction
        existing.noted_on = payload.noted_on
        record = existing
        action = "patient_allergy.restored"
    else:
        record = PatientAllergy(
            patient_id=profile.id,
            allergy_id=payload.allergy_id,
            severity=payload.severity,
            reaction=payload.reaction,
            noted_on=payload.noted_on,
        )
        db.add(record)
        db.flush()
        action = "patient_allergy.created"

    _audit(
        db,
        user=user,
        action=action,
        entity_type="patient_allergy",
        entity_id=record.id,
        ip_address=ip_address,
        details={"allergy_id": record.allergy_id, "severity": record.severity},
    )
    _commit_and_refresh(db, record)
    record.allergy = catalog
    return record


def list_patient_allergies(db: Session, profile: PatientProfile) -> list[PatientAllergy]:
    return repo.list_patient_allergies(db, profile.id)


def get_patient_allergy(db: Session, profile: PatientProfile, allergy_identifier: str) -> PatientAllergy:
    return _get_or_404(
        repo.get_patient_allergy_by_identifier(db, profile.id, allergy_identifier),
        "Patient allergy",
    )


def update_patient_allergy(
    db: Session,
    user: User,
    profile: PatientProfile,
    allergy_identifier: str,
    payload: PatientAllergyUpdate,
    *,
    ip_address: str | None = None,
) -> PatientAllergy:
    record = get_patient_allergy(db, profile, allergy_identifier)
    updated = _apply_updates(record, payload, ("severity", "reaction", "noted_on"))
    _audit(
        db,
        user=user,
        action="patient_allergy.updated",
        entity_type="patient_allergy",
        entity_id=record.id,
        ip_address=ip_address,
        details={"updated_fields": updated},
    )
    _commit_and_refresh(db, record)
    return get_patient_allergy(db, profile, record.id)


def delete_patient_allergy(
    db: Session,
    user: User,
    profile: PatientProfile,
    allergy_identifier: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_patient_allergy(db, profile, allergy_identifier)
    _soft_delete_record(
        db,
        user=user,
        record=record,
        entity_type="patient_allergy",
        action="patient_allergy.deleted",
        ip_address=ip_address,
    )


# ---------------------------------------------------------------------------
# Surgeries
# ---------------------------------------------------------------------------

def create_surgery(
    db: Session,
    user: User,
    profile: PatientProfile,
    payload: SurgeryCreate,
    *,
    ip_address: str | None = None,
) -> Surgery:
    record = Surgery(
        patient_id=profile.id,
        procedure_name=payload.procedure_name,
        performed_on=payload.performed_on,
        hospital_name=payload.hospital_name,
        surgeon_name=payload.surgeon_name,
        notes=payload.notes,
    )
    db.add(record)
    db.flush()
    _audit(
        db,
        user=user,
        action="surgery.created",
        entity_type="surgery",
        entity_id=record.id,
        ip_address=ip_address,
    )
    return _commit_and_refresh(db, record)


def list_surgeries(db: Session, profile: PatientProfile) -> list[Surgery]:
    return repo.list_surgeries(db, profile.id)


def get_surgery(db: Session, profile: PatientProfile, surgery_id: str) -> Surgery:
    return _get_or_404(repo.get_patient_record(db, Surgery, profile.id, surgery_id), "Surgery")


def update_surgery(
    db: Session,
    user: User,
    profile: PatientProfile,
    surgery_id: str,
    payload: SurgeryUpdate,
    *,
    ip_address: str | None = None,
) -> Surgery:
    record = get_surgery(db, profile, surgery_id)
    updated = _apply_updates(
        record, payload, ("procedure_name", "performed_on", "hospital_name", "surgeon_name", "notes")
    )
    _audit(
        db,
        user=user,
        action="surgery.updated",
        entity_type="surgery",
        entity_id=record.id,
        ip_address=ip_address,
        details={"updated_fields": updated},
    )
    return _commit_and_refresh(db, record)


def delete_surgery(
    db: Session,
    user: User,
    profile: PatientProfile,
    surgery_id: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_surgery(db, profile, surgery_id)
    _soft_delete_record(
        db,
        user=user,
        record=record,
        entity_type="surgery",
        action="surgery.deleted",
        ip_address=ip_address,
    )


# ---------------------------------------------------------------------------
# Hospitalizations
# ---------------------------------------------------------------------------

def create_hospitalization(
    db: Session,
    user: User,
    profile: PatientProfile,
    payload: HospitalizationCreate,
    *,
    ip_address: str | None = None,
) -> Hospitalization:
    record = Hospitalization(
        patient_id=profile.id,
        hospital_name=payload.hospital_name,
        reason=payload.reason,
        admitted_on=payload.admitted_on,
        discharged_on=payload.discharged_on,
        notes=payload.notes,
    )
    db.add(record)
    db.flush()
    _audit(
        db,
        user=user,
        action="hospitalization.created",
        entity_type="hospitalization",
        entity_id=record.id,
        ip_address=ip_address,
    )
    return _commit_and_refresh(db, record)


def list_hospitalizations(db: Session, profile: PatientProfile) -> list[Hospitalization]:
    return repo.list_hospitalizations(db, profile.id)


def get_hospitalization(db: Session, profile: PatientProfile, hospitalization_id: str) -> Hospitalization:
    return _get_or_404(
        repo.get_patient_record(db, Hospitalization, profile.id, hospitalization_id),
        "Hospitalization",
    )


def update_hospitalization(
    db: Session,
    user: User,
    profile: PatientProfile,
    hospitalization_id: str,
    payload: HospitalizationUpdate,
    *,
    ip_address: str | None = None,
) -> Hospitalization:
    record = get_hospitalization(db, profile, hospitalization_id)
    fields = payload.model_fields_set
    next_admitted = payload.admitted_on if "admitted_on" in fields else record.admitted_on
    next_discharged = payload.discharged_on if "discharged_on" in fields else record.discharged_on
    _check_date_order(next_admitted, next_discharged, "discharged_on cannot be earlier than admitted_on")

    updated = _apply_updates(
        record, payload, ("hospital_name", "reason", "admitted_on", "discharged_on", "notes")
    )
    _audit(
        db,
        user=user,
        action="hospitalization.updated",
        entity_type="hospitalization",
        entity_id=record.id,
        ip_address=ip_address,
        details={"updated_fields": updated},
    )
    return _commit_and_refresh(db, record)


def delete_hospitalization(
    db: Session,
    user: User,
    profile: PatientProfile,
    hospitalization_id: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_hospitalization(db, profile, hospitalization_id)
    _soft_delete_record(
        db,
        user=user,
        record=record,
        entity_type="hospitalization",
        action="hospitalization.deleted",
        ip_address=ip_address,
    )


# ---------------------------------------------------------------------------
# Vaccinations
# ---------------------------------------------------------------------------

def create_vaccination(
    db: Session,
    user: User,
    profile: PatientProfile,
    payload: VaccinationCreate,
    *,
    ip_address: str | None = None,
) -> Vaccination:
    record = Vaccination(
        patient_id=profile.id,
        vaccine_name=payload.vaccine_name,
        dose_number=payload.dose_number,
        administered_on=payload.administered_on,
        next_due_on=payload.next_due_on,
        provider=payload.provider,
    )
    db.add(record)
    db.flush()
    _audit(
        db,
        user=user,
        action="vaccination.created",
        entity_type="vaccination",
        entity_id=record.id,
        ip_address=ip_address,
    )
    return _commit_and_refresh(db, record)


def list_vaccinations(db: Session, profile: PatientProfile) -> list[Vaccination]:
    return repo.list_vaccinations(db, profile.id)


def get_vaccination(db: Session, profile: PatientProfile, vaccination_id: str) -> Vaccination:
    return _get_or_404(
        repo.get_patient_record(db, Vaccination, profile.id, vaccination_id),
        "Vaccination",
    )


def update_vaccination(
    db: Session,
    user: User,
    profile: PatientProfile,
    vaccination_id: str,
    payload: VaccinationUpdate,
    *,
    ip_address: str | None = None,
) -> Vaccination:
    record = get_vaccination(db, profile, vaccination_id)
    fields = payload.model_fields_set
    next_admin = payload.administered_on if "administered_on" in fields else record.administered_on
    next_due = payload.next_due_on if "next_due_on" in fields else record.next_due_on
    _check_date_order(next_admin, next_due, "next_due_on cannot be earlier than administered_on")

    updated = _apply_updates(
        record, payload, ("vaccine_name", "dose_number", "administered_on", "next_due_on", "provider")
    )
    _audit(
        db,
        user=user,
        action="vaccination.updated",
        entity_type="vaccination",
        entity_id=record.id,
        ip_address=ip_address,
        details={"updated_fields": updated},
    )
    return _commit_and_refresh(db, record)


def delete_vaccination(
    db: Session,
    user: User,
    profile: PatientProfile,
    vaccination_id: str,
    *,
    ip_address: str | None = None,
) -> None:
    record = get_vaccination(db, profile, vaccination_id)
    _soft_delete_record(
        db,
        user=user,
        record=record,
        entity_type="vaccination",
        action="vaccination.deleted",
        ip_address=ip_address,
    )
