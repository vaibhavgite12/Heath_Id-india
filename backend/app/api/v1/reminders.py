"""Patient reminder management API routes."""
from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.auth import ErrorResponse
from app.schemas.reminder import (
    ReminderCategoryLiteral,
    ReminderCreate,
    ReminderOut,
    ReminderStatusLiteral,
    ReminderUpdate,
)
from app.services import reminder_service as service

router = APIRouter(prefix="/patients/me/reminders", tags=["Reminders"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ReminderOut,
    summary="Create a reminder",
    description="Creates a health or medicine reminder for the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        422: {"description": "Validation error"},
    },
)
def create_reminder(
    payload: ReminderCreate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> ReminderOut:
    user, profile = patient_ctx
    record = service.create_reminder(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return ReminderOut.model_validate(record)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[ReminderOut],
    summary="List patient reminders",
    description="Lists active reminders for the authenticated patient with optional category and status filters.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_reminders(
    category: ReminderCategoryLiteral | None = Query(default=None),
    status_filter: ReminderStatusLiteral | None = Query(default=None, alias="status"),
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[ReminderOut]:
    _, profile = patient_ctx
    rows = service.list_reminders(db, profile, category=category, status=status_filter)
    return [ReminderOut.model_validate(r) for r in rows]


@router.get(
    "/{reminder_id}",
    status_code=status.HTTP_200_OK,
    response_model=ReminderOut,
    summary="Get a reminder by ID",
    description="Retrieves a single reminder owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Reminder not found"},
    },
)
def get_reminder(
    reminder_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> ReminderOut:
    _, profile = patient_ctx
    return ReminderOut.model_validate(service.get_reminder(db, profile, reminder_id))


@router.put(
    "/{reminder_id}",
    status_code=status.HTTP_200_OK,
    response_model=ReminderOut,
    summary="Update a reminder",
    description="Updates an existing reminder owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Reminder not found"},
        422: {"description": "Validation error"},
    },
)
def update_reminder(
    reminder_id: str,
    payload: ReminderUpdate,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> ReminderOut:
    user, profile = patient_ctx
    record = service.update_reminder(
        db, user, profile, reminder_id, payload, ip_address=get_client_ip(request)
    )
    return ReminderOut.model_validate(record)


@router.put(
    "/{reminder_id}/complete",
    status_code=status.HTTP_200_OK,
    response_model=ReminderOut,
    summary="Mark reminder as completed",
    description="Marks a reminder owned by the authenticated patient as completed.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Reminder not found"},
    },
)
def complete_reminder(
    reminder_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> ReminderOut:
    user, profile = patient_ctx
    record = service.mark_reminder_completed(
        db, user, profile, reminder_id, ip_address=get_client_ip(request)
    )
    return ReminderOut.model_validate(record)


@router.delete(
    "/{reminder_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a reminder",
    description="Soft-deletes a reminder owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Reminder not found"},
    },
)
def delete_reminder(
    reminder_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    service.delete_reminder(db, user, profile, reminder_id, ip_address=get_client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
