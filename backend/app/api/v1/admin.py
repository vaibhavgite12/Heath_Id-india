"""Administrator doctor verification review routes."""
from fastapi import APIRouter, Body, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_admin
from app.database.session import get_db
from app.models import User
from app.schemas.auth import ErrorResponse
from app.schemas.doctor import (
    AdminApproveRequest,
    AdminDoctorDetailOut,
    AdminDoctorPendingOut,
    AdminRejectRequest,
)
from app.services import doctor_service

router = APIRouter(prefix="/admin/doctors", tags=["Admin - Doctor Verification"])


@router.get(
    "/pending",
    status_code=status.HTTP_200_OK,
    response_model=list[AdminDoctorPendingOut],
    summary="List doctors pending verification",
    description="Admin-only endpoint returning doctors awaiting verification review and their latest submission.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Admin role required"},
    },
)
def list_pending_doctors(
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> list[AdminDoctorPendingOut]:
    return doctor_service.list_pending_doctors_for_admin(db)


@router.get(
    "/{doctor_id}",
    status_code=status.HTTP_200_OK,
    response_model=AdminDoctorDetailOut,
    summary="Get doctor profile and verification history",
    description="Admin-only endpoint returning a doctor's profile and all verification submissions.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Admin role required"},
        404: {"model": ErrorResponse, "description": "Doctor not found"},
    },
)
def get_doctor_detail(
    doctor_id: str,
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AdminDoctorDetailOut:
    return doctor_service.get_doctor_detail_for_admin(db, doctor_id)


@router.post(
    "/{doctor_id}/approve",
    status_code=status.HTTP_200_OK,
    response_model=AdminDoctorDetailOut,
    summary="Approve doctor verification",
    description="Admin-only endpoint approving a doctor's verification and logging the decision in audit_logs.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Admin role required"},
        404: {"model": ErrorResponse, "description": "Doctor not found"},
        409: {"model": ErrorResponse, "description": "Doctor is already verified"},
    },
)
def approve_doctor(
    doctor_id: str,
    request: Request,
    payload: AdminApproveRequest = Body(default_factory=AdminApproveRequest),
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AdminDoctorDetailOut:
    return doctor_service.approve_doctor_verification(
        db, admin_user, doctor_id, payload, ip_address=get_client_ip(request)
    )


@router.post(
    "/{doctor_id}/reject",
    status_code=status.HTTP_200_OK,
    response_model=AdminDoctorDetailOut,
    summary="Reject doctor verification",
    description="Admin-only endpoint rejecting a doctor's verification with a reason and audit log entry.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid verification state"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Admin role required"},
        404: {"model": ErrorResponse, "description": "Doctor not found"},
        422: {"description": "Validation error"},
    },
)
def reject_doctor(
    doctor_id: str,
    payload: AdminRejectRequest,
    request: Request,
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AdminDoctorDetailOut:
    return doctor_service.reject_doctor_verification(
        db, admin_user, doctor_id, payload, ip_address=get_client_ip(request)
    )
