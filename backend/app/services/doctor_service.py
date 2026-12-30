"""Doctor registration, profile management, verification workflow, and admin review logic."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.core.security import hash_password, utcnow
from app.models import AuditLog, DoctorProfile, DoctorVerification, User
from app.repositories import doctor_repository as doc_repo
from app.repositories import user_repository as user_repo
from app.schemas.doctor import (
    AdminApproveRequest,
    AdminDoctorDetailOut,
    AdminDoctorPendingOut,
    AdminRejectRequest,
    DoctorProfileOut,
    DoctorProfileUpdateRequest,
    DoctorRegisterRequest,
    DoctorVerificationCreate,
    DoctorVerificationOut,
)


def serialize_doctor_profile(user: User, profile: DoctorProfile) -> DoctorProfileOut:
    return DoctorProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        email=user.email,
        phone=user.phone,
        status=user.status,
        full_name=profile.full_name,
        specialization=profile.specialization,
        qualifications=list(profile.qualifications or []),
        experience_years=profile.experience_years,
        medical_council=profile.medical_council,
        registration_number=profile.registration_number,
        hospital_name=profile.hospital_name,
        hospital_address=profile.hospital_address,
        verification_status=profile.verification_status,
        is_accepting_patients=bool(profile.is_accepting_patients),
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def register_doctor(
    db: Session,
    payload: DoctorRegisterRequest,
    *,
    ip_address: str | None = None,
) -> tuple[User, DoctorProfile]:
    """Create a doctor user + pending doctor_profiles record atomically."""
    if user_repo.get_user_by_email(db, payload.email, include_deleted=True) is not None:
        raise ConflictError("An account with this email already exists")

    if user_repo.get_user_by_phone(db, payload.phone) is not None:
        raise ConflictError("An account with this phone number already exists")

    if (
        doc_repo.get_doctor_by_registration(db, payload.medical_council, payload.registration_number)
        is not None
    ):
        raise ConflictError(
            "A doctor with this medical council and registration number is already registered"
        )

    doctor_role = user_repo.get_role_by_name(db, "doctor")
    if doctor_role is None:
        raise RuntimeError("Doctor role is missing from database reference data")

    try:
        user = User(
            role_id=doctor_role.id,
            email=payload.email,
            phone=payload.phone,
            password_hash=hash_password(payload.password),
            status="active",
        )
        db.add(user)
        db.flush()

        profile = DoctorProfile(
            user_id=user.id,
            full_name=payload.full_name,
            specialization=payload.specialization,
            qualifications=payload.qualifications,
            experience_years=payload.experience_years,
            medical_council=payload.medical_council,
            registration_number=payload.registration_number,
            hospital_name=payload.hospital_name,
            hospital_address=payload.hospital_address,
            verification_status="pending",
            is_accepting_patients=True,
        )
        db.add(profile)
        db.flush()

        db.add(
            AuditLog(
                actor_user_id=user.id,
                action="doctor.registered",
                entity_type="doctor_profile",
                entity_id=profile.id,
                details={
                    "medical_council": profile.medical_council,
                    "registration_number": profile.registration_number,
                },
                ip_address=ip_address,
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        msg = str(exc.orig).lower() if exc.orig else ""
        if "email" in msg:
            raise ConflictError("An account with this email already exists") from None
        if "registration_number" in msg or "medical_council" in msg:
            raise ConflictError(
                "A doctor with this medical council and registration number is already registered"
            ) from None
        raise
    except Exception:
        db.rollback()
        raise

    db.refresh(user)
    db.refresh(profile)
    user.role = doctor_role
    return user, profile


def get_own_doctor_profile(db: Session, user: User) -> DoctorProfile:
    profile = doc_repo.get_doctor_by_user_id(db, user.id)
    if profile is None:
        raise NotFoundError("Doctor profile not found")
    return profile


def update_own_doctor_profile(
    db: Session,
    user: User,
    payload: DoctorProfileUpdateRequest,
    *,
    ip_address: str | None = None,
) -> DoctorProfile:
    profile = get_own_doctor_profile(db, user)
    fields = payload.model_fields_set

    if profile.verification_status == "verified":
        council_changed = (
            "medical_council" in fields and payload.medical_council != profile.medical_council
        )
        reg_changed = (
            "registration_number" in fields
            and payload.registration_number != profile.registration_number
        )
        if council_changed or reg_changed:
            raise ConflictError(
                "Verified medical council registration details cannot be modified directly; "
                "submit a new verification request for re-verification"
            )

    if "phone" in fields and payload.phone != user.phone:
        if user_repo.get_user_by_phone(db, payload.phone, exclude_user_id=user.id) is not None:
            raise ConflictError("An account with this phone number already exists")
        user.phone = payload.phone

    next_council = payload.medical_council if "medical_council" in fields else profile.medical_council
    next_reg = (
        payload.registration_number if "registration_number" in fields else profile.registration_number
    )
    if (next_council != profile.medical_council or next_reg != profile.registration_number) and (
        doc_repo.get_doctor_by_registration(
            db, next_council, next_reg, exclude_doctor_id=profile.id
        )
        is not None
    ):
        raise ConflictError(
            "A doctor with this medical council and registration number is already registered"
        )

    for attr in (
        "full_name",
        "specialization",
        "qualifications",
        "experience_years",
        "medical_council",
        "registration_number",
        "hospital_name",
        "hospital_address",
        "is_accepting_patients",
    ):
        if attr in fields:
            setattr(profile, attr, getattr(payload, attr))

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="doctor_profile.updated",
            entity_type="doctor_profile",
            entity_id=profile.id,
            details={"updated_fields": sorted(fields)},
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return profile


def submit_verification_request(
    db: Session,
    user: User,
    profile: DoctorProfile,
    payload: DoctorVerificationCreate,
    *,
    ip_address: str | None = None,
) -> DoctorVerification:
    if doc_repo.get_latest_submitted_verification(db, profile.id) is not None:
        raise ConflictError("A verification request is already pending admin review")

    fields = payload.model_fields_set
    next_council = (
        payload.medical_council
        if "medical_council" in fields and payload.medical_council is not None
        else profile.medical_council
    )
    next_reg = (
        payload.registration_number
        if "registration_number" in fields and payload.registration_number is not None
        else profile.registration_number
    )
    if (next_council != profile.medical_council or next_reg != profile.registration_number) and (
        doc_repo.get_doctor_by_registration(
            db, next_council, next_reg, exclude_doctor_id=profile.id
        )
        is not None
    ):
        raise ConflictError(
            "A doctor with this medical council and registration number is already registered"
        )

    profile.medical_council = next_council
    profile.registration_number = next_reg
    profile.verification_status = "pending"

    submission = DoctorVerification(
        doctor_id=profile.id,
        status="submitted",
        document_storage_key=payload.document_storage_key,
        remarks=payload.remarks,
    )
    db.add(submission)
    db.flush()

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="doctor_verification.submitted",
            entity_type="doctor_verification",
            entity_id=submission.id,
            details={
                "doctor_id": profile.id,
                "medical_council": profile.medical_council,
                "registration_number": profile.registration_number,
                "has_document": bool(payload.document_storage_key),
            },
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(submission)
    return submission


def list_own_verifications(db: Session, profile: DoctorProfile) -> list[DoctorVerification]:
    return doc_repo.list_doctor_verifications(db, profile.id)


def list_pending_doctors_for_admin(db: Session) -> list[AdminDoctorPendingOut]:
    doctors = doc_repo.list_pending_doctors(db)
    results = []
    for doc in doctors:
        latest = doc_repo.get_latest_submitted_verification(db, doc.id)
        results.append(
            AdminDoctorPendingOut(
                doctor=serialize_doctor_profile(doc.user, doc),
                latest_submission=DoctorVerificationOut.model_validate(latest) if latest else None,
            )
        )
    return results


def get_doctor_detail_for_admin(db: Session, doctor_id: str) -> AdminDoctorDetailOut:
    doc = doc_repo.get_doctor_by_id(db, doctor_id)
    if doc is None:
        raise NotFoundError("Doctor profile not found")
    submissions = doc_repo.list_doctor_verifications(db, doc.id)
    return AdminDoctorDetailOut(
        doctor=serialize_doctor_profile(doc.user, doc),
        submissions=[DoctorVerificationOut.model_validate(s) for s in submissions],
    )


def approve_doctor_verification(
    db: Session,
    admin_user: User,
    doctor_id: str,
    payload: AdminApproveRequest,
    *,
    ip_address: str | None = None,
) -> AdminDoctorDetailOut:
    doc = doc_repo.get_doctor_by_id(db, doctor_id)
    if doc is None:
        raise NotFoundError("Doctor profile not found")
    if doc.user_id == admin_user.id:
        raise AuthorizationError("Doctors cannot approve their own verification")
    if doc.verification_status == "verified":
        raise ConflictError("Doctor is already verified")

    now = utcnow()
    submission = doc_repo.get_latest_submitted_verification(db, doc.id)
    if submission is not None:
        submission.status = "approved"
        submission.reviewed_by_user_id = admin_user.id
        submission.reviewed_at = now
        if payload.remarks is not None:
            submission.remarks = payload.remarks
    else:
        submission = DoctorVerification(
            doctor_id=doc.id,
            reviewed_by_user_id=admin_user.id,
            status="approved",
            remarks=payload.remarks or "Approved by administrator review",
            reviewed_at=now,
        )
        db.add(submission)

    doc.verification_status = "verified"
    db.flush()

    db.add(
        AuditLog(
            actor_user_id=admin_user.id,
            action="doctor_verification.approved",
            entity_type="doctor_profile",
            entity_id=doc.id,
            details={"verification_id": submission.id},
            ip_address=ip_address,
        )
    )
    db.commit()
    return get_doctor_detail_for_admin(db, doc.id)


def reject_doctor_verification(
    db: Session,
    admin_user: User,
    doctor_id: str,
    payload: AdminRejectRequest,
    *,
    ip_address: str | None = None,
) -> AdminDoctorDetailOut:
    doc = doc_repo.get_doctor_by_id(db, doctor_id)
    if doc is None:
        raise NotFoundError("Doctor profile not found")
    if doc.user_id == admin_user.id:
        raise AuthorizationError("Doctors cannot review their own verification")
    if doc.verification_status == "rejected" and doc_repo.get_latest_submitted_verification(db, doc.id) is None:
        raise BadRequestError("Doctor verification is already rejected with no pending submission")

    now = utcnow()
    submission = doc_repo.get_latest_submitted_verification(db, doc.id)
    if submission is not None:
        submission.status = "rejected"
        submission.reviewed_by_user_id = admin_user.id
        submission.reviewed_at = now
        submission.remarks = payload.reason
    else:
        submission = DoctorVerification(
            doctor_id=doc.id,
            reviewed_by_user_id=admin_user.id,
            status="rejected",
            remarks=payload.reason,
            reviewed_at=now,
        )
        db.add(submission)

    doc.verification_status = "rejected"
    db.flush()

    db.add(
        AuditLog(
            actor_user_id=admin_user.id,
            action="doctor_verification.rejected",
            entity_type="doctor_profile",
            entity_id=doc.id,
            details={"verification_id": submission.id, "reason": payload.reason},
            ip_address=ip_address,
        )
    )
    db.commit()
    return get_doctor_detail_for_admin(db, doc.id)
