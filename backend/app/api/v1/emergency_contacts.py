"""Patient emergency contacts API routes."""
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.emergency_contact import (
    EmergencyContactCreate,
    EmergencyContactOut,
    EmergencyContactUpdate,
)
from app.services import medical_records_service as service

router = APIRouter(prefix="/patients/me/emergency-contacts", tags=["Emergency Contacts"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EmergencyContactOut,
    summary="Add an emergency contact",
    description="Adds an emergency contact for the authenticated patient with encrypted phone storage.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        422: {"description": "Validation error"},
    },
)
def create_emergency_contact(
    payload: EmergencyContactCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> EmergencyContactOut:
    user, profile = patient_ctx
    record = service.create_emergency_contact(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return EmergencyContactOut.model_validate(record)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[EmergencyContactOut],
    summary="List emergency contacts",
    description="Lists active emergency contacts for the authenticated patient ordered by priority.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_emergency_contacts(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[EmergencyContactOut]:
    _, profile = patient_ctx
    return [EmergencyContactOut.model_validate(r) for r in service.list_emergency_contacts(db, profile)]


@router.get(
    "/{contact_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmergencyContactOut,
    summary="Get an emergency contact",
    description="Retrieves a single emergency contact owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Emergency contact not found"},
    },
)
def get_emergency_contact(
    contact_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> EmergencyContactOut:
    _, profile = patient_ctx
    return EmergencyContactOut.model_validate(service.get_emergency_contact(db, profile, contact_id))


@router.put(
    "/{contact_id}",
    status_code=status.HTTP_200_OK,
    response_model=EmergencyContactOut,
    summary="Update an emergency contact",
    description="Updates an emergency contact owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Emergency contact not found"},
        422: {"description": "Validation error"},
    },
)
def update_emergency_contact(
    contact_id: str,
    payload: EmergencyContactUpdate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> EmergencyContactOut:
    user, profile = patient_ctx
    record = service.update_emergency_contact(
        db, user, profile, contact_id, payload, ip_address=get_client_ip(request)
    )
    return EmergencyContactOut.model_validate(record)


@router.delete(
    "/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an emergency contact",
    description="Soft-deletes an emergency contact owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Emergency contact not found"},
    },
)
def delete_emergency_contact(
    contact_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    service.delete_emergency_contact(
        db, user, profile, contact_id, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
