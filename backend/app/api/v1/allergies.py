"""Patient allergies API routes."""
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.allergy import PatientAllergyCreate, PatientAllergyOut, PatientAllergyUpdate
from app.schemas.auth import ErrorResponse
from app.services import medical_records_service as service

router = APIRouter(prefix="/patients/me/allergies", tags=["Allergies"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=PatientAllergyOut,
    summary="Associate an allergy with the patient",
    description=(
        "Associates an existing allergy catalogue entry with the authenticated patient, storing "
        "severity, reaction, and noted date while preventing duplicate active entries."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Allergy catalogue entry not found"},
        409: {"model": ErrorResponse, "description": "Allergy already associated with patient"},
        422: {"description": "Validation error"},
    },
)
def create_patient_allergy(
    payload: PatientAllergyCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> PatientAllergyOut:
    user, profile = patient_ctx
    record = service.create_patient_allergy(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return PatientAllergyOut.model_validate(record)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[PatientAllergyOut],
    summary="List patient allergies",
    description="Lists active allergy associations for the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_patient_allergies(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[PatientAllergyOut]:
    _, profile = patient_ctx
    return [PatientAllergyOut.model_validate(r) for r in service.list_patient_allergies(db, profile)]


@router.get(
    "/{allergy_id}",
    status_code=status.HTTP_200_OK,
    response_model=PatientAllergyOut,
    summary="Get a patient allergy record",
    description=(
        "Retrieves a single allergy association for the authenticated patient by either the "
        "patient_allergies record ID or the catalogue allergy_id."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Patient allergy not found"},
    },
)
def get_patient_allergy(
    allergy_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> PatientAllergyOut:
    _, profile = patient_ctx
    return PatientAllergyOut.model_validate(service.get_patient_allergy(db, profile, allergy_id))


@router.put(
    "/{allergy_id}",
    status_code=status.HTTP_200_OK,
    response_model=PatientAllergyOut,
    summary="Update a patient allergy record",
    description="Updates severity, reaction, or noted date for the authenticated patient's allergy record.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Patient allergy not found"},
        422: {"description": "Validation error"},
    },
)
def update_patient_allergy(
    allergy_id: str,
    payload: PatientAllergyUpdate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> PatientAllergyOut:
    user, profile = patient_ctx
    record = service.update_patient_allergy(
        db, user, profile, allergy_id, payload, ip_address=get_client_ip(request)
    )
    return PatientAllergyOut.model_validate(record)


@router.delete(
    "/{allergy_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a patient allergy record",
    description="Soft-deletes a patient allergy association owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Patient allergy not found"},
    },
)
def delete_patient_allergy(
    allergy_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    service.delete_patient_allergy(
        db, user, profile, allergy_id, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
