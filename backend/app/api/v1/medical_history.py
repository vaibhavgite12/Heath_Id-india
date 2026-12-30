"""Patient medical history API routes."""
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.medical_history import (
    MedicalHistoryCreate,
    MedicalHistoryOut,
    MedicalHistoryUpdate,
)
from app.services import medical_records_service as service

router = APIRouter(prefix="/patients/me/medical-history", tags=["Medical History"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=MedicalHistoryOut,
    summary="Add a medical history record",
    description=(
        "Creates a medical history entry for the authenticated patient, optionally linked to an "
        "existing medical_conditions catalogue entry, with encrypted clinical notes."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Referenced medical condition not found"},
        422: {"description": "Validation error"},
    },
)
def create_medical_history(
    payload: MedicalHistoryCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> MedicalHistoryOut:
    user, profile = patient_ctx
    record = service.create_medical_history(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return MedicalHistoryOut.model_validate(record)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[MedicalHistoryOut],
    summary="List medical history records",
    description="Lists active medical history records belonging to the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_medical_history(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[MedicalHistoryOut]:
    _, profile = patient_ctx
    return [MedicalHistoryOut.model_validate(r) for r in service.list_medical_history(db, profile)]


@router.get(
    "/{history_id}",
    status_code=status.HTTP_200_OK,
    response_model=MedicalHistoryOut,
    summary="Get a medical history record",
    description="Retrieves a single medical history record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Medical history record not found"},
    },
)
def get_medical_history(
    history_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> MedicalHistoryOut:
    _, profile = patient_ctx
    return MedicalHistoryOut.model_validate(service.get_medical_history(db, profile, history_id))


@router.put(
    "/{history_id}",
    status_code=status.HTTP_200_OK,
    response_model=MedicalHistoryOut,
    summary="Update a medical history record",
    description="Updates an existing medical history record owned by the authenticated patient.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid date range"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Record or referenced condition not found"},
        422: {"description": "Validation error"},
    },
)
def update_medical_history(
    history_id: str,
    payload: MedicalHistoryUpdate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> MedicalHistoryOut:
    user, profile = patient_ctx
    record = service.update_medical_history(
        db, user, profile, history_id, payload, ip_address=get_client_ip(request)
    )
    return MedicalHistoryOut.model_validate(record)


@router.delete(
    "/{history_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a medical history record",
    description="Soft-deletes a medical history record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Medical history record not found"},
    },
)
def delete_medical_history(
    history_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    service.delete_medical_history(
        db, user, profile, history_id, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
