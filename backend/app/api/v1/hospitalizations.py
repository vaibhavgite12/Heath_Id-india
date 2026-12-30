"""Patient hospitalizations API routes."""
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.hospitalization import (
    HospitalizationCreate,
    HospitalizationOut,
    HospitalizationUpdate,
)
from app.services import medical_records_service as service

router = APIRouter(prefix="/patients/me/hospitalizations", tags=["Hospitalizations"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=HospitalizationOut,
    summary="Add a hospitalization record",
    description=(
        "Creates a hospitalization record for the authenticated patient, validating admission and "
        "discharge dates and encrypting clinical notes."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        422: {"description": "Validation error"},
    },
)
def create_hospitalization(
    payload: HospitalizationCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> HospitalizationOut:
    user, profile = patient_ctx
    record = service.create_hospitalization(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return HospitalizationOut.model_validate(record)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[HospitalizationOut],
    summary="List hospitalization records",
    description="Lists active hospitalization records for the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_hospitalizations(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[HospitalizationOut]:
    _, profile = patient_ctx
    return [HospitalizationOut.model_validate(r) for r in service.list_hospitalizations(db, profile)]


@router.get(
    "/{hospitalization_id}",
    status_code=status.HTTP_200_OK,
    response_model=HospitalizationOut,
    summary="Get a hospitalization record",
    description="Retrieves a single hospitalization record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Hospitalization not found"},
    },
)
def get_hospitalization(
    hospitalization_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> HospitalizationOut:
    _, profile = patient_ctx
    return HospitalizationOut.model_validate(
        service.get_hospitalization(db, profile, hospitalization_id)
    )


@router.put(
    "/{hospitalization_id}",
    status_code=status.HTTP_200_OK,
    response_model=HospitalizationOut,
    summary="Update a hospitalization record",
    description="Updates a hospitalization record owned by the authenticated patient.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid date range"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Hospitalization not found"},
        422: {"description": "Validation error"},
    },
)
def update_hospitalization(
    hospitalization_id: str,
    payload: HospitalizationUpdate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> HospitalizationOut:
    user, profile = patient_ctx
    record = service.update_hospitalization(
        db, user, profile, hospitalization_id, payload, ip_address=get_client_ip(request)
    )
    return HospitalizationOut.model_validate(record)


@router.delete(
    "/{hospitalization_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a hospitalization record",
    description="Soft-deletes a hospitalization record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Hospitalization not found"},
    },
)
def delete_hospitalization(
    hospitalization_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    service.delete_hospitalization(
        db, user, profile, hospitalization_id, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
