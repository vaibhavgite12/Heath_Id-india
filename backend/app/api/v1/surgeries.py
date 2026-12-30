"""Patient surgeries API routes."""
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.surgery import SurgeryCreate, SurgeryOut, SurgeryUpdate
from app.services import medical_records_service as service

router = APIRouter(prefix="/patients/me/surgeries", tags=["Surgeries"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=SurgeryOut,
    summary="Add a surgery record",
    description="Creates a surgery record for the authenticated patient with encrypted notes.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        422: {"description": "Validation error"},
    },
)
def create_surgery(
    payload: SurgeryCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> SurgeryOut:
    user, profile = patient_ctx
    record = service.create_surgery(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return SurgeryOut.model_validate(record)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[SurgeryOut],
    summary="List surgery records",
    description="Lists active surgery records for the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_surgeries(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[SurgeryOut]:
    _, profile = patient_ctx
    return [SurgeryOut.model_validate(r) for r in service.list_surgeries(db, profile)]


@router.get(
    "/{surgery_id}",
    status_code=status.HTTP_200_OK,
    response_model=SurgeryOut,
    summary="Get a surgery record",
    description="Retrieves a single surgery record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Surgery not found"},
    },
)
def get_surgery(
    surgery_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> SurgeryOut:
    _, profile = patient_ctx
    return SurgeryOut.model_validate(service.get_surgery(db, profile, surgery_id))


@router.put(
    "/{surgery_id}",
    status_code=status.HTTP_200_OK,
    response_model=SurgeryOut,
    summary="Update a surgery record",
    description="Updates a surgery record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Surgery not found"},
        422: {"description": "Validation error"},
    },
)
def update_surgery(
    surgery_id: str,
    payload: SurgeryUpdate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> SurgeryOut:
    user, profile = patient_ctx
    record = service.update_surgery(
        db, user, profile, surgery_id, payload, ip_address=get_client_ip(request)
    )
    return SurgeryOut.model_validate(record)


@router.delete(
    "/{surgery_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a surgery record",
    description="Soft-deletes a surgery record owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Surgery not found"},
    },
)
def delete_surgery(
    surgery_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    service.delete_surgery(
        db, user, profile, surgery_id, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
