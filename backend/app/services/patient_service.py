"""Patient profile retrieval and update business logic."""
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import AuditLog, PatientProfile, User
from app.repositories import user_repository as repo
from app.schemas.patient import PatientProfileOut, PatientProfileUpdateRequest


def serialize_patient_profile(user: User, profile: PatientProfile) -> PatientProfileOut:
    return PatientProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        medical_id=profile.medical_id,
        email=user.email,
        phone=user.phone,
        status=user.status,
        full_name=profile.full_name,
        date_of_birth=profile.date_of_birth,
        gender=profile.gender,
        blood_group=profile.blood_group,
        address=profile.address,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def get_own_patient_profile(db: Session, user: User) -> PatientProfile:
    profile = repo.get_patient_profile_by_user_id(db, user.id)
    if profile is None:
        raise NotFoundError("Patient profile not found")
    return profile


def update_own_patient_profile(
    db: Session,
    user: User,
    payload: PatientProfileUpdateRequest,
    *,
    ip_address: str | None = None,
) -> PatientProfile:
    profile = get_own_patient_profile(db, user)
    fields = payload.model_fields_set

    if "phone" in fields and payload.phone != user.phone:
        if repo.get_user_by_phone(db, payload.phone, exclude_user_id=user.id) is not None:
            raise ConflictError("An account with this phone number already exists")
        user.phone = payload.phone

    for attr in ("full_name", "date_of_birth", "gender", "blood_group", "address"):
        if attr in fields:
            setattr(profile, attr, getattr(payload, attr))

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="patient_profile.updated",
            entity_type="patient_profile",
            entity_id=profile.id,
            details={"updated_fields": sorted(fields)},
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return profile
