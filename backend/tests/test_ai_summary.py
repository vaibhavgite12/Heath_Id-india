"""Tests for AI-powered medical report processing, summary generation, language support, and security."""
from io import BytesIO
import json

from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfWriter
import pytest
from sqlalchemy import select

from app import models as m
from app.core.config import get_settings
from app.core.security import create_access_token
from app.database.session import get_db
from app.main import app
from app.services.ai_provider import AIProviderError


def _make_valid_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


MIN_PDF = _make_valid_pdf()


def _make_valid_png() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (4, 4), color=(255, 255, 255)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def client(db, tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    get_settings.cache_clear()

    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()


def _register_and_login_patient(client, suffix: str):
    payload = {
        "full_name": f"AI Patient {suffix}",
        "email": f"ai.patient.{suffix}@example.test",
        "phone": f"+91987680{suffix.zfill(4)[:4]}",
        "password": "PatientPass!2026",
        "date_of_birth": "1991-02-14",
        "gender": "female",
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


def _upload_sample_report(client, headers, filename: str, blob: bytes, mime: str) -> str:
    cats = client.get("/api/v1/report-categories", headers=headers).json()
    resp = client.post(
        "/api/v1/patients/me/reports",
        headers=headers,
        data={"category_id": cats[0]["id"], "title": f"Report {filename}"},
        files={"file": (filename, blob, mime)},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_ai_summary_unconfigured_key_and_provider_failure(client, db, monkeypatch):
    _, headers = _register_and_login_patient(client, "0001")
    report_id = _upload_sample_report(client, headers, "cbc.pdf", MIN_PDF, "application/pdf")

    # 1. Missing AI_API_KEY -> 503 and failed analysis row recorded
    monkeypatch.setenv("AI_API_KEY", "")
    get_settings.cache_clear()
    try:
        r_unconf = client.post(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers=headers,
            json={"language": "en"},
        )
        assert r_unconf.status_code == 503
        assert "AI_API_KEY" in r_unconf.json()["detail"]

        # 2. Provider failure -> 502 and failed analysis row recorded
        monkeypatch.setenv("AI_API_KEY", "test-only-key")
        get_settings.cache_clear()

        def _boom(**_kwargs):
            raise AIProviderError("AI provider rejected the analysis request", status_code=502)

        monkeypatch.setattr("app.services.ai_summary_service.generate_report_summary", _boom)
        r_fail = client.post(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers=headers,
            json={"language": "en"},
        )
        assert r_fail.status_code == 502
    finally:
        monkeypatch.delenv("AI_API_KEY", raising=False)
        get_settings.cache_clear()

    failed_rows = db.scalars(
        select(m.AIAnalysis).where(m.AIAnalysis.report_id == report_id)
    ).all()
    assert len(failed_rows) == 2
    assert all(row.status == "failed" for row in failed_rows)


def test_ai_summary_english_pdf_and_marathi_image_with_gemini_mock(client, db, monkeypatch):
    pat_reg, headers = _register_and_login_patient(client, "0002")
    pdf_report_id = _upload_sample_report(client, headers, "blood.pdf", MIN_PDF, "application/pdf")
    img_report_id = _upload_sample_report(client, headers, "scan.png", _make_valid_png(), "image/png")

    en_json = {
        "report_overview": "Complete blood count showing hemoglobin and white cell counts.",
        "report_type": "Blood Test (CBC)",
        "important_parameters": [
            {
                "name": "Hemoglobin",
                "value": "13.8",
                "unit": "g/dL",
                "reference_range": "12.0 - 15.5",
                "status": "normal",
            },
            {
                "name": "Vitamin D",
                "value": "18.0",
                "unit": "ng/mL",
                "reference_range": "30 - 100",
                "status": "low",
            },
        ],
        "normal_values": ["Hemoglobin: 13.8 g/dL (normal)"],
        "abnormal_values": ["Vitamin D: 18.0 ng/mL (low)"],
        "reference_ranges": ["Hemoglobin: 12.0 - 15.5 g/dL", "Vitamin D: 30 - 100 ng/mL"],
        "simple_explanation": "Hemoglobin is within the typical range, while Vitamin D is below the reference range.",
        "questions_for_doctor": ["Should I repeat my Vitamin D test after a few months?"],
        "disclaimer": "Informational only. Please review with a qualified doctor.",
    }
    mr_json = {
        "report_overview": "हा रक्त तपासणी अहवाल हिमोग्लोबिन आणि जीवनसत्त्व ड दर्शवितो.",
        "report_type": "रक्त तपासणी (CBC)",
        "important_parameters": [
            {
                "name": "Hemoglobin",
                "value": "13.8",
                "unit": "g/dL",
                "reference_range": "12.0 - 15.5",
                "status": "normal",
            }
        ],
        "normal_values": ["Hemoglobin: 13.8 g/dL (सामान्य)"],
        "abnormal_values": [],
        "reference_ranges": ["Hemoglobin: 12.0 - 15.5 g/dL"],
        "simple_explanation": "हिमोग्लोबिनची पातळी संदर्भ मर्यादेत आहे.",
        "questions_for_doctor": ["पुढील तपासणी कधी करावी?"],
        "disclaimer": "हा सारांश केवळ माहितीसाठी आहे. कृपया डॉक्टरांचा सल्ला घ्या.",
    }

    captured_calls = []

    def _fake_gemini(*, prompt, content, **_kwargs):
        captured_calls.append((prompt, content.extraction_method))
        if "Marathi" in prompt:
            return json.dumps(mr_json)
        return json.dumps(en_json)

    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_API_KEY", "test-only-key")
    monkeypatch.setenv("AI_MODEL", "gemini-2.5-flash")
    get_settings.cache_clear()
    monkeypatch.setattr("app.services.ai_provider._call_gemini", _fake_gemini)

    try:
        r_en = client.post(
            f"/api/v1/patients/me/reports/{pdf_report_id}/ai-summary",
            headers=headers,
            json={"language": "en"},
        )
        assert r_en.status_code == 200, r_en.text
        body_en = r_en.json()
        assert body_en["language"] == "en"
        assert body_en["status"] == "completed"
        assert body_en["report_type"] == "Blood Test (CBC)"
        assert len(body_en["important_parameters"]) == 2
        assert len(body_en["abnormal_values"]) == 1
        assert "doctor" in body_en["disclaimer"].lower()

        # Retrieve persisted English summary
        r_get_en = client.get(
            f"/api/v1/patients/me/reports/{pdf_report_id}/ai-summary?language=en",
            headers=headers,
        )
        assert r_get_en.status_code == 200
        assert r_get_en.json()["id"] == body_en["id"]

        # Marathi summary on image report
        r_mr = client.post(
            f"/api/v1/patients/me/reports/{img_report_id}/ai-summary",
            headers=headers,
            json={"language": "mr"},
        )
        assert r_mr.status_code == 200, r_mr.text
        body_mr = r_mr.json()
        assert body_mr["language"] == "mr"
        assert body_mr["report_type"] == "रक्त तपासणी (CBC)"
        assert len(body_mr["questions_for_doctor"]) == 1

        # Language filter check
        assert (
            client.get(
                f"/api/v1/patients/me/reports/{img_report_id}/ai-summary?language=en",
                headers=headers,
            ).status_code
            == 404
        )
        assert (
            client.get(
                f"/api/v1/patients/me/reports/{img_report_id}/ai-summary?language=mr",
                headers=headers,
            ).status_code
            == 200
        )
    finally:
        monkeypatch.delenv("AI_PROVIDER", raising=False)
        monkeypatch.delenv("AI_API_KEY", raising=False)
        monkeypatch.delenv("AI_MODEL", raising=False)
        get_settings.cache_clear()

    assert captured_calls[0][1] == "multimodal_pdf"
    assert captured_calls[1][1] == "multimodal_image"

    params = db.scalars(
        select(m.AIAnalysisParameter).where(m.AIAnalysisParameter.analysis_id == body_en["id"])
    ).all()
    assert len(params) == 2

    logs = db.scalars(
        select(m.ReportAccessLog).where(
            m.ReportAccessLog.patient_id == pat_reg["profile"]["id"],
            m.ReportAccessLog.action == "analyze",
        )
    ).all()
    assert len(logs) == 2


def test_gemini_invalid_key_timeout_and_malformed_json(client, db, monkeypatch):
    import httpx

    _, headers = _register_and_login_patient(client, "0005")
    report_id = _upload_sample_report(client, headers, "err.pdf", MIN_PDF, "application/pdf")

    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_API_KEY", "invalid-key")
    get_settings.cache_clear()

    class _MockClient401:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def post(self, *_args, **_kwargs):
            return httpx.Response(401, json={"error": {"message": "API key not valid"}})

    monkeypatch.setattr("app.services.ai_provider.httpx.Client", _MockClient401)
    try:
        r_401 = client.post(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers=headers,
            json={"language": "en"},
        )
        assert r_401.status_code == 502
        assert "authentication failed" in r_401.json()["detail"].lower()

        class _MockClientTimeout(_MockClient401):
            def post(self, *_args, **_kwargs):
                raise httpx.TimeoutException("timed out")

        monkeypatch.setattr("app.services.ai_provider.httpx.Client", _MockClientTimeout)
        r_to = client.post(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers=headers,
            json={"language": "en"},
        )
        assert r_to.status_code == 504
        assert "timed out" in r_to.json()["detail"].lower()

        class _MockClientBadJson(_MockClient401):
            def post(self, *_args, **_kwargs):
                return httpx.Response(
                    200,
                    json={"candidates": [{"content": {"parts": [{"text": "not-json"}]}}]},
                )

        monkeypatch.setattr("app.services.ai_provider.httpx.Client", _MockClientBadJson)
        r_bad = client.post(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers=headers,
            json={"language": "en"},
        )
        assert r_bad.status_code == 502
    finally:
        monkeypatch.delenv("AI_PROVIDER", raising=False)
        monkeypatch.delenv("AI_API_KEY", raising=False)
        get_settings.cache_clear()

    failed = db.scalars(select(m.AIAnalysis).where(m.AIAnalysis.report_id == report_id)).all()
    assert len(failed) == 3
    assert all(row.status == "failed" for row in failed)


def test_ai_summary_authorization_and_idor(client, make):
    _, headers_a = _register_and_login_patient(client, "0003")
    _, headers_b = _register_and_login_patient(client, "0004")
    report_id = _upload_sample_report(client, headers_a, "private.pdf", MIN_PDF, "application/pdf")

    # Unauthenticated -> 401
    assert client.post(f"/api/v1/patients/me/reports/{report_id}/ai-summary").status_code == 401

    # Doctor role -> 403 on patient-only endpoint
    doc = make.doctor(status="verified")
    doc_tok, _ = create_access_token(doc.user_id, "doctor")
    assert (
        client.post(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers={"Authorization": f"Bearer {doc_tok}"},
        ).status_code
        == 403
    )

    # Patient B cannot generate or view Patient A's report summary -> 404
    assert (
        client.post(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/patients/me/reports/{report_id}/ai-summary",
            headers=headers_b,
        ).status_code
        == 404
    )


def test_openapi_includes_ai_summary_route(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/patients/me/reports/{report_id}/ai-summary" in paths
