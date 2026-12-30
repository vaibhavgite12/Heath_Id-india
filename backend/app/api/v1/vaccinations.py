"""Patient vaccinations API routes."""
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.vaccination import VaccinationCreate, VaccinationOut, VaccinationUpdate
from app.services import medical_records_service as service

router = APIRouter(prefix="/patients/me/vaccinations", tags=["Vaccinations"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=VaccinationOut,
    summary="Add a vaccination record",
    description="Records an immunization dose for the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        422: {"description": "Validation error"},
    },
)
def create_vaccination(
    payload: VaccinationCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> VaccinationOut:
    user, profile = patient_ctx
    record = service.create_vaccination(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return VaccinationOut.model_validate(record)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[VaccinationOut],
    summary="List vaccination records",
    description="Lists active vaccination records for the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_vaccinations(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[VaccinationOut]:
    _, profile = patient_ctx
    return [VaccinationOut.model_validate(r) for r in service.list_vaccinations(db, profile)]


@router.get(
    "/{vaccination_id}",
    status_code=status.HTTP_200_OK,
    response_model=VaccinationOut,
    summary="Get a vaccination record",
    description="Retrieves a single vaccination record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Vaccination not found"},
    },
)
def get_vaccination(
    vaccination_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> VaccinationOut:
    _, profile = patient_ctx
    return VaccinationOut.model_validate(service.get_vaccination(db, profile, vaccination_id))


@router.put(
    "/{vaccination_id}",
    status_code=status.HTTP_200_OK,
    response_model=VaccinationOut,
    summary="Update a vaccination record",
    description="Updates a vaccination record owned by the authenticated patient.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid date range"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Vaccination not found"},
        422: {"description": "Validation error"},
    },
)
def update_vaccination(
    vaccination_id: str,
    payload: VaccinationUpdate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> VaccinationOut:
    user, profile = patient_ctx
    record = service.update_vaccination(
        db, user, profile, vaccination_id, payload, ip_address=get_client_ip(request)
    )
    return VaccinationOut.model_validate(record)


@router.delete(
    "/{vaccination_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a vaccination record",
    description="Soft-deletes a vaccination record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Vaccination not found"},
    },
)
def delete_vaccination(
    vaccination_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    service.delete_vaccination(
        db, user, profile, vaccination_id, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
