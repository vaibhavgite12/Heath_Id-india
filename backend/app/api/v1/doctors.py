"""Doctor registration, profile, verification submission, and consented patient-access routes."""
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_doctor, get_current_user, get_current_verified_doctor
from app.database.session import get_db
from app.models import DoctorProfile, User
from app.repositories import doctor_repository as doc_repo
from app.schemas.allergy import PatientAllergyOut
from app.schemas.auth import ErrorResponse
from app.schemas.consent import DoctorBriefOut
from app.schemas.doctor import (
    DoctorProfileOut,
    DoctorProfileUpdateRequest,
    DoctorRegisterRequest,
    DoctorRegisterResponse,
    DoctorVerificationCreate,
    DoctorVerificationOut,
    DoctorVerificationStatusResponse,
)
from app.schemas.doctor_access import (
    ConsentedPatientOut,
    DoctorPatientMedicationsOut,
    DoctorPatientReportOut,
)
from app.schemas.medical_history import MedicalHistoryOut
from app.services import auth_service, doctor_access_service, doctor_service

router = APIRouter(prefix="/doctors", tags=["Doctors"])


@router.get(
    "/verified",
    status_code=status.HTTP_200_OK,
    response_model=list[DoctorBriefOut],
    summary="List verified doctors",
    description="Returns brief public details of active verified doctors so patients can grant consent.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
    },
)
def list_verified_doctors(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DoctorBriefOut]:
    rows = doc_repo.list_verified_doctors(db)
    return [DoctorBriefOut.model_validate(d) for d in rows]


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=DoctorRegisterResponse,
    summary="Register a new doctor",
    description=(
        "Creates a doctor user account and pending doctor profile inside a single transaction. "
        "Verification status is always initialized to 'pending' for admin review."
    ),
    responses={
        409: {"model": ErrorResponse, "description": "Duplicate email, phone, or council registration"},
        422: {"description": "Validation error"},
    },
)
def register_doctor(
    payload: DoctorRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> DoctorRegisterResponse:
    user, profile = doctor_service.register_doctor(
        db, payload, ip_address=get_client_ip(request)
    )
    return DoctorRegisterResponse(
        user=auth_service.serialize_user(user),
        profile=doctor_service.serialize_doctor_profile(user, profile),
    )


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=DoctorProfileOut,
    summary="Get authenticated doctor's profile",
    description="Returns the profile and verification status of the authenticated doctor.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor role required"},
        404: {"model": ErrorResponse, "description": "Doctor profile not found"},
    },
)
def get_my_doctor_profile(
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_doctor),
) -> DoctorProfileOut:
    user, profile = doctor_ctx
    return doctor_service.serialize_doctor_profile(user, profile)


@router.put(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=DoctorProfileOut,
    summary="Update authenticated doctor's profile",
    description=(
        "Updates allowed doctor profile details. Verified medical council and registration number "
        "cannot be altered directly without submitting a new verification request."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor role required"},
        409: {"model": ErrorResponse, "description": "Phone/registration conflict or verified fields locked"},
        422: {"description": "Validation error"},
    },
)
def update_my_doctor_profile(
    payload: DoctorProfileUpdateRequest,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_doctor),
    db: Session = Depends(get_db),
) -> DoctorProfileOut:
    user, _ = doctor_ctx
    updated = doctor_service.update_own_doctor_profile(
        db, user, payload, ip_address=get_client_ip(request)
    )
    return doctor_service.serialize_doctor_profile(user, updated)


@router.post(
    "/me/verification",
    status_code=status.HTTP_201_CREATED,
    response_model=DoctorVerificationOut,
    summary="Submit doctor verification request",
    description=(
        "Submits medical council details and private document reference for internal admin review. "
        "Note: No external medical council registry is connected; approval is performed by an administrator."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor role required"},
        409: {"model": ErrorResponse, "description": "Pending verification already exists or duplicate registration"},
        422: {"description": "Validation error"},
    },
)
def submit_my_verification(
    payload: DoctorVerificationCreate,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_doctor),
    db: Session = Depends(get_db),
) -> DoctorVerificationOut:
    user, profile = doctor_ctx
    submission = doctor_service.submit_verification_request(
        db, user, profile, payload, ip_address=get_client_ip(request)
    )
    return DoctorVerificationOut.model_validate(submission)


@router.get(
    "/me/verification",
    status_code=status.HTTP_200_OK,
    response_model=DoctorVerificationStatusResponse,
    summary="Get doctor verification status and history",
    description="Returns the current verification status and all verification submissions for the authenticated doctor.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor role required"},
    },
)
def get_my_verification_status(
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_doctor),
    db: Session = Depends(get_db),
) -> DoctorVerificationStatusResponse:
    _, profile = doctor_ctx
    submissions = doctor_service.list_own_verifications(db, profile)
    return DoctorVerificationStatusResponse(
        doctor_id=profile.id,
        verification_status=profile.verification_status,
        medical_council=profile.medical_council,
        registration_number=profile.registration_number,
        submissions=[DoctorVerificationOut.model_validate(s) for s in submissions],
    )


@router.get(
    "/me/patients",
    status_code=status.HTTP_200_OK,
    response_model=list[ConsentedPatientOut],
    summary="List patients who granted active consent",
    description="Lists patients with active, unexpired consent for the authenticated verified doctor.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Verified doctor role required"},
    },
)
def list_consented_patients(
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_verified_doctor),
    db: Session = Depends(get_db),
) -> list[ConsentedPatientOut]:
    _, profile = doctor_ctx
    return doctor_access_service.list_consented_patients(db, profile)


@router.get(
    "/me/patients/{patient_id}/medical-history",
    status_code=status.HTTP_200_OK,
    response_model=list[MedicalHistoryOut],
    summary="Get consented patient's medical history",
    description="Requires verified doctor status and active consent with can_view_history=true. Logs access.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor unverified or consent missing/expired/out-of-scope"},
        404: {"model": ErrorResponse, "description": "Patient not found"},
    },
)
def get_patient_medical_history(
    patient_id: str,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_verified_doctor),
    db: Session = Depends(get_db),
) -> list[MedicalHistoryOut]:
    user, _ = doctor_ctx
    rows = doctor_access_service.get_consented_medical_history(
        db, user, patient_id, ip_address=get_client_ip(request)
    )
    return [MedicalHistoryOut.model_validate(r) for r in rows]


@router.get(
    "/me/patients/{patient_id}/allergies",
    status_code=status.HTTP_200_OK,
    response_model=list[PatientAllergyOut],
    summary="Get consented patient's allergies",
    description="Requires verified doctor status and active consent with can_view_history=true. Logs access.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor unverified or consent missing/expired/out-of-scope"},
        404: {"model": ErrorResponse, "description": "Patient not found"},
    },
)
def get_patient_allergies(
    patient_id: str,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_verified_doctor),
    db: Session = Depends(get_db),
) -> list[PatientAllergyOut]:
    user, _ = doctor_ctx
    rows = doctor_access_service.get_consented_allergies(
        db, user, patient_id, ip_address=get_client_ip(request)
    )
    return [PatientAllergyOut.model_validate(r) for r in rows]


@router.get(
    "/me/patients/{patient_id}/reports",
    status_code=status.HTTP_200_OK,
    response_model=list[DoctorPatientReportOut],
    summary="Get consented patient's medical reports metadata",
    description=(
        "Requires verified doctor status and active consent with can_view_all_reports=true or "
        "specific report_access_grants. Logs access."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor unverified or consent missing/expired/out-of-scope"},
        404: {"model": ErrorResponse, "description": "Patient not found"},
    },
)
def get_patient_reports(
    patient_id: str,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_verified_doctor),
    db: Session = Depends(get_db),
) -> list[DoctorPatientReportOut]:
    user, _ = doctor_ctx
    rows = doctor_access_service.get_consented_reports(
        db, user, patient_id, ip_address=get_client_ip(request)
    )
    return [DoctorPatientReportOut.model_validate(r) for r in rows]


@router.get(
    "/me/patients/{patient_id}/reports/{report_id}",
    status_code=status.HTTP_200_OK,
    response_model=DoctorPatientReportOut,
    summary="Get a single consented medical report metadata",
    description="Authorizes access via can_view_all_reports or report_access_grants and logs the decision.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor unverified or consent missing/expired/out-of-scope"},
        404: {"model": ErrorResponse, "description": "Patient or report not found"},
    },
)
def get_patient_single_report(
    patient_id: str,
    report_id: str,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_verified_doctor),
    db: Session = Depends(get_db),
) -> DoctorPatientReportOut:
    user, _ = doctor_ctx
    report = doctor_access_service.get_consented_single_report(
        db, user, patient_id, report_id, ip_address=get_client_ip(request)
    )
    return DoctorPatientReportOut.model_validate(report)


@router.get(
    "/me/patients/{patient_id}/reports/{report_id}/download",
    status_code=status.HTTP_200_OK,
    response_class=FileResponse,
    summary="Download a consented patient medical report file",
    description=(
        "Authorizes download via verified doctor status and active consent covering all reports "
        "or the specific report_id. Records an access log entry."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor unverified or consent missing/expired/out-of-scope"},
        404: {"model": ErrorResponse, "description": "Patient, report, or file not found"},
    },
)
def download_patient_report(
    patient_id: str,
    report_id: str,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_verified_doctor),
    db: Session = Depends(get_db),
) -> FileResponse:
    user, _ = doctor_ctx
    report, file_path = doctor_access_service.get_consented_report_download(
        db, user, patient_id, report_id, ip_address=get_client_ip(request)
    )
    return FileResponse(
        path=file_path,
        media_type=report.mime_type,
        filename=report.original_filename,
        content_disposition_type="attachment",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.get(
    "/me/patients/{patient_id}/medications",
    status_code=status.HTTP_200_OK,
    response_model=DoctorPatientMedicationsOut,
    summary="Get consented patient's prescriptions and medication schedules",
    description="Requires verified doctor status and active consent with can_view_prescriptions=true. Logs access.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Doctor unverified or consent missing/expired/out-of-scope"},
        404: {"model": ErrorResponse, "description": "Patient not found"},
    },
)
def get_patient_medications(
    patient_id: str,
    request: Request,
    doctor_ctx: tuple[User, DoctorProfile] = Depends(get_current_verified_doctor),
    db: Session = Depends(get_db),
) -> DoctorPatientMedicationsOut:
    user, _ = doctor_ctx
    return doctor_access_service.get_consented_medications(
        db, user, patient_id, ip_address=get_client_ip(request)
    )
