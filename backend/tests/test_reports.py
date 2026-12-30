"""Comprehensive tests for report categories and medical report upload, view, download, and soft delete."""
import hashlib

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app import models as m
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.security import create_access_token
from app.core.storage import resolve_storage_path
from app.database.session import get_db
from app.main import app
from tests.conftest import add

MIN_PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
MIN_JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
MIN_PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x00IEND\xaeB`\x82"


@pytest.fixture
def client(db, tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))

    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c
    finally:
        app.dependency_overrides.clear()


def _register_and_login_patient(client, suffix: str):
    payload = {
        "full_name": f"Report Patient {suffix}",
        "email": f"report.patient.{suffix}@example.test",
        "phone": f"+91987660{suffix.zfill(4)[:4]}",
        "password": "PatientPass!2026",
        "date_of_birth": "1994-03-12",
        "gender": "male",
        "blood_group": "B+",
    }
    reg = client.post("/api/v1/auth/register", json=payload)
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200, login.text
    return reg.json(), {"Authorization": f"Bearer {login.json()['access_token']}"}


def _register_and_login_doctor(client, suffix: str, *, verified: bool = False, admin_user=None):
    payload = {
        "full_name": f"Dr. Report {suffix}",
        "email": f"report.doc.{suffix}@example.test",
        "phone": f"+91987661{suffix.zfill(4)[:4]}",
        "password": "DoctorPass!2026",
        "specialization": "Internal Medicine",
        "qualifications": ["MBBS", "MD"],
        "experience_years": 6,
        "medical_council": "Test Medical Council",
        "registration_number": f"TMC-REP-{suffix}",
    }
    reg = client.post("/api/v1/doctors/register", json=payload)
    assert reg.status_code == 201, reg.text
    if verified:
        assert admin_user is not None
        tok, _ = create_access_token(admin_user.id, "admin")
        resp = client.post(
            f"/api/v1/admin/doctors/{reg.json()['profile']['id']}/approve",
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert resp.status_code == 200, resp.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200, login.text
    return reg.json(), {"Authorization": f"Bearer {login.json()['access_token']}"}


def _first_category_id(client, headers) -> str:
    resp = client.get("/api/v1/report-categories", headers=headers)
    assert resp.status_code == 200, resp.text
    cats = resp.json()
    assert len(cats) >= 1
    return cats[0]["id"]


def test_list_report_categories(client):
    assert client.get("/api/v1/report-categories").status_code == 401
    _, headers = _register_and_login_patient(client, "0001")
    resp = client.get("/api/v1/report-categories", headers=headers)
    assert resp.status_code == 200
    names = [c["name"] for c in resp.json()]
    assert len(names) == len(set(names))
    assert "Blood Test" in names


def test_upload_valid_pdf_and_images_without_exposing_storage_paths(client, db, tmp_path):
    pat_reg, headers = _register_and_login_patient(client, "0002")
    cat_id = _first_category_id(client, headers)

    samples = [
        ("../../evil/../blood.pdf", "application/pdf", MIN_PDF, "Blood Test PDF"),
        ("scan.jpg", "image/jpeg", MIN_JPEG, "Chest Scan JPG"),
        ("xray.jpeg", "image/jpeg", MIN_JPEG, "X-Ray JPEG"),
        ("chart.png", "image/png", MIN_PNG, "ECG Chart PNG"),
    ]
    for fname, ctype, blob, title in samples:
        resp = client.post(
            "/api/v1/patients/me/reports",
            headers=headers,
            data={
                "category_id": cat_id,
                "title": title,
                "description": f"Notes for {title}",
                "report_date": "2025-11-01",
            },
            files={"file": (fname, blob, ctype)},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["title"] == title
        assert body["description"] == f"Notes for {title}"
        assert body["mime_type"] == ctype
        assert body["file_size_bytes"] == len(blob)
        assert body["status"] == "available"
        assert body["category"]["id"] == cat_id
        # Must not leak private storage paths/keys
        assert "storage_key" not in body
        assert "storage_bucket" not in body
        assert str(tmp_path) not in str(body)
        # Original filename sanitized
        assert ".." not in body["original_filename"]
        assert "/" not in body["original_filename"]

        row = db.get(m.MedicalReport, body["id"])
        assert row is not None
        assert row.sha256 == hashlib.sha256(blob).digest()
        stored_path = tmp_path / row.storage_key
        assert stored_path.exists()
        assert stored_path.read_bytes() == blob
        assert "evil" not in row.storage_key

    listed = client.get("/api/v1/patients/me/reports", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 4

    audits = db.scalars(
        select(m.AuditLog.action).where(m.AuditLog.actor_user_id == pat_reg["user"]["id"])
    ).all()
    assert audits.count("medical_report.uploaded") == 4


def test_upload_rejects_invalid_types_signatures_sizes_and_bad_metadata(client, monkeypatch):
    _, headers = _register_and_login_patient(client, "0003")
    cat_id = _first_category_id(client, headers)

    # Disallowed extension
    r = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cat_id, "title": "Bad Ext"},
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert r.status_code == 400

    # Extension / MIME mismatch
    r = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cat_id, "title": "MIME Mismatch"},
        files={"file": ("fake.pdf", MIN_PNG, "image/png")},
    )
    assert r.status_code == 400

    # Fake signature (plain text disguised as PDF)
    r = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cat_id, "title": "Bad Signature"},
        files={"file": ("fake.pdf", b"not really a pdf", "application/pdf")},
    )
    assert r.status_code == 400

    # Empty file
    r = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cat_id, "title": "Empty File"},
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert r.status_code == 400

    # Oversized file
    monkeypatch.setattr(get_settings(), "max_upload_size_bytes", 16)
    r = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cat_id, "title": "Too Big"},
        files={"file": ("big.pdf", MIN_PDF, "application/pdf")},
    )
    assert r.status_code == 400
    assert "maximum allowed size" in r.json()["detail"].lower()

    monkeypatch.setattr(get_settings(), "max_upload_size_bytes", 10 * 1024 * 1024)
    # Missing category
    r = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": "00000000-0000-0000-0000-000000000000", "title": "No Cat"},
        files={"file": ("ok.pdf", MIN_PDF, "application/pdf")},
    )
    assert r.status_code == 404

    # Future report date
    r = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cat_id, "title": "Future", "report_date": "2999-01-01"},
        files={"file": ("ok.pdf", MIN_PDF, "application/pdf")},
    )
    assert r.status_code == 400


def test_patient_ownership_download_and_soft_delete(client, db, tmp_path):
    pat_a, headers_a = _register_and_login_patient(client, "0004")
    _, headers_b = _register_and_login_patient(client, "0005")
    cat_id = _first_category_id(client, headers_a)

    up = client.post(
        "/api/v1/patients/me/reports",
        headers=headers_a,
        data={"category_id": cat_id, "title": "Owner Report"},
        files={"file": ("owner.pdf", MIN_PDF, "application/pdf")},
    )
    assert up.status_code == 201
    report_id = up.json()["id"]

    # Patient B cannot view, download, or delete Patient A's report
    assert client.get("/api/v1/patients/me/reports", headers=headers_b).json() == []
    assert client.get(f"/api/v1/patients/me/reports/{report_id}", headers=headers_b).status_code == 404
    assert (
        client.get(f"/api/v1/patients/me/reports/{report_id}/download", headers=headers_b).status_code
        == 404
    )
    assert client.delete(f"/api/v1/patients/me/reports/{report_id}", headers=headers_b).status_code == 404

    # Patient A can view details and download
    det = client.get(f"/api/v1/patients/me/reports/{report_id}", headers=headers_a)
    assert det.status_code == 200 and det.json()["id"] == report_id

    dl = client.get(f"/api/v1/patients/me/reports/{report_id}/download", headers=headers_a)
    assert dl.status_code == 200
    assert dl.content == MIN_PDF
    assert dl.headers.get("x-content-type-options") == "nosniff"
    assert "attachment" in dl.headers.get("content-disposition", "").lower()

    logs = db.scalars(
        select(m.ReportAccessLog).where(
            m.ReportAccessLog.report_id == report_id,
            m.ReportAccessLog.actor_user_id == pat_a["user"]["id"],
            m.ReportAccessLog.action == "download",
            m.ReportAccessLog.allowed.is_(True),
        )
    ).all()
    assert len(logs) == 1

    # Soft delete keeps DB row & physical file, hides from API
    row = db.get(m.MedicalReport, report_id)
    stored_path = tmp_path / row.storage_key
    assert client.delete(f"/api/v1/patients/me/reports/{report_id}", headers=headers_a).status_code == 204
    db.refresh(row)
    assert row.deleted_at is not None
    assert stored_path.exists()
    assert client.get(f"/api/v1/patients/me/reports/{report_id}", headers=headers_a).status_code == 404
    assert (
        client.get(f"/api/v1/patients/me/reports/{report_id}/download", headers=headers_a).status_code
        == 404
    )
    assert client.delete(f"/api/v1/patients/me/reports/{report_id}", headers=headers_a).status_code == 404


def test_doctor_consent_download_and_access_logging(client, db, make):
    admin = make.user("admin")
    _, unver_headers = _register_and_login_doctor(client, "0001", verified=False)
    ver_doc, ver_headers = _register_and_login_doctor(client, "0002", verified=True, admin_user=admin)
    pat_reg, pat_headers = _register_and_login_patient(client, "0006")
    pat_id = pat_reg["profile"]["id"]
    cat_id = _first_category_id(client, pat_headers)

    shared_id = client.post(
        "/api/v1/patients/me/reports",
        headers=pat_headers,
        data={"category_id": cat_id, "title": "Shared Report"},
        files={"file": ("shared.pdf", MIN_PDF, "application/pdf")},
    ).json()["id"]
    private_id = client.post(
        "/api/v1/patients/me/reports",
        headers=pat_headers,
        data={"category_id": cat_id, "title": "Private Report"},
        files={"file": ("private.png", MIN_PNG, "image/png")},
    ).json()["id"]

    # Unverified doctor -> 403
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_id}/reports/{shared_id}/download",
            headers=unver_headers,
        ).status_code
        == 403
    )
    # Verified doctor without consent -> 403
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_id}/reports/{shared_id}/download",
            headers=ver_headers,
        ).status_code
        == 403
    )

    # Grant report-specific consent for shared_id only
    grant = client.post(
        "/api/v1/patients/me/consents",
        headers=pat_headers,
        json={
            "doctor_id": ver_doc["profile"]["id"],
            "purpose": "Review blood report",
            "can_view_all_reports": False,
            "report_ids": [shared_id],
            "expires_in_days": 7,
        },
    )
    assert grant.status_code == 201
    consent_id = grant.json()["id"]

    ok_dl = client.get(
        f"/api/v1/doctors/me/patients/{pat_id}/reports/{shared_id}/download",
        headers=ver_headers,
    )
    assert ok_dl.status_code == 200
    assert ok_dl.content == MIN_PDF
    assert ok_dl.headers.get("x-content-type-options") == "nosniff"

    # Non-granted report denied -> 403
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_id}/reports/{private_id}/download",
            headers=ver_headers,
        ).status_code
        == 403
    )

    # Revoked consent blocks download immediately
    assert client.put(f"/api/v1/patients/me/consents/{consent_id}/revoke", headers=pat_headers).status_code == 200
    assert (
        client.get(
            f"/api/v1/doctors/me/patients/{pat_id}/reports/{shared_id}/download",
            headers=ver_headers,
        ).status_code
        == 403
    )

    logs = db.scalars(
        select(m.ReportAccessLog).where(
            m.ReportAccessLog.patient_id == pat_id,
            m.ReportAccessLog.actor_user_id == ver_doc["user"]["id"],
            m.ReportAccessLog.action == "download",
        )
    ).all()
    assert any(l.allowed is True and l.report_id == shared_id for l in logs)
    assert any(l.allowed is False and l.report_id == private_id for l in logs)


def test_missing_file_path_traversal_and_db_error_cleanup(client, db, tmp_path, monkeypatch):
    # Path traversal blocked in storage helper
    for bad_key in ("../secret.pdf", "reports/a/../../secret.pdf", "/etc/passwd", "https://evil/x.pdf", "a\\b.pdf"):
        with pytest.raises(NotFoundError):
            resolve_storage_path(bad_key)

    pat_reg, headers = _register_and_login_patient(client, "0007")
    cat = db.scalar(select(m.ReportCategory).limit(1))
    missing = add(
        db,
        m.MedicalReport(
            patient_id=pat_reg["profile"]["id"],
            category_id=cat.id,
            uploaded_by_user_id=pat_reg["user"]["id"],
            title="Missing On Disk",
            storage_bucket="local_private",
            storage_key="reports/missing/does-not-exist.pdf",
            original_filename="missing.pdf",
            mime_type="application/pdf",
            file_size_bytes=len(MIN_PDF),
            sha256=bytes(32),
            status="available",
        ),
    )
    db.commit()

    resp = client.get(f"/api/v1/patients/me/reports/{missing.id}/download", headers=headers)
    assert resp.status_code == 404

    # Simulate DB error on commit -> safe 500 and uploaded file cleaned up
    orig_commit = db.commit

    def _boom():
        raise SQLAlchemyError("simulated failure")

    monkeypatch.setattr(db, "commit", _boom)
    err_resp = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cat.id, "title": "Should Rollback"},
        files={"file": ("rollback.pdf", MIN_PDF, "application/pdf")},
    )
    monkeypatch.setattr(db, "commit", orig_commit)
    assert err_resp.status_code == 500
    assert list(tmp_path.rglob("*.pdf")) == []


def test_openapi_includes_report_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    for expected in (
        "/api/v1/report-categories",
        "/api/v1/patients/me/reports",
        "/api/v1/patients/me/reports/{report_id}",
        "/api/v1/patients/me/reports/{report_id}/download",
        "/api/v1/doctors/me/patients/{patient_id}/reports/{report_id}/download",
    ):
        assert expected in paths
