"""Tests for patient reminder management CRUD, filtering, completion, and authorization."""
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select

from app import models as m
from app.core.security import create_access_token
from app.database.session import get_db
from app.main import app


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


def _register_and_login_patient(client, suffix: str):
    payload = {
        "full_name": f"Reminder Patient {suffix}",
        "email": f"reminder.pat.{suffix}@example.test",
        "phone": f"+91987670{suffix.zfill(4)[:4]}",
        "password": "PatientPass!2026",
        "date_of_birth": "1993-04-12",
        "gender": "female",
        "blood_group": "O+",
    }
    reg = client.post("/api/v1/auth/register", json=payload)
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200, login.text
    return reg.json(), {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_reminder_crud_all_categories_and_completion(client, db):
    pat_reg, headers = _register_and_login_patient(client, "0001")

    categories = [
        "medicine",
        "water",
        "walking",
        "running",
        "exercise",
        "sleep",
        "appointment",
        "medical_test",
        "custom",
    ]
    created_ids = []
    for idx, cat in enumerate(categories):
        resp = client.post(
            "/api/v1/patients/me/reminders",
            headers=headers,
            json={
                "title": f"Reminder {cat}",
                "description": f"Notes for {cat}",
                "category": cat,
                "reminder_date": "2026-12-28",
                "reminder_time": f"0{idx}:30:00",
                "repeat_type": "daily" if idx % 2 == 0 else "none",
            },
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["category"] == cat
        assert body["status"] == "pending"
        assert body["description"] == f"Notes for {cat}"
        created_ids.append(body["id"])

    # List all
    all_resp = client.get("/api/v1/patients/me/reminders", headers=headers)
    assert all_resp.status_code == 200
    assert len(all_resp.json()) == len(categories)

    # Filter by category
    med_resp = client.get("/api/v1/patients/me/reminders?category=medicine", headers=headers)
    assert med_resp.status_code == 200
    assert len(med_resp.json()) == 1
    assert med_resp.json()[0]["category"] == "medicine"

    # Get by ID
    target_id = created_ids[0]
    one_resp = client.get(f"/api/v1/patients/me/reminders/{target_id}", headers=headers)
    assert one_resp.status_code == 200
    assert one_resp.json()["id"] == target_id

    # Update
    upd_resp = client.put(
        f"/api/v1/patients/me/reminders/{target_id}",
        headers=headers,
        json={
            "title": "Updated Morning Medicine",
            "reminder_time": "09:15:00",
            "repeat_type": "weekly",
        },
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["title"] == "Updated Morning Medicine"
    assert upd_resp.json()["repeat_type"] == "weekly"

    # Mark completed
    comp_resp = client.put(f"/api/v1/patients/me/reminders/{target_id}/complete", headers=headers)
    assert comp_resp.status_code == 200
    assert comp_resp.json()["status"] == "completed"
    assert comp_resp.json()["completed_at"] is not None

    # Filter by status
    completed_list = client.get("/api/v1/patients/me/reminders?status=completed", headers=headers).json()
    pending_list = client.get("/api/v1/patients/me/reminders?status=pending", headers=headers).json()
    assert [r["id"] for r in completed_list] == [target_id]
    assert len(pending_list) == len(categories) - 1

    # Soft delete
    del_resp = client.delete(f"/api/v1/patients/me/reminders/{target_id}", headers=headers)
    assert del_resp.status_code == 204
    assert client.get(f"/api/v1/patients/me/reminders/{target_id}", headers=headers).status_code == 404

    row = db.get(m.Reminder, target_id)
    assert row is not None and row.deleted_at is not None

    audits = db.scalars(
        select(m.AuditLog.action).where(m.AuditLog.actor_user_id == pat_reg["user"]["id"])
    ).all()
    assert {"reminder.created", "reminder.updated", "reminder.completed", "reminder.deleted"} <= set(audits)


def test_reminder_authorization_validation_and_idor(client, make):
    assert client.get("/api/v1/patients/me/reminders").status_code == 401

    doc = make.doctor(status="verified")
    doc_tok, _ = create_access_token(doc.user_id, "doctor")
    doc_headers = {"Authorization": f"Bearer {doc_tok}"}
    assert client.get("/api/v1/patients/me/reminders", headers=doc_headers).status_code == 403

    _, headers_a = _register_and_login_patient(client, "0002")
    _, headers_b = _register_and_login_patient(client, "0003")

    # Validation error: invalid category
    bad = client.post(
        "/api/v1/patients/me/reminders",
        headers=headers_a,
        json={
            "title": "Bad Cat",
            "category": "unknown_cat",
            "reminder_date": "2026-12-28",
            "reminder_time": "08:00:00",
        },
    )
    assert bad.status_code == 422

    created = client.post(
        "/api/v1/patients/me/reminders",
        headers=headers_a,
        json={
            "title": "Drink Water",
            "category": "water",
            "reminder_date": "2026-12-28",
            "reminder_time": "10:00:00",
            "repeat_type": "daily",
        },
    )
    assert created.status_code == 201
    rid = created.json()["id"]

    # Patient B cannot read, update, complete, or delete Patient A's reminder
    assert client.get("/api/v1/patients/me/reminders", headers=headers_b).json() == []
    assert client.get(f"/api/v1/patients/me/reminders/{rid}", headers=headers_b).status_code == 404
    assert client.put(f"/api/v1/patients/me/reminders/{rid}", headers=headers_b, json={"title": "Hack"}).status_code == 404
    assert client.put(f"/api/v1/patients/me/reminders/{rid}/complete", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/patients/me/reminders/{rid}", headers=headers_b).status_code == 404


def test_openapi_includes_reminder_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    for expected in (
        "/api/v1/patients/me/reminders",
        "/api/v1/patients/me/reminders/{reminder_id}",
        "/api/v1/patients/me/reminders/{reminder_id}/complete",
    ):
        assert expected in paths
