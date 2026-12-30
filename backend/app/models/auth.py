from datetime import datetime

from sqlalchemy import Boolean, Index, String, text
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, SoftDelete, Timestamps, UTCDateTime, UUIDPk
from app.models._common import enum, fk

TokenHash = mysql.BINARY(32)


class Role(UUIDPk, Timestamps, Base):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(String(50), unique=True)
    description: Mapped[str | None] = mapped_column(String(255))
    permissions: Mapped[list["Permission"]] = relationship(secondary="role_permissions")


class Permission(UUIDPk, Timestamps, Base):
    __tablename__ = "permissions"
    code: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(String(255))


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[str] = fk("roles.id", "CASCADE", primary_key=True)
    permission_id: Mapped[str] = fk("permissions.id", "CASCADE", primary_key=True, index=True)


class User(UUIDPk, Timestamps, SoftDelete, Base):
    __tablename__ = "users"
    role_id: Mapped[str] = fk("roles.id", index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    phone: Mapped[str | None] = mapped_column(String(20), index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(
        enum("user_status", "pending", "active", "deactivated", "locked"), server_default="pending"
    )
    email_verified_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    failed_login_count: Mapped[int] = mapped_column(server_default=text("0"))
    locked_until: Mapped[datetime | None] = mapped_column(UTCDateTime)
    role: Mapped[Role] = relationship()
    patient_profile: Mapped["PatientProfile"] = relationship(back_populates="user", uselist=False)
    doctor_profile: Mapped["DoctorProfile"] = relationship(back_populates="user", uselist=False)


class _Token(UUIDPk, Timestamps):
    token_hash: Mapped[bytes] = mapped_column(TokenHash, unique=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)


class RefreshToken(_Token, Base):
    __tablename__ = "refresh_tokens"
    user_id: Mapped[str] = fk("users.id", "CASCADE", index=True)
    family_id: Mapped[str] = mapped_column(GUID, index=True)  # rotation / reuse detection
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)  # logout sets this
    user_agent: Mapped[str | None] = mapped_column(String(255))
    ip_address: Mapped[str | None] = mapped_column(String(45))


class PasswordResetToken(_Token, Base):
    __tablename__ = "password_reset_tokens"
    user_id: Mapped[str] = fk("users.id", "CASCADE", index=True)
    used_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class EmailVerificationToken(_Token, Base):
    __tablename__ = "email_verification_tokens"
    user_id: Mapped[str] = fk("users.id", "CASCADE", index=True)
    used_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
