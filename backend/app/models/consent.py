from datetime import datetime

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Computed, Index, SmallInteger, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, GUID, NOW, Timestamps, UTCDateTime, UUIDPk
from app.models._common import composite_fk, enum, fk


class PatientConsent(UUIDPk, Timestamps, Base):
    """A patient's permission for one doctor. Never deleted, only revoked or expired."""
    __tablename__ = "patient_consents"
    __table_args__ = (
        UniqueConstraint("id", "patient_id"),
        UniqueConstraint("patient_id", "doctor_id", "active_flag"),
        Index(None, "doctor_id", "status", "expires_at"),
        CheckConstraint("status <> 'active' OR (granted_at IS NOT NULL AND expires_at IS NOT NULL)", name="active"),
        CheckConstraint("expires_at IS NULL OR granted_at IS NULL OR expires_at > granted_at", name="expiry"),
        CheckConstraint("status <> 'revoked' OR revoked_at IS NOT NULL", name="revoked"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id")
    doctor_id: Mapped[str] = fk("doctor_profiles.id")
    status: Mapped[str] = mapped_column(
        enum("consent_status", "requested", "active", "denied", "revoked", "expired"), server_default="requested"
    )
    purpose: Mapped[str] = mapped_column(String(500))
    can_view_history: Mapped[bool] = mapped_column(Boolean, server_default=text("0"))
    can_view_all_reports: Mapped[bool] = mapped_column(Boolean, server_default=text("0"))
    can_view_prescriptions: Mapped[bool] = mapped_column(Boolean, server_default=text("0"))
    granted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    active_flag: Mapped[int | None] = mapped_column(
        SmallInteger, Computed("IF(status = 'active', 1, NULL)", persisted=False)
    )


class ReportAccessGrant(Timestamps, Base):
    """Share single reports. Composite FKs stop one patient's consent exposing another's report."""
    __tablename__ = "report_access_grants"
    __table_args__ = (
        composite_fk("fk_grants_consent", ["consent_id", "patient_id"], "patient_consents", ["id", "patient_id"]),
        composite_fk("fk_grants_report", ["report_id", "patient_id"], "medical_reports", ["id", "patient_id"]),
        Index(None, "report_id", "patient_id"),
    )
    consent_id: Mapped[str] = mapped_column(GUID, primary_key=True)
    report_id: Mapped[str] = mapped_column(GUID, primary_key=True)
    patient_id: Mapped[str] = mapped_column(GUID)


class ReportAccessLog(Base):
    __tablename__ = "report_access_logs"
    __table_args__ = (
        Index(None, "patient_id", "occurred_at"),
        Index(None, "actor_user_id", "occurred_at"),
        composite_fk("fk_access_logs_report", ["report_id", "patient_id"], "medical_reports", ["id", "patient_id"]),
        Index(None, "report_id", "patient_id"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    patient_id: Mapped[str] = fk("patient_profiles.id")
    report_id: Mapped[str | None] = mapped_column(GUID)  # NULL = history or prescription access
    actor_user_id: Mapped[str] = fk("users.id")
    consent_id: Mapped[str | None] = fk("patient_consents.id", index=True)
    resource: Mapped[str] = mapped_column(enum("resource", "history", "report", "prescriptions"))
    action: Mapped[str] = mapped_column(enum("access_action", "view", "download", "analyze"))
    allowed: Mapped[bool] = mapped_column(Boolean)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime, server_default=NOW)
