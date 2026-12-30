"""Authentication and registration API routes."""
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user
from app.database.session import get_db
from app.models import User
from app.schemas.auth import (
    AuthMeResponse,
    ErrorResponse,
    LoginRequest,
    PatientProfileSummaryOut,
    PatientRegisterRequest,
    PatientRegisterResponse,
    RefreshTokenRequest,
    TokenResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=PatientRegisterResponse,
    summary="Register a new patient",
    description=(
        "Creates a new user account with the patient role and an associated patient profile "
        "inside a single database transaction, generating a unique medical ID."
    ),
    responses={
        409: {"model": ErrorResponse, "description": "Duplicate email or phone number"},
        422: {"description": "Validation error"},
    },
)
def register_patient(
    payload: PatientRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> PatientRegisterResponse:
    user, profile = auth_service.register_patient(
        db, payload, ip_address=get_client_ip(request)
    )
    return PatientRegisterResponse(
        user=auth_service.serialize_user(user),
        profile=PatientProfileSummaryOut.model_validate(profile),
    )


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=TokenResponse,
    summary="Authenticate user and issue JWT tokens",
    description="Verifies email and password using Argon2id and issues a signed JWT access token and refresh token.",
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials or locked/inactive account"},
    },
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user, access_token, refresh_token, expires_in = auth_service.authenticate_user(
        db,
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=get_client_ip(request),
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=auth_service.serialize_user(user),
    )


@router.post(
    "/refresh",
    status_code=status.HTTP_200_OK,
    response_model=TokenResponse,
    summary="Rotate refresh token and issue new JWT access token",
    description="Validates an active refresh token, revokes it, and issues a rotated refresh token and fresh JWT access token.",
    responses={
        401: {"model": ErrorResponse, "description": "Invalid, expired, or revoked refresh token"},
    },
)
def refresh_token(
    payload: RefreshTokenRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user, access_token, new_refresh_token, expires_in = auth_service.refresh_user_tokens(
        db,
        payload.refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=get_client_ip(request),
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=expires_in,
        user=auth_service.serialize_user(user),
    )


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=AuthMeResponse,
    summary="Get current authenticated user",
    description="Returns the authenticated user's account summary, role permissions, and patient profile if applicable.",
    responses={
        401: {"model": ErrorResponse, "description": "Missing, expired, or invalid JWT access token"},
    },
)
def get_me(current_user: User = Depends(get_current_user)) -> AuthMeResponse:
    permissions = sorted(p.code for p in current_user.role.permissions)
    profile = (
        PatientProfileSummaryOut.model_validate(current_user.patient_profile)
        if current_user.patient_profile is not None and current_user.patient_profile.deleted_at is None
        else None
    )
    return AuthMeResponse(
        user=auth_service.serialize_user(current_user),
        permissions=permissions,
        patient_profile=profile,
    )
