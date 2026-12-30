from datetime import date, datetime, time

from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, Date, Index, String, Time, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.encryption import EncryptedText
from app.database.base import Base, NOW, Timestamps, UTCDateTime, UUIDPk
from app.models._common import enum, fk

CHANNELS = ("email", "push", "voice")
CATEGORIES = ("reminder", "appointment", "consent", "report", "security", "system")


class UserDevice(UUIDPk, Timestamps, Base):
    __tablename__ = "user_devices"
    user_id: Mapped[str] = fk("users.id", "CASCADE", index=True)
    platform: Mapped[str] = mapped_column(enum("platform", "android", "ios", "web"))
    push_token: Mapped[str] = mapped_column(EncryptedText)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class NotificationPreference(UUIDPk, Timestamps, Base):
    __tablename__ = "notification_preferences"
    __table_args__ = (UniqueConstraint("user_id", "channel", "category"),)
    user_id: Mapped[str] = fk("users.id", "CASCADE")
    channel: Mapped[str] = mapped_column(enum("channel", *CHANNELS))
    category: Mapped[str] = mapped_column(enum("notification_category", *CATEGORIES))
    is_enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("1"))
    quiet_start: Mapped[time | None] = mapped_column(Time)
    quiet_end: Mapped[time | None] = mapped_column(Time)


class Notification(UUIDPk, Timestamps, Base):
    __tablename__ = "notifications"
    __table_args__ = (Index(None, "user_id", "created_at"), Index(None, "status", "scheduled_at"))
    user_id: Mapped[str] = fk("users.id", "CASCADE")
    channel: Mapped[str] = mapped_column(enum("channel", *CHANNELS))
    category: Mapped[str] = mapped_column(enum("notification_category", *CATEGORIES))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(String(1000))  # keep medical details out
    status: Mapped[str] = mapped_column(
        enum("notification_status", "queued", "sent", "delivered", "failed", "cancelled"), server_default="queued"
    )
    attempt_count: Mapped[int] = mapped_column(server_default=text("0"))
    scheduled_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    read_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    failure_reason: Mapped[str | None] = mapped_column(String(500))


class MonthlyHealthReport(UUIDPk, Timestamps, Base):
    __tablename__ = "monthly_health_reports"
    __table_args__ = (
        UniqueConstraint("patient_id", "report_month"),
        CheckConstraint("DAYOFMONTH(report_month) = 1", name="first_day"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id")
    report_month: Mapped[date] = mapped_column(Date)
    summary: Mapped[str | None] = mapped_column(EncryptedText)
    report_statistics: Mapped[dict | None] = mapped_column(JSON)
    prescription_summary: Mapped[dict | None] = mapped_column(JSON)
    appointment_summary: Mapped[dict | None] = mapped_column(JSON)
    reminder_statistics: Mapped[dict | None] = mapped_column(JSON)
    pdf_storage_key: Mapped[str | None] = mapped_column(String(512))
    generated_at: Mapped[datetime] = mapped_column(UTCDateTime, server_default=NOW)


class _AppendOnly:
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, sort_order=-10)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime, server_default=NOW, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(45))


class AuditLog(_AppendOnly, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index(None, "entity_type", "entity_id"),)
    actor_user_id: Mapped[str | None] = fk("users.id", index=True)
    action: Mapped[str] = mapped_column(String(100))
    entity_type: Mapped[str] = mapped_column(String(60))
    entity_id: Mapped[str | None] = mapped_column(String(36))
    details: Mapped[dict | None] = mapped_column(JSON)  # no medical content, no secrets


class SecurityEvent(_AppendOnly, Base):
    __tablename__ = "security_events"
    user_id: Mapped[str | None] = fk("users.id", index=True)
    event_type: Mapped[str] = mapped_column(String(60), index=True)
    severity: Mapped[str] = mapped_column(enum("event_severity", "info", "warning", "critical"))
    details: Mapped[dict | None] = mapped_column(JSON)


class SystemSetting(Timestamps, Base):
    __tablename__ = "system_settings"
    setting_key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)
    description: Mapped[str | None] = mapped_column(String(255))
    updated_by_user_id: Mapped[str | None] = fk("users.id", index=True)
