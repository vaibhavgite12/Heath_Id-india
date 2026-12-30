"""Patient profile API routes."""
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.patient import PatientProfileOut, PatientProfileUpdateRequest
from app.services import patient_service

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=PatientProfileOut,
    summary="Get authenticated patient's profile",
    description="Returns the profile of the currently authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Authenticated user does not have the patient role"},
        404: {"model": ErrorResponse, "description": "Patient profile not found"},
    },
)
def get_my_profile(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
) -> PatientProfileOut:
    user, profile = patient_ctx
    return patient_service.serialize_patient_profile(user, profile)


@router.put(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=PatientProfileOut,
    summary="Update authenticated patient's profile",
    description="Updates allowed profile fields for the currently authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Authenticated user does not have the patient role"},
        404: {"model": ErrorResponse, "description": "Patient profile not found"},
        409: {"model": ErrorResponse, "description": "Phone number already in use"},
        422: {"description": "Validation error"},
    },
)
def update_my_profile(
    payload: PatientProfileUpdateRequest,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> PatientProfileOut:
    user, _ = patient_ctx
    updated = patient_service.update_own_patient_profile(
        db,
        user,
        payload,
        ip_address=get_client_ip(request),
    )
    return patient_service.serialize_patient_profile(user, updated)
