from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app import models as m
from app.core.security import hash_password, new_token, verify_password
from app.database.session import get_db
from app.main import app
from app.services.access import authorize_doctor_access
from tests.conftest import add, utcnow


def rejected(db, action):
    with pytest.raises((IntegrityError, DBAPIError)):
        with db.begin_nested():
            action()
            db.flush()


def test_connection_and_utc(db):
    assert db.scalar(text("SELECT 1")) == 1
    assert db.scalar(text("SELECT @@session.time_zone")) == "+00:00"


def test_all_tables_and_views_exist(engine):
    insp = inspect(engine)
    assert set(m.Base.metadata.tables) <= set(insp.get_table_names())
    assert len(m.Base.metadata.tables) == 42
    assert len(insp.get_view_names()) == 3


def test_foreign_key_rejects_orphan(db):
    rejected(db, lambda: db.add(m.Surgery(patient_id="0" * 36, procedure_name="x")))


def test_unique_email_is_case_insensitive(db, make):
    u = make.user("patient")
    rejected(db, lambda: db.add(m.User(role_id=u.role_id, email=u.email.upper(), password_hash="x")))


def test_unique_medical_id(db, make):
    p = make.patient()
    rejected(db, lambda: make.patient(medical_id=p.medical_id))


def test_user_role_and_permissions(db, make):
    u = make.user("doctor")
    codes = {p.code for p in u.role.permissions}
    assert "prescription:write" in codes and "user:manage" not in codes
    rejected(db, lambda: db.execute(text("DELETE FROM roles WHERE id=:i"), {"i": u.role_id}))


def test_passwords_and_tokens_are_hashed(db, make):
    h = hash_password("correct horse")
    assert h.startswith("$argon2id$") and verify_password(h, "correct horse") and not verify_password(h, "no")
    raw, digest = new_token()
    t = add(db, m.PasswordResetToken(user_id=make.user("patient").id, token_hash=digest, expires_at=utcnow()))
    assert len(t.token_hash) == 32 and raw.encode() != t.token_hash


def test_sensitive_field_is_encrypted_at_rest(db, make):
    p = make.patient(address="12 Test Street")
    raw = db.scalar(text("SELECT address FROM patient_profiles WHERE id=:i"), {"i": p.id})
    assert b"Test Street" not in raw
    db.expire(p)
    assert p.address == "12 Test Street"


def test_consent_controls_access_and_is_logged(db, make):
    p, d = make.patient(), make.doctor()
    ask = lambda: authorize_doctor_access(db, actor_user_id=d.user_id, patient_id=p.id, resource="history")
    assert not ask()
    c = make.consent(p, d, can_view_history=True)
    assert ask()
    assert db.scalar(text("SELECT COUNT(*) FROM v_active_consents WHERE consent_id=:i"), {"i": c.id}) == 1
    c.status, c.revoked_at = "revoked", utcnow()
    db.flush()
    assert not ask()
    assert db.scalar(select(func.count()).select_from(m.ReportAccessLog)
                     .where(m.ReportAccessLog.patient_id == p.id)) == 3


def test_expired_consent_and_unverified_doctor_are_denied(db, make):
    p = make.patient()
    old, unverified = make.doctor(), make.doctor(status="pending")
    make.consent(p, old, can_view_history=True, granted_at=utcnow() - timedelta(days=2),
                 expires_at=utcnow() - timedelta(days=1))
    make.consent(p, unverified, can_view_history=True)
    for d in (old, unverified):
        assert not authorize_doctor_access(db, actor_user_id=d.user_id, patient_id=p.id, resource="history")


def test_only_one_active_consent_per_pair(db, make):
    p, d = make.patient(), make.doctor()
    make.consent(p, d)
    rejected(db, lambda: make.consent(p, d))


def test_report_sharing(db, make):
    p, other, d = make.patient(), make.patient(), make.doctor()
    shared, private, foreign = make.report(p), make.report(p), make.report(other)
    c = make.consent(p, d)
    add(db, m.ReportAccessGrant(consent_id=c.id, report_id=shared.id, patient_id=p.id))
    ask = lambda r: authorize_doctor_access(db, actor_user_id=d.user_id, patient_id=p.id,
                                            resource="report", report_id=r.id)
    assert ask(shared) and not ask(private)
    rejected(db, lambda: db.add(m.ReportAccessGrant(consent_id=c.id, report_id=foreign.id, patient_id=p.id)))


def test_report_and_ai_analysis(db, make):
    r = make.report(make.patient())
    a = add(db, m.AIAnalysis(report_id=r.id, model_name="m", model_version="1"))
    add(db, m.AIAnalysisParameter(analysis_id=a.id, name="Hb", value_numeric=10))
    assert a in r.analyses

    def approve_without_doctor():
        db.execute(text("UPDATE ai_analyses SET review_status='approved' WHERE id=:i"), {"i": a.id})

    rejected(db, approve_without_doctor)
    rejected(db, lambda: setattr(r, "storage_key", "https://public.example/r.pdf"))
    db.expire(r)
    db.execute(text("DELETE FROM ai_analyses WHERE id=:i"), {"i": a.id})
    assert db.scalar(select(func.count()).select_from(m.AIAnalysisParameter)
                     .where(m.AIAnalysisParameter.analysis_id == a.id)) == 0


def test_prescription_relationships(db, make):
    p, other, d = make.patient(), make.patient(), make.doctor()
    visit = add(db, m.Consultation(patient_id=p.id, doctor_id=d.id, consulted_at=utcnow()))
    rx = add(db, m.Prescription(patient_id=p.id, doctor_id=d.id, consultation_id=visit.id, issued_at=utcnow(),
                                items=[m.PrescriptionItem(medicine_name="Test", dosage="1", frequency="daily",
                                                          start_date=date.today())]))
    assert len(rx.items) == 1
    rejected(db, lambda: db.add(m.Prescription(patient_id=other.id, doctor_id=d.id,
                                               consultation_id=visit.id, issued_at=utcnow())))


def test_reminder_relationships(db, make):
    p, other = make.patient(), make.patient()
    sched = add(db, m.MedicationSchedule(patient_id=p.id, medication_name="Test", dose="1",
                                         times_of_day=["09:00"], start_date=date.today()))
    rem = add(db, m.Reminder(patient_id=p.id, reminder_type="medicine", title="Dose", frequency="daily",
                             medication_schedule_id=sched.id, timezone="Asia/Kolkata"))
    when = utcnow()
    for channel in ("push", "voice"):
        add(db, m.ReminderDeliveryLog(reminder_id=rem.id, scheduled_for=when, channel=channel,
                                      user_response="completed"))
    row = db.execute(text("SELECT due_count, completed_count FROM v_monthly_reminder_completion "
                          "WHERE patient_id=:i"), {"i": p.id}).one()
    assert tuple(row) == (1, 1)
    rejected(db, lambda: db.add(m.Reminder(patient_id=other.id, reminder_type="medicine", title="x",
                                           frequency="daily", medication_schedule_id=sched.id, timezone="UTC")))


def test_no_double_booking_but_cancelled_slot_reopens(db, make):
    p, d = make.patient(), make.doctor()
    start = utcnow() + timedelta(days=1)
    book = lambda: add(db, m.Appointment(patient_id=p.id, doctor_id=d.id, starts_at=start,
                                         ends_at=start + timedelta(minutes=15)))
    first = book()
    rejected(db, book)
    first.status = "cancelled"
    db.flush()
    book()


def test_fastapi_reaches_database(engine):
    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_db] = override
    try:
        body = TestClient(app).get("/health/db").json()
    finally:
        app.dependency_overrides.clear()
    assert body == {"status": "ok", "migration": "0004"}
