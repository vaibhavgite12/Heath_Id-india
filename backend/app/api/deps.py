"""Reusable FastAPI authentication and authorization dependencies."""
from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import TokenError, decode_access_token
from app.database.session import get_db
from app.models import DoctorProfile, PatientProfile, User
from app.repositories import user_repository as repo
from app.services.doctor_service import get_own_doctor_profile
from app.services.patient_service import get_own_patient_profile

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="JWT Bearer access token returned by POST /api/v1/auth/login",
)


def get_client_ip(request: Request) -> str | None:
    return request.client.host[:45] if request.client and request.client.host else None


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AuthenticationError("Authentication credentials were not provided")

    try:
        payload = decode_access_token(credentials.credentials)
    except TokenError as exc:
        raise AuthenticationError(str(exc)) from None

    user = repo.get_user_by_id(db, str(payload["sub"]))
    if user is None:
        raise AuthenticationError("Authenticated user no longer exists")
    if user.status != "active":
        raise AuthenticationError("User account is not active")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.name not in allowed_roles:
            raise AuthorizationError("You do not have permission to access this resource")
        return current_user

    return _checker


def get_current_patient(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
) -> tuple[User, PatientProfile]:
    profile = get_own_patient_profile(db, current_user)
    return current_user, profile


def get_current_doctor(
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
) -> tuple[User, DoctorProfile]:
    profile = get_own_doctor_profile(db, current_user)
    return current_user, profile


def get_current_verified_doctor(
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_doctor),
) -> tuple[User, DoctorProfile]:
    user, profile = doctor_ctx
    if profile.verification_status != "verified":
        raise AuthorizationError(
            "Doctor verification must be approved before accessing patient records"
        )
    return user, profile


def get_current_admin(
    current_user: User = Depends(require_roles("admin")),
) -> User:
    return current_user
