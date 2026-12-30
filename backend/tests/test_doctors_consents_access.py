"""Comprehensive tests for doctor registration, verification, admin review, patient consent, and consented access."""
from datetime import date, timedelta

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select

from app import models as m
from app.core.security import create_access_token
from app.database.session import get_db
from app.main import app
from tests.conftest import add, utcnow


@pytest.fixture
def client(db):
    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()


def _doctor_payload(**overrides):
    base = {
        "full_name": "Dr. Kavita Rao",
        "email": "kavita.rao@example.test",
        "phone": "+919876540001",
        "password": "DoctorPass!2026",
        "specialization": "Cardiology",
        "qualifications": ["MBBS", "MD", "DM"],
        "experience_years": 9,
        "medical_council": "Karnataka Medical Council",
        "registration_number": "KMC-88421",
        "hospital_name": "HeartCare Institute",
        "hospital_address": "18 Cunningham Road, Bengaluru",
    }
    base.update(overrides)
    return base


def _register_and_login_doctor(client, **overrides):
    payload = _doctor_payload(**overrides)
    reg = client.post("/api/v1/doctors/register", json=payload)
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200, login.text
    return reg.json(), {"Authorization": f"Bearer {login.json()['access_token']}"}


def _register_and_login_patient(client, suffix: str):
    payload = {
        "full_name": f"Patient {suffix}",
        "email": f"consent.patient.{suffix}@example.test",
        "phone": f"+91987659{suffix.zfill(4)[:4]}",
        "password": "PatientPass!2026",
        "date_of_birth": "1992-07-10",
        "gender": "female",
        "blood_group": "A+",
        "address": "22 MG Road",
    }
    reg = client.post("/api/v1/auth/register", json=payload)
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200, login.text
    return reg.json(), {"Authorization": f"Bearer {login.json()['access_token']}"}


def _admin_headers(make):
    admin = make.user("admin")
    tok, _ = create_access_token(admin.id, "admin")
    return admin, {"Authorization": f"Bearer {tok}"}


# ---------------------------------------------------------------------------
# Doctor Registration & Profile
# ---------------------------------------------------------------------------

def test_doctor_registration_and_duplicate_checks(client, db):
    reg_body, doc_headers = _register_and_login_doctor(client)
    assert reg_body["user"]["role"] == "doctor"
    assert "password_hash" not in reg_body["user"]
    assert reg_body["profile"]["verification_status"] == "pending"
    assert reg_body["profile"]["medical_council"] == "Karnataka Medical Council"

    # Duplicate email -> 409
    assert (
        client.post(
            "/api/v1/doctors/register",
            json=_doctor_payload(phone="+919876540099", registration_number="KMC-99999"),
        ).status_code
        == 409
    )
    # Duplicate phone -> 409
    assert (
        client.post(
            "/api/v1/doctors/register",
            json=_doctor_payload(email="doc2@example.test", registration_number="KMC-99998"),
        ).status_code
        == 409
    )
    # Duplicate (medical_council, registration_number) -> 409
    assert (
        client.post(
            "/api/v1/doctors/register",
            json=_doctor_payload(email="doc3@example.test", phone="+919876540098"),
        ).status_code
        == 409
    )

    me = client.get("/api/v1/doctors/me", headers=doc_headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "Dr. Kavita Rao"

    upd = client.put(
        "/api/v1/doctors/me",
        headers=doc_headers,
        json={"specialization": "Interventional Cardiology", "experience_years": 10},
    )
    assert upd.status_code == 200
    assert upd.json()["specialization"] == "Interventional Cardiology"
    assert upd.json()["verification_status"] == "pending"

    audits = db.scalars(
        select(m.AuditLog.action).where(m.AuditLog.actor_user_id == reg_body["user"]["id"])
    ).all()
    assert {"doctor.registered", "doctor_profile.updated"} <= set(audits)


# ---------------------------------------------------------------------------
# Verification & Admin Approval / Rejection
# ---------------------------------------------------------------------------

def test_doctor_verification_admin_approve_reject_and_rbac(client, db, make):
    doc_reg, doc_headers = _register_and_login_doctor(
        client, email="verify.doc@example.test", phone="+919876540010", registration_number="KMC-1001"
    )
    doctor_id = doc_reg["profile"]["id"]
    _, pat_headers = _register_and_login_patient(client, "2001")
    admin_user, admin_headers = _admin_headers(make)

    # Reject URL in document_storage_key
    bad_key = client.post(
        "/api/v1/doctors/me/verification",
        headers=doc_headers,
        json={"document_storage_key": "https://public.example.com/cert.pdf"},
    )
    assert bad_key.status_code == 422

    # Valid verification submission
    sub = client.post(
        "/api/v1/doctors/me/verification",
        headers=doc_headers,
        json={
            "document_storage_key": "doctor-verifications/kmc-1001.pdf",
            "remarks": "Initial registration proof",
        },
    )
    assert sub.status_code == 201, sub.text
    assert sub.json()["status"] == "submitted"

    # Duplicate pending submission rejected
    dup_sub = client.post(
        "/api/v1/doctors/me/verification",
        headers=doc_headers,
        json={"document_storage_key": "doctor-verifications/kmc-1001-v2.pdf"},
    )
    assert dup_sub.status_code == 409

    # Non-admins cannot access admin endpoints
    assert client.get("/api/v1/admin/doctors/pending").status_code == 401
    assert client.get("/api/v1/admin/doctors/pending", headers=pat_headers).status_code == 403
    assert client.get("/api/v1/admin/doctors/pending", headers=doc_headers).status_code == 403
    assert client.post(f"/api/v1/admin/doctors/{doctor_id}/approve", headers=doc_headers).status_code == 403
    assert (
        client.post(
            f"/api/v1/admin/doctors/{doctor_id}/reject",
            headers=pat_headers,
            json={"reason": "Not allowed"},
        ).status_code
        == 403
    )

    # Admin lists pending doctors and inspects detail
    pending_list = client.get("/api/v1/admin/doctors/pending", headers=admin_headers)
    assert pending_list.status_code == 200
    assert any(item["doctor"]["id"] == doctor_id for item in pending_list.json())

    detail = client.get(f"/api/v1/admin/doctors/{doctor_id}", headers=admin_headers)
    assert detail.status_code == 200
    assert len(detail.json()["submissions"]) == 1

    # Admin rejects first
    rej = client.post(
        f"/api/v1/admin/doctors/{doctor_id}/reject",
        headers=admin_headers,
        json={"reason": "Blurry scan; please upload a clear certificate."},
    )
    assert rej.status_code == 200
    assert rej.json()["doctor"]["verification_status"] == "rejected"
    assert rej.json()["submissions"][0]["status"] == "rejected"
    assert rej.json()["submissions"][0]["reviewed_by_user_id"] == admin_user.id
    assert rej.json()["submissions"][0]["reviewed_at"] is not None

    # Doctor resubmits and admin approves
    resub = client.post(
        "/api/v1/doctors/me/verification",
        headers=doc_headers,
        json={"document_storage_key": "doctor-verifications/kmc-1001-clear.pdf"},
    )
    assert resub.status_code == 201

    app_resp = client.post(
        f"/api/v1/admin/doctors/{doctor_id}/approve",
        headers=admin_headers,
        json={"remarks": "Verified against submitted certificate."},
    )
    assert app_resp.status_code == 200
    assert app_resp.json()["doctor"]["verification_status"] == "verified"

    # Verified doctor cannot alter council/registration_number directly
    locked_upd = client.put(
        "/api/v1/doctors/me",
        headers=doc_headers,
        json={"registration_number": "KMC-TAMPER"},
    )
    assert locked_upd.status_code == 409

    # Doctor verification history reflects both submissions
    hist = client.get("/api/v1/doctors/me/verification", headers=doc_headers)
    assert hist.status_code == 200
    assert hist.json()["verification_status"] == "verified"
    assert len(hist.json()["submissions"]) == 2

    admin_audits = db.scalars(
        select(m.AuditLog.action).where(m.AuditLog.actor_user_id == admin_user.id)
    ).all()
    assert {"doctor_verification.rejected", "doctor_verification.approved"} <= set(admin_audits)


# ---------------------------------------------------------------------------
# Patient Consent & Authorized Doctor Access
# ---------------------------------------------------------------------------

def test_consent_lifecycle_and_authorized_doctor_access(client, db, make):
    # Create two doctors: one unverified, one verified
    unver_reg, unver_headers = _register_and_login_doctor(
        client, email="unver.doc@example.test", phone="+919876540020", registration_number="KMC-2001"
    )
    ver_reg, ver_headers = _register_and_login_doctor(
        client, email="ver.doc@example.test", phone="+919876540021", registration_number="KMC-2002"
    )
    _, admin_headers = _admin_headers(make)
    assert (
        client.post(
            f"/api/v1/admin/doctors/{ver_reg['profile']['id']}/approve", headers=admin_headers
        ).status_code
        == 200
    )

    pat_a_reg, pat_a_headers = _register_and_login_patient(client, "3001")
    pat_b_reg, pat_b_headers = _register_and_login_patient(client, "3002")
    pat_a_id = pat_a_reg["profile"]["id"]
    pat_b_id = pat_b_reg["profile"]["id"]
    ver_doc_id = ver_reg["profile"]["id"]
    unver_doc_id = unver_reg["profile"]["id"]

    # Seed clinical data for Patient A (history, allergy, reports, prescription, medication schedule)
    cond = add(db, m.MedicalCondition(name="Hypertension", icd10_code="I10"))
    allergy = add(db, m.Allergy(name="Sulfa Drugs", category="drug"))
    cat = db.scalar(select(m.ReportCategory).limit(1))

    assert (
        client.post(
            "/api/v1/patients/me/medical-history",
            headers=pat_a_headers,
            json={
                "condition_id": cond.id,
                "entry_type": "chronic_condition",
                "status": "active",
                "onset_on": "2022-01-10",
                "notes": "Controlled hypertension",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/patients/me/allergies",
            headers=pat_a_headers,
            json={"allergy_id": allergy.id, "severity": "moderate", "reaction": "Rash"},
        ).status_code
        == 201
    )
    rep_shared = add(
        db,
        m.MedicalReport(
            patient_id=pat_a_id,
            category_id=cat.id,
            uploaded_by_user_id=pat_a_reg["user"]["id"],
            title="Lipid Panel",
            storage_bucket="private",
            storage_key="reports/pat-a-lipid.pdf",
            original_filename="lipid.pdf",
            mime_type="application/pdf",
            file_size_bytes=2048,
            sha256=bytes(32),
        ),
    )
    rep_private = add(
        db,
        m.MedicalReport(
            patient_id=pat_a_id,
            category_id=cat.id,
            uploaded_by_user_id=pat_a_reg["user"]["id"],
            title="Private Psych Note",
            storage_bucket="private",
            storage_key="reports/pat-a-private.pdf",
            original_filename="private.pdf",
            mime_type="application/pdf",
            file_size_bytes=1024,
            sha256=bytes(32),
        ),
    )
    rx = add(
        db,
        m.Prescription(
            patient_id=pat_a_id,
            doctor_id=ver_doc_id,
            issued_at=utcnow(),
            status="active",
            items=[
                m.PrescriptionItem(
                    medicine_name="Amlodipine 5mg",
                    dosage="5mg",
                    frequency="once daily",
                    start_date=date(2025, 1, 1),
                )
            ],
        ),
    )
    assert rx.id is not None
    add(
        db,
        m.MedicationSchedule(
            patient_id=pat_a_id,
            medication_name="Amlodipine 5mg",
            dose="1 tablet",
            times_of_day=["08:00"],
            start_date=date(2025, 1, 1),
        ),
    )
    db.commit()

    # 1. Unverified doctor is denied on patient records endpoints
    assert client.get("/api/v1/doctors/me/patients", headers=unver_headers).status_code == 403
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_a_id}/medical-history", headers=unver_headers
        ).status_code
        == 403
    )

    # 2. Verified doctor without consent is denied and access attempt is logged
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_a_id}/medical-history", headers=ver_headers
        ).status_code
        == 403
    )
    denied_logs = db.scalars(
        select(m.ReportAccessLog).where(
            m.ReportAccessLog.patient_id == pat_a_id,
            m.ReportAccessLog.actor_user_id == ver_reg["user"]["id"],
            m.ReportAccessLog.allowed.is_(False),
        )
    ).all()
    assert len(denied_logs) == 1

    # 3. Patient cannot grant consent to unverified doctor; doctors cannot call consent endpoints
    assert (
        client.post(
            "/api/v1/patients/me/consents",
            headers=pat_a_headers,
            json={"doctor_id": unver_doc_id, "purpose": "Consult", "can_view_history": True},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/v1/patients/me/consents",
            headers=ver_headers,
            json={"doctor_id": ver_doc_id, "purpose": "Self", "can_view_history": True},
        ).status_code
        == 403
    )

    # 4. Patient can list verified doctors (excluding unverified doctor) and grant scoped consent
    ver_list = client.get("/api/v1/doctors/verified", headers=pat_a_headers)
    assert ver_list.status_code == 200
    ver_ids = [d["id"] for d in ver_list.json()]
    assert ver_doc_id in ver_ids and unver_doc_id not in ver_ids

    grant_resp = client.post(
        "/api/v1/patients/me/consents",
        headers=pat_a_headers,
        json={
            "doctor_id": ver_doc_id,
            "purpose": "Cardiology review",
            "can_view_history": True,
            "can_view_all_reports": False,
            "can_view_prescriptions": False,
            "report_ids": [rep_shared.id],
            "expires_in_days": 14,
        },
    )
    assert grant_resp.status_code == 201, grant_resp.text
    consent_id = grant_resp.json()["id"]
    assert grant_resp.json()["status"] == "active"
    assert grant_resp.json()["granted_report_ids"] == [rep_shared.id]

    # Duplicate active consent prevented
    assert (
        client.post(
            "/api/v1/patients/me/consents",
            headers=pat_a_headers,
            json={"doctor_id": ver_doc_id, "purpose": "Duplicate", "can_view_history": True},
        ).status_code
        == 409
    )

    # 5. Verified doctor can list consented patients and access permitted scope only
    pts = client.get("/api/v1/doctors/me/patients", headers=ver_headers)
    assert pts.status_code == 200
    assert [p["patient_id"] for p in pts.json()] == [pat_a_id]

    hist = client.get(
        f"/api/v1/doctors/me/patients/{pat_a_id}/medical-history", headers=ver_headers
    )
    assert hist.status_code == 200
    assert len(hist.json()) == 1 and hist.json()[0]["notes"] == "Controlled hypertension"

    algs = client.get(f"/api/v1/doctors/me/patients/{pat_a_id}/allergies", headers=ver_headers)
    assert algs.status_code == 200
    assert len(algs.json()) == 1 and algs.json()[0]["allergy"]["name"] == "Sulfa Drugs"

    # Reports: only rep_shared returned; rep_private denied
    reps = client.get(f"/api/v1/doctors/me/patients/{pat_a_id}/reports", headers=ver_headers)
    assert reps.status_code == 200
    assert [r["id"] for r in reps.json()] == [rep_shared.id]
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_a_id}/reports/{rep_shared.id}", headers=ver_headers
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_a_id}/reports/{rep_private.id}", headers=ver_headers
        ).status_code
        == 403
    )

    # Prescriptions/medications denied because can_view_prescriptions=False
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_a_id}/medications", headers=ver_headers
        ).status_code
        == 403
    )

    # Cross-patient access to Patient B denied even though doctor has consent for Patient A
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_b_id}/medical-history", headers=ver_headers
        ).status_code
        == 403
    )
    # Patient B cannot read or revoke Patient A's consent
    assert client.get(f"/api/v1/patients/me/consents/{consent_id}", headers=pat_b_headers).status_code == 404
    assert client.put(f"/api/v1/patients/me/consents/{consent_id}/revoke", headers=pat_b_headers).status_code == 404

    # 6. Revoke consent -> doctor access immediately blocked
    rev = client.put(f"/api/v1/patients/me/consents/{consent_id}/revoke", headers=pat_a_headers)
    assert rev.status_code == 200
    assert rev.json()["status"] == "revoked"
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_a_id}/medical-history", headers=ver_headers
        ).status_code
        == 403
    )

    # 7. Expired consent denied, and re-granting succeeds cleanly
    expired_row = add(
        db,
        m.PatientConsent(
            patient_id=pat_a_id,
            doctor_id=ver_doc_id,
            status="active",
            purpose="Expired test",
            can_view_history=True,
            can_view_all_reports=True,
            can_view_prescriptions=True,
            granted_at=utcnow() - timedelta(days=5),
            expires_at=utcnow() - timedelta(days=1),
        ),
    )
    db.commit()
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_a_id}/medical-history", headers=ver_headers
        ).status_code
        == 403
    )

    # Granting new full-scope consent automatically marks expired row 'expired' and allows medications
    new_grant = client.post(
        "/api/v1/patients/me/consents",
        headers=pat_a_headers,
        json={
            "doctor_id": ver_doc_id,
            "purpose": "Full medication & report follow-up",
            "can_view_history": True,
            "can_view_all_reports": True,
            "can_view_prescriptions": True,
        },
    )
    assert new_grant.status_code == 201
    db.refresh(expired_row)
    assert expired_row.status == "expired"

    meds = client.get(f"/api/v1/doctors/me/patients/{pat_a_id}/medications", headers=ver_headers)
    assert meds.status_code == 200
    assert len(meds.json()["prescriptions"]) == 1
    assert len(meds.json()["medication_schedules"]) == 1

    all_reps = client.get(f"/api/v1/doctors/me/patients/{pat_a_id}/reports", headers=ver_headers)
    assert all_reps.status_code == 200
    assert len(all_reps.json()) == 2

    # Confirm ReportAccessLog recorded both allowed and denied events
    logs = db.scalars(
        select(m.ReportAccessLog).where(m.ReportAccessLog.patient_id == pat_a_id)
    ).all()
    assert any(log.allowed is True for log in logs)
    assert any(log.allowed is False for log in logs)


def test_openapi_includes_doctor_admin_consent_and_access_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    for expected in (
        "/api/v1/doctors/register",
        "/api/v1/doctors/verified",
        "/api/v1/doctors/me",
        "/api/v1/doctors/me/verification",
        "/api/v1/doctors/me/patients",
        "/api/v1/doctors/me/patients/{patient_id}/medical-history",
        "/api/v1/doctors/me/patients/{patient_id}/allergies",
        "/api/v1/doctors/me/patients/{patient_id}/reports",
        "/api/v1/doctors/me/patients/{patient_id}/reports/{report_id}",
        "/api/v1/doctors/me/patients/{patient_id}/medications",
        "/api/v1/admin/doctors/pending",
        "/api/v1/admin/doctors/{doctor_id}",
        "/api/v1/admin/doctors/{doctor_id}/approve",
        "/api/v1/admin/doctors/{doctor_id}/reject",
        "/api/v1/patients/me/consents",
        "/api/v1/patients/me/consents/{consent_id}",
        "/api/v1/patients/me/consents/{consent_id}/revoke",
    ):
        assert expected in paths
