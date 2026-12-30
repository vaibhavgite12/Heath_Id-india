"""Patient consent management API routes."""
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.consent import PatientConsentCreate, PatientConsentOut
from app.services import consent_service

router = APIRouter(prefix="/patients/me/consents", tags=["Patient Consents"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=PatientConsentOut,
    summary="Grant consent to a verified doctor",
    description=(
        "Grants scoped, time-limited consent to a verified doctor. Prevents duplicate active consents "
        "for the same patient-doctor pair."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Doctor not verified or invalid expiry"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Doctor or specified report not found"},
        409: {"model": ErrorResponse, "description": "Active consent already exists for this doctor"},
        422: {"description": "Validation error"},
    },
)
def grant_consent(
    payload: PatientConsentCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> PatientConsentOut:
    user, patient = patient_ctx
    return consent_service.grant_patient_consent(
        db, user, patient, payload, ip_address=get_client_ip(request)
    )


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[PatientConsentOut],
    summary="List patient consents",
    description="Lists all consents granted or previously held by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_consents(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[PatientConsentOut]:
    _, patient = patient_ctx
    return consent_service.list_patient_consents(db, patient)


@router.get(
    "/{consent_id}",
    status_code=status.HTTP_200_OK,
    response_model=PatientConsentOut,
    summary="Get a patient consent",
    description="Retrieves a single consent owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Consent not found"},
    },
)
def get_consent(
    consent_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> PatientConsentOut:
    _, patient = patient_ctx
    return consent_service.get_patient_consent(db, patient, consent_id)


@router.put(
    "/{consent_id}/revoke",
    status_code=status.HTTP_200_OK,
    response_model=PatientConsentOut,
    summary="Revoke a patient consent",
    description="Revokes an active consent immediately, blocking further doctor access.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Consent not found"},
        409: {"model": ErrorResponse, "description": "Consent cannot be revoked in its current state"},
    },
)
def revoke_consent(
    consent_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> PatientConsentOut:
    user, patient = patient_ctx
    return consent_service.revoke_patient_consent(
        db, user, patient, consent_id, ip_address=get_client_ip(request)
    )
