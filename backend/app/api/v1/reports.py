"""Report categories and patient medical report upload/management API routes."""
from datetime import date

from fastapi import APIRouter, Body, Depends, File, Form, Query, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_patient, get_current_user
from app.core.config import get_settings
from app.core.exceptions import BadRequestError
from app.database.session import get_db
from app.models import PatientProfile, User
from app.schemas.ai_summary import AIReportSummaryOut, AISummaryRequest, SummaryLanguageLiteral
from app.schemas.auth import ErrorResponse
from app.schemas.report import MedicalReportOut, ReportCategoryOut
from app.services import ai_summary_service, report_service

router = APIRouter(tags=["Medical Reports"])


@router.get(
    "/report-categories",
    status_code=status.HTTP_200_OK,
    response_model=list[ReportCategoryOut],
    summary="List available report categories",
    description="Returns existing medical report categories ordered by name.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
    },
)
def list_report_categories(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReportCategoryOut]:
    return [ReportCategoryOut.model_validate(c) for c in report_service.list_report_categories(db)]


@router.post(
    "/patients/me/reports",
    status_code=status.HTTP_201_CREATED,
    response_model=MedicalReportOut,
    summary="Upload a medical report",
    description=(
        "Uploads a PDF, JPG, JPEG, or PNG medical report to private local storage after validating "
        "extension, MIME type, file signature, and size. Private storage paths are never exposed."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file type, signature, size, or metadata"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Report category not found"},
    },
)
async def upload_report(
    request: Request,
    category_id: str = Form(..., description="ID from GET /api/v1/report-categories"),
    title: str = Form(..., min_length=2, max_length=200),
    description: str | None = Form(default=None, max_length=1000),
    report_date: date | None = Form(default=None),
    file: UploadFile = File(...),
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> MedicalReportOut:
    user, profile = patient_ctx
    limit = get_settings().max_upload_size_bytes
    try:
        data = await file.read(limit + 1)
    finally:
        await file.close()

    if len(data) > limit:
        raise BadRequestError(f"File exceeds the maximum allowed size of {limit} bytes")

    record = report_service.upload_patient_report(
        db,
        user,
        profile,
        category_id=category_id,
        title=title,
        description=description,
        report_date=report_date,
        filename=file.filename,
        content_type=file.content_type,
        data=data,
        ip_address=get_client_ip(request),
    )
    return MedicalReportOut.model_validate(record)


@router.get(
    "/patients/me/reports",
    status_code=status.HTTP_200_OK,
    response_model=list[MedicalReportOut],
    summary="List authenticated patient's medical reports",
    description="Returns non-deleted medical reports owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
    },
)
def list_my_reports(
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[MedicalReportOut]:
    _, profile = patient_ctx
    return [MedicalReportOut.model_validate(r) for r in report_service.list_patient_reports(db, profile)]


@router.get(
    "/patients/me/reports/{report_id}",
    status_code=status.HTTP_200_OK,
    response_model=MedicalReportOut,
    summary="Get medical report details",
    description="Returns metadata for a single medical report owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Medical report not found"},
    },
)
def get_my_report(
    report_id: str,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> MedicalReportOut:
    _, profile = patient_ctx
    return MedicalReportOut.model_validate(report_service.get_patient_report(db, profile, report_id))


@router.get(
    "/patients/me/reports/{report_id}/download",
    status_code=status.HTTP_200_OK,
    response_class=FileResponse,
    summary="Download own medical report file",
    description="Streams the owning patient's report file as an attachment and records a download access log.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Medical report or file not found"},
    },
)
def download_my_report(
    report_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> FileResponse:
    user, profile = patient_ctx
    record, file_path = report_service.get_patient_report_download(
        db, user, profile, report_id, ip_address=get_client_ip(request)
    )
    return FileResponse(
        path=file_path,
        media_type=record.mime_type,
        filename=record.original_filename,
        content_disposition_type="attachment",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.delete(
    "/patients/me/reports/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a medical report",
    description="Soft-deletes a medical report owned by the authenticated patient.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Medical report not found"},
    },
)
def delete_my_report(
    report_id: str,
    request: Request,
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> Response:
    user, profile = patient_ctx
    report_service.delete_patient_report(
        db, user, profile, report_id, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/patients/me/reports/{report_id}/ai-summary",
    status_code=status.HTTP_200_OK,
    response_model=AIReportSummaryOut,
    summary="Generate an AI summary for a medical report",
    description=(
        "Extracts readable text or sends the report image/PDF to the configured backend AI provider "
        "to produce an informational summary in English ('en') or Marathi ('mr')."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Corrupted or unsupported report file"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Medical report or file not found"},
        502: {"model": ErrorResponse, "description": "AI provider error"},
        503: {"model": ErrorResponse, "description": "AI provider not configured or rate limited"},
    },
)
def generate_report_ai_summary(
    report_id: str,
    request: Request,
    payload: AISummaryRequest = Body(default_factory=AISummaryRequest),
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> AIReportSummaryOut:
    user, profile = patient_ctx
    analysis = ai_summary_service.generate_patient_report_summary(
        db,
        user,
        profile,
        report_id,
        language=payload.language,
        ip_address=get_client_ip(request),
    )
    return AIReportSummaryOut.from_analysis(analysis, patient_id=profile.id)


@router.get(
    "/patients/me/reports/{report_id}/ai-summary",
    status_code=status.HTTP_200_OK,
    response_model=AIReportSummaryOut,
    summary="Get the latest AI summary for a medical report",
    description="Returns the most recent completed AI summary for the authenticated patient's report.",
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Patient role required"},
        404: {"model": ErrorResponse, "description": "Medical report or AI summary not found"},
    },
)
def get_report_ai_summary(
    report_id: str,
    language: SummaryLanguageLiteral | None = Query(default=None),
    patient_ctx: tuple[User, PatientProfile] = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> AIReportSummaryOut:
    _, profile = patient_ctx
    analysis = ai_summary_service.get_latest_patient_report_summary(
        db, profile, report_id, language=language
    )
    return AIReportSummaryOut.from_analysis(analysis, patient_id=profile.id)
