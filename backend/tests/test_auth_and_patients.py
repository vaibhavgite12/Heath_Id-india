"""Comprehensive tests for patient registration, JWT auth, RBAC, and patient profile APIs."""
from datetime import timedelta

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, text

from app import models as m
from app.core.security import (
    InvalidTokenError,
    TokenExpiredError,
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token,
    verify_password,
)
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


def _register_payload(**overrides):
    base = {
        "full_name": "Priya Nair",
        "email": "priya.nair@example.test",
        "phone": "+919876500001",
        "password": "Medivault!Pass99",
        "date_of_birth": "1994-08-21",
        "gender": "female",
        "blood_group": "B+",
        "address": "14 Residency Road, Kochi",
    }
    base.update(overrides)
    return base


def _register_and_login(client, **overrides):
    payload = _register_payload(**overrides)
    reg_resp = client.post("/api/v1/auth/register", json=payload)
    assert reg_resp.status_code == 201, reg_resp.text
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login_resp.status_code == 200, login_resp.text
    return reg_resp.json(), login_resp.json()


def test_patient_registration_success(client, db):
    payload = _register_payload(email="  Priya.Upper@Example.TEST  ")
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 201

    body = resp.json()
    assert body["message"] == "Patient registered successfully"
    assert body["user"]["email"] == "priya.upper@example.test"
    assert body["user"]["phone"] == "+919876500001"
    assert body["user"]["role"] == "patient"
    assert body["user"]["status"] == "active"
    assert "password_hash" not in body["user"]
    assert "password" not in body["user"]

    profile = body["profile"]
    assert profile["medical_id"].startswith("MV-")
    assert len(profile["medical_id"]) == 13
    assert profile["full_name"] == "Priya Nair"
    assert profile["blood_group"] == "B+"
    assert profile["address"] == "14 Residency Road, Kochi"

    db_user = db.scalar(select(m.User).where(m.User.id == body["user"]["id"]))
    assert db_user is not None
    assert db_user.password_hash.startswith("$argon2id$")
    assert verify_password(db_user.password_hash, payload["password"])

    raw_addr = db.scalar(
        text("SELECT address FROM patient_profiles WHERE id = :pid"),
        {"pid": profile["id"]},
    )
    assert b"Residency Road" not in raw_addr


def test_duplicate_email_registration_rejected(client, db):
    resp1 = client.post("/api/v1/auth/register", json=_register_payload())
    assert resp1.status_code == 201

    resp2 = client.post(
        "/api/v1/auth/register",
        json=_register_payload(email="PRIYA.NAIR@example.test", phone="+919876500099"),
    )
    assert resp2.status_code == 409
    assert "email" in resp2.json()["detail"].lower()

    # Ensure no orphan second user was created.
    users = db.scalars(select(m.User).where(m.User.phone == "+919876500099")).all()
    assert users == []


def test_duplicate_phone_registration_rejected(client, db):
    resp1 = client.post("/api/v1/auth/register", json=_register_payload())
    assert resp1.status_code == 201

    resp2 = client.post(
        "/api/v1/auth/register",
        json=_register_payload(email="other.person@example.test", phone="+91 98765-00001"),
    )
    assert resp2.status_code == 409
    assert "phone" in resp2.json()["detail"].lower()

    users = db.scalars(select(m.User).where(m.User.email == "other.person@example.test")).all()
    assert users == []


@pytest.mark.parametrize(
    "bad_fields",
    [
        {"email": "not-an-email"},
        {"password": "weak"},
        {"password": "alllowercase1!"},
        {"password": "NoSpecialChar1"},
        {"phone": "123"},
        {"date_of_birth": "2099-01-01"},
        {"gender": "invalid_gender"},
    ],
)
def test_registration_validation_errors(client, bad_fields):
    payload = _register_payload(**bad_fields)
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 422


def test_registration_missing_required_fields(client):
    resp = client.post("/api/v1/auth/register", json={"email": "incomplete@example.test"})
    assert resp.status_code == 422


def test_password_hashing_verification():
    hashed = hash_password("MySecure#Pass42")
    assert hashed.startswith("$argon2id$")
    assert verify_password(hashed, "MySecure#Pass42")
    assert not verify_password(hashed, "Wrong#Pass42")


def test_login_success_and_jwt_claims(client, db):
    reg_body, login_body = _register_and_login(client)
    assert login_body["token_type"] == "bearer"
    assert login_body["expires_in"] > 0
    assert login_body["user"]["id"] == reg_body["user"]["id"]
    assert "password_hash" not in login_body["user"]

    claims = decode_access_token(login_body["access_token"])
    assert claims["sub"] == reg_body["user"]["id"]
    assert claims["role"] == "patient"
    assert claims["type"] == "access"

    stored_refresh = db.scalar(
        select(m.RefreshToken).where(
            m.RefreshToken.token_hash == hash_token(login_body["refresh_token"])
        )
    )
    assert stored_refresh is not None
    assert stored_refresh.revoked_at is None


def test_login_incorrect_password_and_lockout(client, db):
    payload = _register_payload(email="locktest@example.test", phone="+919876500002")
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201

    for _ in range(4):
        bad = client.post(
            "/api/v1/auth/login",
            json={"email": payload["email"], "password": "WrongPassword!1"},
        )
        assert bad.status_code == 401

    # 5th failed attempt triggers temporary lockout.
    fifth = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": "WrongPassword!1"},
    )
    assert fifth.status_code == 401

    # Even with correct password, locked user cannot log in until lockout expires.
    locked = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert locked.status_code == 401
    assert "locked" in locked.json()["detail"].lower()


def test_jwt_token_validation_expired_and_invalid(client):
    token, expires_in = create_access_token("user-123", "patient")
    assert expires_in > 0
    assert decode_access_token(token)["sub"] == "user-123"

    expired_token, _ = create_access_token(
        "user-123", "patient", expires_delta=timedelta(seconds=-5)
    )
    with pytest.raises(TokenExpiredError):
        decode_access_token(expired_token)

    with pytest.raises(InvalidTokenError):
        decode_access_token("not.a.valid.jwt")

    resp_expired = client.get(
        "/api/v1/patients/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert resp_expired.status_code == 401
    assert "expired" in resp_expired.json()["detail"].lower()

    resp_bad = client.get(
        "/api/v1/patients/me", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert resp_bad.status_code == 401


def test_refresh_token_rotation_and_reuse_detection(client):
    _, login_body = _register_and_login(
        client, email="refresh@example.test", phone="+919876500003"
    )
    first_refresh = login_body["refresh_token"]

    r1 = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert r1.status_code == 200
    rotated = r1.json()
    assert rotated["refresh_token"] != first_refresh

    # Reusing the old refresh token fails and revokes the family.
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert reuse.status_code == 401

    # Rotated token from the compromised family is now also revoked.
    after_reuse = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": rotated["refresh_token"]}
    )
    assert after_reuse.status_code == 401


def test_protected_endpoints_and_profile_update(client):
    # Unauthenticated requests fail.
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/patients/me").status_code == 401
    assert client.put("/api/v1/patients/me", json={"full_name": "Nope"}).status_code == 401

    reg_body, login_body = _register_and_login(
        client, email="profile@example.test", phone="+919876500004"
    )
    headers = {"Authorization": f"Bearer {login_body['access_token']}"}

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["user"]["id"] == reg_body["user"]["id"]
    assert "own_record:read" in me_resp.json()["permissions"]
    assert me_resp.json()["patient_profile"]["medical_id"] == reg_body["profile"]["medical_id"]

    p_resp = client.get("/api/v1/patients/me", headers=headers)
    assert p_resp.status_code == 200
    assert p_resp.json()["full_name"] == "Priya Nair"

    upd_resp = client.put(
        "/api/v1/patients/me",
        headers=headers,
        json={
            "full_name": "Priya Nair Menon",
            "phone": "+919876500044",
            "blood_group": "AB+",
            "address": "88 Park Street, Kochi",
        },
    )
    assert upd_resp.status_code == 200
    updated = upd_resp.json()
    assert updated["full_name"] == "Priya Nair Menon"
    assert updated["phone"] == "+919876500044"
    assert updated["blood_group"] == "AB+"
    assert updated["address"] == "88 Park Street, Kochi"
    assert updated["medical_id"] == reg_body["profile"]["medical_id"]


def test_patient_isolation_and_role_based_access(client, make):
    _, login_a = _register_and_login(
        client, email="patient.a@example.test", phone="+919876500010", full_name="Patient Alpha"
    )
    _, login_b = _register_and_login(
        client, email="patient.b@example.test", phone="+919876500011", full_name="Patient Beta"
    )

    headers_a = {"Authorization": f"Bearer {login_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {login_b['access_token']}"}

    # Patient A cannot overwrite phone with Patient B's phone.
    dup_phone = client.put(
        "/api/v1/patients/me",
        headers=headers_a,
        json={"phone": "+919876500011"},
    )
    assert dup_phone.status_code == 409

    # Updating Patient A does not affect Patient B.
    client.put("/api/v1/patients/me", headers=headers_a, json={"full_name": "Alpha Changed"})
    beta = client.get("/api/v1/patients/me", headers=headers_b).json()
    assert beta["full_name"] == "Patient Beta"
    assert beta["email"] == "patient.b@example.test"

    # A doctor user cannot access patient-only profile endpoints.
    doctor = make.doctor()
    doc_token, _ = create_access_token(doctor.user_id, "doctor")
    doc_resp = client.get(
        "/api/v1/patients/me", headers={"Authorization": f"Bearer {doc_token}"}
    )
    assert doc_resp.status_code == 403


def test_openapi_swagger_docs_include_auth_and_patient_routes(client):
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    for expected in (
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/me",
        "/api/v1/patients/me",
        "/health",
        "/health/db",
    ):
        assert expected in paths
