"""Patient-scoped repository helpers for emergency contacts and clinical history."""
from typing import TypeVar

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Allergy,
    EmergencyContact,
    Hospitalization,
    MedicalCondition,
    MedicalHistory,
    PatientAllergy,
    Surgery,
    Vaccination,
)

ModelT = TypeVar("ModelT")


def list_patient_records(
    db: Session,
    model: type[ModelT],
    patient_id: str,
    *order_by,
    options: tuple = (),
) -> list[ModelT]:
    stmt = (
        select(model)
        .options(*options)
        .where(model.patient_id == patient_id, model.deleted_at.is_(None))
    )
    if order_by:
        stmt = stmt.order_by(*order_by)
    return list(db.scalars(stmt).all())


def get_patient_record(
    db: Session,
    model: type[ModelT],
    patient_id: str,
    record_id: str,
    *,
    options: tuple = (),
) -> ModelT | None:
    stmt = (
        select(model)
        .options(*options)
        .where(
            model.id == record_id,
            model.patient_id == patient_id,
            model.deleted_at.is_(None),
        )
    )
    return db.scalar(stmt)


def get_medical_condition(db: Session, condition_id: str) -> MedicalCondition | None:
    return db.get(MedicalCondition, condition_id)


def get_allergy_catalog(db: Session, allergy_id: str) -> Allergy | None:
    return db.get(Allergy, allergy_id)


def get_patient_allergy_by_pair(
    db: Session,
    patient_id: str,
    allergy_id: str,
) -> PatientAllergy | None:
    """Look up a patient_allergies row by (patient_id, allergy_id), including soft-deleted rows."""
    return db.scalar(
        select(PatientAllergy)
        .options(joinedload(PatientAllergy.allergy))
        .where(
            PatientAllergy.patient_id == patient_id,
            PatientAllergy.allergy_id == allergy_id,
        )
    )


def get_patient_allergy_by_identifier(
    db: Session,
    patient_id: str,
    identifier: str,
) -> PatientAllergy | None:
    """Look up an active patient_allergies row by either its record id or catalogue allergy_id."""
    return db.scalar(
        select(PatientAllergy)
        .options(joinedload(PatientAllergy.allergy))
        .where(
            PatientAllergy.patient_id == patient_id,
            PatientAllergy.deleted_at.is_(None),
            or_(PatientAllergy.id == identifier, PatientAllergy.allergy_id == identifier),
        )
    )


def list_patient_allergies(db: Session, patient_id: str) -> list[PatientAllergy]:
    return list_patient_records(
        db,
        PatientAllergy,
        patient_id,
        PatientAllergy.created_at.desc(),
        options=(joinedload(PatientAllergy.allergy),),
    )


def list_medical_history(db: Session, patient_id: str) -> list[MedicalHistory]:
    return list_patient_records(
        db,
        MedicalHistory,
        patient_id,
        MedicalHistory.onset_on.desc(),
        MedicalHistory.created_at.desc(),
        options=(joinedload(MedicalHistory.condition),),
    )


def get_medical_history(db: Session, patient_id: str, history_id: str) -> MedicalHistory | None:
    return get_patient_record(
        db,
        MedicalHistory,
        patient_id,
        history_id,
        options=(joinedload(MedicalHistory.condition),),
    )


def list_emergency_contacts(db: Session, patient_id: str) -> list[EmergencyContact]:
    return list_patient_records(
        db,
        EmergencyContact,
        patient_id,
        EmergencyContact.priority.asc(),
        EmergencyContact.created_at.asc(),
    )


def list_surgeries(db: Session, patient_id: str) -> list[Surgery]:
    return list_patient_records(
        db,
        Surgery,
        patient_id,
        Surgery.performed_on.desc(),
        Surgery.created_at.desc(),
    )


def list_hospitalizations(db: Session, patient_id: str) -> list[Hospitalization]:
    return list_patient_records(
        db,
        Hospitalization,
        patient_id,
        Hospitalization.admitted_on.desc(),
        Hospitalization.created_at.desc(),
    )


def list_vaccinations(db: Session, patient_id: str) -> list[Vaccination]:
    return list_patient_records(
        db,
        Vaccination,
        patient_id,
        Vaccination.administered_on.desc(),
        Vaccination.created_at.desc(),
    )
