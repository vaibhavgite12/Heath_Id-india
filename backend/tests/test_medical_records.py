"""Comprehensive tests for emergency contacts, medical history, allergies, surgeries, hospitalizations, and vaccinations."""
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, text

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


def _create_patient_headers(client, suffix: str) -> tuple[dict[str, str], dict]:
    reg_payload = {
        "full_name": f"Patient {suffix}",
        "email": f"patient.{suffix}@example.test",
        "phone": f"+91987651{suffix.zfill(4)[:4]}",
        "password": "Medivault!Pass99",
        "date_of_birth": "1995-04-12",
        "gender": "other",
        "blood_group": "O+",
        "address": "10 Main Street",
    }
    reg = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": reg_payload["email"], "password": reg_payload["password"]},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, reg.json()


# ---------------------------------------------------------------------------
# Emergency Contacts
# ---------------------------------------------------------------------------

def test_emergency_contacts_crud_encryption_and_idor(client, db, make):
    headers_a, reg_a = _create_patient_headers(client, "1001")
    headers_b, _ = _create_patient_headers(client, "1002")

    # Unauthenticated access rejected
    assert client.get("/api/v1/patients/me/emergency-contacts").status_code == 401

    # Doctor role rejected
    doc = make.doctor()
    doc_tok, _ = create_access_token(doc.user_id, "doctor")
    assert (
        client.get(
            "/api/v1/patients/me/emergency-contacts",
            headers={"Authorization": f"Bearer {doc_tok}"},
        ).status_code
        == 403
    )

    # Create two contacts with different priorities
    r1 = client.post(
        "/api/v1/patients/me/emergency-contacts",
        headers=headers_a,
        json={
            "name": "Meera Nair",
            "relationship": "Mother",
            "phone": "+91 98765-43210",
            "priority": 2,
        },
    )
    assert r1.status_code == 201, r1.text
    c1 = r1.json()
    assert c1["relationship_to_patient"] == "Mother"
    assert c1["phone"] == "+919876543210"

    r2 = client.post(
        "/api/v1/patients/me/emergency-contacts",
        headers=headers_a,
        json={
            "name": "Ravi Nair",
            "relationship_to_patient": "Spouse",
            "phone": "+919876543211",
            "priority": 1,
        },
    )
    assert r2.status_code == 201
    c2 = r2.json()

    # Phone encrypted at rest
    raw_phone = db.scalar(
        text("SELECT phone FROM emergency_contacts WHERE id = :id"), {"id": c1["id"]}
    )
    assert b"9876543210" not in raw_phone

    # List returns ordered by priority
    listed = client.get("/api/v1/patients/me/emergency-contacts", headers=headers_a)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [c2["id"], c1["id"]]

    # Get single
    single = client.get(f"/api/v1/patients/me/emergency-contacts/{c1['id']}", headers=headers_a)
    assert single.status_code == 200
    assert single.json()["name"] == "Meera Nair"

    # Update
    upd = client.put(
        f"/api/v1/patients/me/emergency-contacts/{c1['id']}",
        headers=headers_a,
        json={"name": "Meera K. Nair", "phone": "+919876543299"},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Meera K. Nair"
    assert upd.json()["phone"] == "+919876543299"

    # Validation error
    bad = client.post(
        "/api/v1/patients/me/emergency-contacts",
        headers=headers_a,
        json={"name": "A", "relationship_to_patient": "X", "phone": "12", "priority": 0},
    )
    assert bad.status_code == 422

    # Cross-patient IDOR prevented on GET / PUT / DELETE
    assert client.get(f"/api/v1/patients/me/emergency-contacts/{c1['id']}", headers=headers_b).status_code == 404
    assert (
        client.put(
            f"/api/v1/patients/me/emergency-contacts/{c1['id']}",
            headers=headers_b,
            json={"name": "Hacked"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/patients/me/emergency-contacts/{c1['id']}", headers=headers_b).status_code == 404

    # Delete and verify soft-deleted
    dele = client.delete(f"/api/v1/patients/me/emergency-contacts/{c1['id']}", headers=headers_a)
    assert dele.status_code == 204
    assert client.get(f"/api/v1/patients/me/emergency-contacts/{c1['id']}", headers=headers_a).status_code == 404

    audits = db.scalars(
        select(m.AuditLog.action).where(m.AuditLog.actor_user_id == reg_a["user"]["id"])
    ).all()
    assert {"emergency_contact.created", "emergency_contact.updated", "emergency_contact.deleted"} <= set(audits)


# ---------------------------------------------------------------------------
# Medical History
# ---------------------------------------------------------------------------

def test_medical_history_crud_constraints_and_idor(client, db):
    headers_a, _ = _create_patient_headers(client, "1003")
    headers_b, _ = _create_patient_headers(client, "1004")

    cond = m.MedicalCondition(name="Type 2 Diabetes Mellitus", icd10_code="E11")
    db.add(cond)
    db.flush()

    # Nonexistent condition_id rejected without inventing rows
    missing_cond = client.post(
        "/api/v1/patients/me/medical-history",
        headers=headers_a,
        json={
            "condition_id": "00000000-0000-0000-0000-000000000000",
            "entry_type": "chronic_condition",
            "status": "active",
        },
    )
    assert missing_cond.status_code == 404

    # Invalid date ordering on create
    bad_dates = client.post(
        "/api/v1/patients/me/medical-history",
        headers=headers_a,
        json={
            "condition_id": cond.id,
            "entry_type": "disease",
            "status": "resolved",
            "onset_on": "2024-05-10",
            "resolved_on": "2024-01-01",
        },
    )
    assert bad_dates.status_code == 422

    # Valid create with condition and encrypted notes
    created = client.post(
        "/api/v1/patients/me/medical-history",
        headers=headers_a,
        json={
            "condition_id": cond.id,
            "entry_type": "chronic_condition",
            "status": "active",
            "onset_on": "2022-03-10",
            "notes": "Metformin 500mg daily",
        },
    )
    assert created.status_code == 201, created.text
    h1 = created.json()
    assert h1["condition"]["name"] == "Type 2 Diabetes Mellitus"
    assert h1["condition"]["icd10_code"] == "E11"
    assert h1["notes"] == "Metformin 500mg daily"

    raw_notes = db.scalar(
        text("SELECT notes FROM medical_history WHERE id = :id"), {"id": h1["id"]}
    )
    assert b"Metformin" not in raw_notes

    # Create medical_note without condition_id
    note_resp = client.post(
        "/api/v1/patients/me/medical-history",
        headers=headers_a,
        json={"entry_type": "medical_note", "status": "unknown", "notes": "Annual checkup normal"},
    )
    assert note_resp.status_code == 201

    assert len(client.get("/api/v1/patients/me/medical-history", headers=headers_a).json()) == 2
    assert client.get(f"/api/v1/patients/me/medical-history/{h1['id']}", headers=headers_a).status_code == 200

    # Partial update violating resolved_on < existing onset_on rejected cleanly
    bad_upd = client.put(
        f"/api/v1/patients/me/medical-history/{h1['id']}",
        headers=headers_a,
        json={"resolved_on": "2020-01-01"},
    )
    assert bad_upd.status_code == 400

    # Valid update
    upd = client.put(
        f"/api/v1/patients/me/medical-history/{h1['id']}",
        headers=headers_a,
        json={"status": "resolved", "resolved_on": "2025-01-15", "notes": "Diet controlled"},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "resolved"
    assert upd.json()["notes"] == "Diet controlled"

    # Cross-patient isolation
    assert client.get(f"/api/v1/patients/me/medical-history/{h1['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/patients/me/medical-history/{h1['id']}", headers=headers_b).status_code == 404

    # Delete
    assert client.delete(f"/api/v1/patients/me/medical-history/{h1['id']}", headers=headers_a).status_code == 204
    assert client.get(f"/api/v1/patients/me/medical-history/{h1['id']}", headers=headers_a).status_code == 404


# ---------------------------------------------------------------------------
# Allergies
# ---------------------------------------------------------------------------

def test_allergies_crud_duplicates_and_restore(client, db):
    headers_a, _ = _create_patient_headers(client, "1005")
    headers_b, _ = _create_patient_headers(client, "1006")

    allergy = m.Allergy(name="Penicillin", category="drug")
    db.add(allergy)
    db.flush()

    # Nonexistent allergy catalogue ID rejected
    missing = client.post(
        "/api/v1/patients/me/allergies",
        headers=headers_a,
        json={"allergy_id": "00000000-0000-0000-0000-000000000000", "severity": "mild"},
    )
    assert missing.status_code == 404

    created = client.post(
        "/api/v1/patients/me/allergies",
        headers=headers_a,
        json={
            "allergy_id": allergy.id,
            "severity": "severe",
            "reaction": "Anaphylactic rash",
            "noted_on": "2021-06-15",
        },
    )
    assert created.status_code == 201, created.text
    pa = created.json()
    assert pa["allergy"]["name"] == "Penicillin"
    assert pa["severity"] == "severe"

    # Duplicate active association rejected
    dup = client.post(
        "/api/v1/patients/me/allergies",
        headers=headers_a,
        json={"allergy_id": allergy.id, "severity": "mild"},
    )
    assert dup.status_code == 409

    # Accessible by either patient_allergy.id or catalogue allergy_id
    assert client.get(f"/api/v1/patients/me/allergies/{pa['id']}", headers=headers_a).status_code == 200
    assert client.get(f"/api/v1/patients/me/allergies/{allergy.id}", headers=headers_a).status_code == 200
    assert len(client.get("/api/v1/patients/me/allergies", headers=headers_a).json()) == 1

    # Update
    upd = client.put(
        f"/api/v1/patients/me/allergies/{allergy.id}",
        headers=headers_a,
        json={"severity": "moderate", "reaction": "Mild hives"},
    )
    assert upd.status_code == 200
    assert upd.json()["severity"] == "moderate"

    # Cross-patient blocked
    assert client.get(f"/api/v1/patients/me/allergies/{pa['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/patients/me/allergies/{pa['id']}", headers=headers_b).status_code == 404

    # Delete and re-associate cleanly without unique constraint collision
    assert client.delete(f"/api/v1/patients/me/allergies/{pa['id']}", headers=headers_a).status_code == 204
    assert client.get(f"/api/v1/patients/me/allergies/{pa['id']}", headers=headers_a).status_code == 404

    restored = client.post(
        "/api/v1/patients/me/allergies",
        headers=headers_a,
        json={"allergy_id": allergy.id, "severity": "mild", "reaction": "Reconfirmed"},
    )
    assert restored.status_code == 201
    assert restored.json()["severity"] == "mild"


# ---------------------------------------------------------------------------
# Surgeries
# ---------------------------------------------------------------------------

def test_surgeries_crud_and_idor(client, db):
    headers_a, _ = _create_patient_headers(client, "1007")
    headers_b, _ = _create_patient_headers(client, "1008")

    created = client.post(
        "/api/v1/patients/me/surgeries",
        headers=headers_a,
        json={
            "procedure_name": "Appendectomy",
            "performed_on": "2020-11-05",
            "hospital_name": "Metro Hospital",
            "surgeon_name": "Dr. Rao",
            "notes": "Smooth recovery",
        },
    )
    assert created.status_code == 201
    s1 = created.json()

    raw_notes = db.scalar(text("SELECT notes FROM surgeries WHERE id = :id"), {"id": s1["id"]})
    assert b"Smooth recovery" not in raw_notes

    assert len(client.get("/api/v1/patients/me/surgeries", headers=headers_a).json()) == 1
    assert client.get(f"/api/v1/patients/me/surgeries/{s1['id']}", headers=headers_a).status_code == 200

    upd = client.put(
        f"/api/v1/patients/me/surgeries/{s1['id']}",
        headers=headers_a,
        json={"surgeon_name": "Dr. S. Rao", "notes": "Scar healed"},
    )
    assert upd.status_code == 200
    assert upd.json()["surgeon_name"] == "Dr. S. Rao"

    assert client.get(f"/api/v1/patients/me/surgeries/{s1['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/patients/me/surgeries/{s1['id']}", headers=headers_a).status_code == 204
    assert client.get(f"/api/v1/patients/me/surgeries/{s1['id']}", headers=headers_a).status_code == 404


# ---------------------------------------------------------------------------
# Hospitalizations
# ---------------------------------------------------------------------------

def test_hospitalizations_crud_dates_and_idor(client, db):
    headers_a, _ = _create_patient_headers(client, "1009")
    headers_b, _ = _create_patient_headers(client, "1010")

    bad_dates = client.post(
        "/api/v1/patients/me/hospitalizations",
        headers=headers_a,
        json={
            "hospital_name": "General Hospital",
            "reason": "Observation",
            "admitted_on": "2024-04-10",
            "discharged_on": "2024-04-08",
        },
    )
    assert bad_dates.status_code == 422

    created = client.post(
        "/api/v1/patients/me/hospitalizations",
        headers=headers_a,
        json={
            "hospital_name": "Apollo Hospital",
            "reason": "Dengue fever",
            "admitted_on": "2024-04-10",
            "discharged_on": "2024-04-14",
            "notes": "IV fluids administered",
        },
    )
    assert created.status_code == 201
    h1 = created.json()

    raw_notes = db.scalar(text("SELECT notes FROM hospitalizations WHERE id = :id"), {"id": h1["id"]})
    assert b"IV fluids" not in raw_notes

    # Partial update invalid date range
    assert (
        client.put(
            f"/api/v1/patients/me/hospitalizations/{h1['id']}",
            headers=headers_a,
            json={"discharged_on": "2024-04-01"},
        ).status_code
        == 400
    )

    upd = client.put(
        f"/api/v1/patients/me/hospitalizations/{h1['id']}",
        headers=headers_a,
        json={"discharged_on": "2024-04-15", "notes": "Platelet count normalized"},
    )
    assert upd.status_code == 200
    assert upd.json()["discharged_on"] == "2024-04-15"

    assert len(client.get("/api/v1/patients/me/hospitalizations", headers=headers_a).json()) == 1
    assert client.get(f"/api/v1/patients/me/hospitalizations/{h1['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/patients/me/hospitalizations/{h1['id']}", headers=headers_a).status_code == 204
    assert client.get(f"/api/v1/patients/me/hospitalizations/{h1['id']}", headers=headers_a).status_code == 404


# ---------------------------------------------------------------------------
# Vaccinations
# ---------------------------------------------------------------------------

def test_vaccinations_crud_validation_and_idor(client):
    headers_a, _ = _create_patient_headers(client, "1011")
    headers_b, _ = _create_patient_headers(client, "1012")

    bad_vac = client.post(
        "/api/v1/patients/me/vaccinations",
        headers=headers_a,
        json={
            "vaccine_name": "Hepatitis B",
            "dose_number": 0,
            "administered_on": "2024-06-01",
            "next_due_on": "2024-05-01",
        },
    )
    assert bad_vac.status_code == 422

    created = client.post(
        "/api/v1/patients/me/vaccinations",
        headers=headers_a,
        json={
            "vaccine_name": "Hepatitis B",
            "dose_number": 1,
            "administered_on": "2024-06-01",
            "next_due_on": "2024-07-01",
            "provider": "City Clinic",
        },
    )
    assert created.status_code == 201
    v1 = created.json()

    assert (
        client.put(
            f"/api/v1/patients/me/vaccinations/{v1['id']}",
            headers=headers_a,
            json={"next_due_on": "2024-05-01"},
        ).status_code
        == 400
    )

    upd = client.put(
        f"/api/v1/patients/me/vaccinations/{v1['id']}",
        headers=headers_a,
        json={"dose_number": 2, "provider": "Metro Clinic"},
    )
    assert upd.status_code == 200
    assert upd.json()["dose_number"] == 2
    assert upd.json()["provider"] == "Metro Clinic"

    assert len(client.get("/api/v1/patients/me/vaccinations", headers=headers_a).json()) == 1
    assert client.get(f"/api/v1/patients/me/vaccinations/{v1['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/patients/me/vaccinations/{v1['id']}", headers=headers_a).status_code == 204
    assert client.get(f"/api/v1/patients/me/vaccinations/{v1['id']}", headers=headers_a).status_code == 404


def test_openapi_contains_all_six_clinical_modules(client):
    paths = client.get("/openapi.json").json()["paths"]
    for prefix in (
        "/api/v1/patients/me/emergency-contacts",
        "/api/v1/patients/me/medical-history",
        "/api/v1/patients/me/allergies",
        "/api/v1/patients/me/surgeries",
        "/api/v1/patients/me/hospitalizations",
        "/api/v1/patients/me/vaccinations",
    ):
        assert prefix in paths
        assert any(p.startswith(f"{prefix}/{{") for p in paths)
