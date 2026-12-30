"""Database queries for users, roles, patient profiles, and refresh tokens."""
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import PatientProfile, RefreshToken, Role, User


def get_role_by_name(db: Session, name: str) -> Role | None:
    return db.scalar(select(Role).where(Role.name == name))


def get_user_by_id(db: Session, user_id: str, *, include_deleted: bool = False) -> User | None:
    stmt = (
        select(User)
        .options(
            joinedload(User.role).selectinload(Role.permissions),
            joinedload(User.patient_profile),
        )
        .where(User.id == user_id)
    )
    if not include_deleted:
        stmt = stmt.where(User.deleted_at.is_(None))
    return db.scalar(stmt)


def get_user_by_email(db: Session, email: str, *, include_deleted: bool = False) -> User | None:
    stmt = (
        select(User)
        .options(
            joinedload(User.role).selectinload(Role.permissions),
            joinedload(User.patient_profile),
        )
        .where(User.email == email)
    )
    if not include_deleted:
        stmt = stmt.where(User.deleted_at.is_(None))
    return db.scalar(stmt)


def get_user_by_phone(db: Session, phone: str, *, exclude_user_id: str | None = None) -> User | None:
    stmt = select(User).where(User.phone == phone)
    if exclude_user_id is not None:
        stmt = stmt.where(User.id != exclude_user_id)
    return db.scalar(stmt)


def get_patient_profile_by_user_id(db: Session, user_id: str) -> PatientProfile | None:
    return db.scalar(
        select(PatientProfile).where(
            PatientProfile.user_id == user_id,
            PatientProfile.deleted_at.is_(None),
        )
    )


def medical_id_exists(db: Session, medical_id: str) -> bool:
    return db.scalar(select(PatientProfile.id).where(PatientProfile.medical_id == medical_id)) is not None


def get_refresh_token_by_hash(db: Session, token_hash: bytes) -> RefreshToken | None:
    return db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))


def revoke_refresh_token_family(db: Session, family_id: str, revoked_at: datetime) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=revoked_at)
    )
