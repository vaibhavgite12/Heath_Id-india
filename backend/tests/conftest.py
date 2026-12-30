"""Tests run only against a separate database whose name ends in _test. All data is synthetic."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password, new_medical_id
from app.database.session import make_engine
from app import models as m

ROOT = Path(__file__).resolve().parents[1]


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


@pytest.fixture(scope="session")
def engine():
    s = get_settings()
    if not s.test_db_name.endswith("_test") or s.test_db_name == s.db_name:
        pytest.exit("TEST_DB_NAME must end with _test and differ from DB_NAME", 1)
    url = s.database_url(s.test_db_name)
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.attributes["url"] = url
    command.upgrade(cfg, "head")
    engine = make_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    """Everything a test writes is rolled back."""
    with engine.connect() as conn:
        outer = conn.begin()
        with Session(conn, join_transaction_mode="create_savepoint") as session:
            yield session
        outer.rollback()


def add(db, obj):
    db.add(obj)
    db.flush()
    return obj


@pytest.fixture
def make(db):
    class Make:
        n = 0

        def user(self, role):
            Make.n += 1
            rid = db.scalar(select(m.Role.id).where(m.Role.name == role))
            return add(db, m.User(role_id=rid, email=f"{role}{Make.n}@example.test",
                                  password_hash=hash_password("test-only-password"), status="active"))

        def patient(self, **kw):
            kw.setdefault("medical_id", new_medical_id())
            return add(db, m.PatientProfile(user_id=self.user("patient").id, full_name="Test Patient",
                                            date_of_birth=date(2000, 1, 1), gender="undisclosed", **kw))

        def doctor(self, status="verified"):
            u = self.user("doctor")
            return add(db, m.DoctorProfile(user_id=u.id, full_name="Test Doctor", specialization="General",
                                           qualifications=["MBBS"], medical_council="Test Council",
                                           registration_number=f"T{Make.n}", verification_status=status))

        def consent(self, p, d, **kw):
            base = dict(patient_id=p.id, doctor_id=d.id, purpose="test", status="active",
                        granted_at=utcnow(), expires_at=utcnow() + timedelta(days=1))
            return add(db, m.PatientConsent(**{**base, **kw}))

        def report(self, p):
            cat = db.scalar(select(m.ReportCategory.id).limit(1))
            Make.n += 1
            return add(db, m.MedicalReport(
                patient_id=p.id, category_id=cat, uploaded_by_user_id=p.user_id, title="Test",
                storage_bucket="private", storage_key=f"reports/{Make.n}", original_filename="t.pdf",
                mime_type="application/pdf", file_size_bytes=10, sha256=bytes(32)))

    return Make()
