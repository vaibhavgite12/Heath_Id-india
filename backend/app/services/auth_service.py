"""Authentication, registration, and token lifecycle business logic."""
from datetime import timedelta
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_medical_id,
    new_token,
    utcnow,
    verify_password,
)
from app.models import AuditLog, PatientProfile, RefreshToken, SecurityEvent, User
from app.repositories import user_repository as repo
from app.schemas.auth import LoginRequest, PatientRegisterRequest, UserOut


def serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        phone=user.phone,
        role=user.role.name,
        status=user.status,
        email_verified_at=user.email_verified_at,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def _generate_unique_medical_id(db: Session) -> str:
    for _ in range(10):
        candidate = new_medical_id()
        if not repo.medical_id_exists(db, candidate):
            return candidate
    raise RuntimeError("Failed to generate a unique medical ID")


def register_patient(
    db: Session,
    payload: PatientRegisterRequest,
    *,
    ip_address: str | None = None,
) -> tuple[User, PatientProfile]:
    """Create User (patient role) and PatientProfile atomically."""
    if repo.get_user_by_email(db, payload.email, include_deleted=True) is not None:
        raise ConflictError("An account with this email already exists")

    if repo.get_user_by_phone(db, payload.phone) is not None:
        raise ConflictError("An account with this phone number already exists")

    patient_role = repo.get_role_by_name(db, "patient")
    if patient_role is None:
        raise RuntimeError("Patient role is missing from database reference data")

    try:
        user = User(
            role_id=patient_role.id,
            email=payload.email,
            phone=payload.phone,
            password_hash=hash_password(payload.password),
            status="active",
        )
        db.add(user)
        db.flush()

        profile = PatientProfile(
            user_id=user.id,
            medical_id=_generate_unique_medical_id(db),
            full_name=payload.full_name,
            date_of_birth=payload.date_of_birth,
            gender=payload.gender,
            blood_group=payload.blood_group,
            address=payload.address,
        )
        db.add(profile)
        db.flush()

        db.add(
            AuditLog(
                actor_user_id=user.id,
                action="patient.registered",
                entity_type="patient_profile",
                entity_id=profile.id,
                details={"role": "patient", "medical_id": profile.medical_id},
                ip_address=ip_address,
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        err_msg = str(exc.orig).lower() if exc.orig else ""
        if "uq_users_email" in err_msg or "email" in err_msg:
            raise ConflictError("An account with this email already exists") from None
        raise
    except Exception:
        db.rollback()
        raise

    db.refresh(user)
    db.refresh(profile)
    # Ensure role relationship is populated for serialization.
    user.role = patient_role
    return user, profile


def _issue_token_pair(
    db: Session,
    user: User,
    *,
    family_id: str | None = None,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[str, str, int]:
    settings = get_settings()
    access_token, expires_in = create_access_token(subject=user.id, role=user.role.name)
    raw_refresh, refresh_digest = new_token()
    refresh_row = RefreshToken(
        user_id=user.id,
        family_id=family_id or str(uuid.uuid4()),
        token_hash=refresh_digest,
        expires_at=utcnow() + timedelta(days=settings.refresh_token_expire_days),
        user_agent=user_agent[:255] if user_agent else None,
        ip_address=ip_address[:45] if ip_address else None,
    )
    db.add(refresh_row)
    return access_token, raw_refresh, expires_in


def authenticate_user(
    db: Session,
    payload: LoginRequest,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, str, str, int]:
    """Verify credentials, enforce lockout/status, and issue JWT + refresh token."""
    settings = get_settings()
    now = utcnow()
    user = repo.get_user_by_email(db, payload.email)

    if user is None:
        raise AuthenticationError("Invalid email or password")

    if user.status == "deactivated":
        raise AuthenticationError("Account is deactivated")

    if user.status == "pending":
        raise AuthenticationError("Account is pending activation")

    if user.status == "locked" or (user.locked_until is not None and user.locked_until > now):
        db.add(
            SecurityEvent(
                user_id=user.id,
                event_type="auth.login_blocked_locked",
                severity="warning",
                ip_address=ip_address,
            )
        )
        db.commit()
        raise AuthenticationError("Account is temporarily locked due to failed login attempts")

    if not verify_password(user.password_hash, payload.password):
        user.failed_login_count = (user.failed_login_count or 0) + 1
        severity = "info"
        if user.failed_login_count >= settings.max_failed_login_attempts:
            user.locked_until = now + timedelta(minutes=settings.login_lockout_minutes)
            severity = "warning"
        db.add(
            SecurityEvent(
                user_id=user.id,
                event_type="auth.login_failed",
                severity=severity,
                details={"failed_login_count": user.failed_login_count},
                ip_address=ip_address,
            )
        )
        db.commit()
        raise AuthenticationError("Invalid email or password")

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now

    access_token, raw_refresh, expires_in = _issue_token_pair(
        db, user, user_agent=user_agent, ip_address=ip_address
    )
    db.add(
        SecurityEvent(
            user_id=user.id,
            event_type="auth.login_success",
            severity="info",
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(user)
    return user, access_token, raw_refresh, expires_in


def refresh_user_tokens(
    db: Session,
    raw_refresh_token: str,
    *,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, str, str, int]:
    """Validate and rotate a refresh token, returning a fresh access/refresh token pair."""
    now = utcnow()
    token_row = repo.get_refresh_token_by_hash(db, hash_token(raw_refresh_token))
    if token_row is None:
        raise AuthenticationError("Invalid refresh token")

    if token_row.revoked_at is not None:
        # Refresh token reuse detected: revoke the entire family.
        repo.revoke_refresh_token_family(db, token_row.family_id, now)
        db.add(
            SecurityEvent(
                user_id=token_row.user_id,
                event_type="auth.refresh_reuse_detected",
                severity="critical",
                details={"family_id": token_row.family_id},
                ip_address=ip_address,
            )
        )
        db.commit()
        raise AuthenticationError("Refresh token has been revoked")

    if token_row.expires_at <= now:
        raise AuthenticationError("Refresh token has expired")

    user = repo.get_user_by_id(db, token_row.user_id)
    if user is None or user.status != "active":
        raise AuthenticationError("User account is unavailable")

    token_row.revoked_at = now
    access_token, new_refresh, expires_in = _issue_token_pair(
        db,
        user,
        family_id=token_row.family_id,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.commit()
    return user, access_token, new_refresh, expires_in
