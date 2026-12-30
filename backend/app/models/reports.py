from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, Date, Index, Numeric, String, UniqueConstraint, text
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.encryption import EncryptedText
from app.database.base import Base, NOW, SoftDelete, Timestamps, UTCDateTime, UUIDPk
from app.models._common import composite_fk, enum, fk


class ReportCategory(UUIDPk, Timestamps, Base):
    __tablename__ = "report_categories"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(String(255))


class MedicalReport(UUIDPk, Timestamps, SoftDelete, Base):
    """Metadata only. The file lives in private object storage."""
    __tablename__ = "medical_reports"
    __table_args__ = (
        UniqueConstraint("storage_bucket", "storage_key"),
        UniqueConstraint("id", "patient_id"),  # target for composite FKs
        Index(None, "patient_id", "report_date"),
        CheckConstraint("LOCATE('://', storage_key) = 0", name="no_url"),
        CheckConstraint("file_size_bytes > 0", name="size"),
        CheckConstraint("mime_type IN ('application/pdf','image/jpeg','image/png')", name="mime"),
    )
    patient_id: Mapped[str] = fk("patient_profiles.id")
    category_id: Mapped[str] = fk("report_categories.id", index=True)
    uploaded_by_user_id: Mapped[str] = fk("users.id", index=True)
    title: Mapped[str] = mapped_column(String(200))
    report_date: Mapped[date | None] = mapped_column(Date)
    uploaded_at: Mapped[datetime] = mapped_column(UTCDateTime, server_default=NOW)
    storage_bucket: Mapped[str] = mapped_column(String(100))
    storage_key: Mapped[str] = mapped_column(String(512))  # never a public URL
    original_filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(50))
    file_size_bytes: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[bytes] = mapped_column(mysql.BINARY(32), index=True)
    file_metadata: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(
        enum("report_status", "uploaded", "processing", "available", "rejected", "archived"),
        server_default="uploaded",
    )
    category: Mapped[ReportCategory] = relationship()
    analyses: Mapped[list["AIAnalysis"]] = relationship(back_populates="report")


class AIAnalysis(UUIDPk, Timestamps, Base):
    """Informational only. Never a diagnosis or prescription."""
    __tablename__ = "ai_analyses"
    __table_args__ = (
        Index(None, "status", "created_at"),
        CheckConstraint(
            "review_status = 'pending' OR (reviewed_by_doctor_id IS NOT NULL AND reviewed_at IS NOT NULL)",
            name="reviewer_required",
        ),
    )
    report_id: Mapped[str] = fk("medical_reports.id", "CASCADE", index=True)
    status: Mapped[str] = mapped_column(
        enum("analysis_status", "queued", "processing", "completed", "failed"), server_default="queued"
    )
    ocr_text: Mapped[str | None] = mapped_column(EncryptedText)
    summary: Mapped[str | None] = mapped_column(EncryptedText)
    explanation: Mapped[str | None] = mapped_column(EncryptedText)
    language: Mapped[str] = mapped_column(String(20), server_default="en")
    structured_summary: Mapped[dict | None] = mapped_column(JSON)
    model_name: Mapped[str] = mapped_column(String(100))
    model_version: Mapped[str] = mapped_column(String(50))
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    error_message: Mapped[str | None] = mapped_column(String(1000))
    review_status: Mapped[str] = mapped_column(
        enum("review_status", "pending", "approved", "corrected", "rejected"), server_default="pending"
    )
    reviewed_by_doctor_id: Mapped[str | None] = fk("doctor_profiles.id", index=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    review_notes: Mapped[str | None] = mapped_column(EncryptedText)
    report: Mapped[MedicalReport] = relationship(back_populates="analyses")
    parameters: Mapped[list["AIAnalysisParameter"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class AIAnalysisParameter(UUIDPk, Timestamps, Base):
    __tablename__ = "ai_analysis_parameters"
    __table_args__ = (
        UniqueConstraint("analysis_id", "name"),
        CheckConstraint(
            "reference_low IS NULL OR reference_high IS NULL OR reference_low <= reference_high", name="range"
        ),
    )
    analysis_id: Mapped[str] = fk("ai_analyses.id", "CASCADE")
    name: Mapped[str] = mapped_column(String(150))
    value_numeric: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    value_text: Mapped[str | None] = mapped_column(String(255))
    unit: Mapped[str | None] = mapped_column(String(40))
    reference_low: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    reference_high: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    reference_text: Mapped[str | None] = mapped_column(String(255))
    abnormal_flag: Mapped[str] = mapped_column(
        enum("abnormal_flag", "normal", "low", "high", "abnormal", "unknown"), server_default="unknown"
    )
