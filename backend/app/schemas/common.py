"""Shared Pydantic field types and validators."""
from datetime import date, datetime, timezone
import re
from typing import Annotated, Literal

from pydantic import AfterValidator, WithJsonSchema

GenderLiteral = Literal["female", "male", "other", "undisclosed"]
BloodGroupLiteral = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "unknown"]

_EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
_PHONE_STRIP_RE = re.compile(r"[\s().-]+")
_PHONE_VALID_RE = re.compile(r"^\+?[0-9]{7,15}$")
_SPECIAL_RE = re.compile(r"[^A-Za-z0-9\s]")


def validate_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not cleaned or len(cleaned) > 254 or ".." in cleaned or not _EMAIL_RE.match(cleaned):
        raise ValueError("Invalid email address format")
    local, domain = cleaned.split("@", 1)
    if len(local) > 64 or domain.startswith("-") or domain.endswith("-") or len(domain.rsplit(".", 1)[-1]) < 2:
        raise ValueError("Invalid email address format")
    return cleaned


def validate_phone(value: str) -> str:
    cleaned = _PHONE_STRIP_RE.sub("", value.strip())
    if not _PHONE_VALID_RE.match(cleaned) or len(cleaned) > 20:
        raise ValueError("Phone number must contain 7 to 15 digits (optional leading '+')")
    return cleaned


def validate_strong_password(value: str) -> str:
    if len(value) < 8 or len(value) > 128:
        raise ValueError("Password must be between 8 and 128 characters")
    if not any(c.islower() for c in value):
        raise ValueError("Password must include at least one lowercase letter")
    if not any(c.isupper() for c in value):
        raise ValueError("Password must include at least one uppercase letter")
    if not any(c.isdigit() for c in value):
        raise ValueError("Password must include at least one digit")
    if not _SPECIAL_RE.search(value):
        raise ValueError("Password must include at least one special character")
    return value


def validate_date_of_birth(value: date) -> date:
    today = datetime.now(timezone.utc).date()
    if value > today:
        raise ValueError("Date of birth cannot be in the future")
    if today.year - value.year > 150:
        raise ValueError("Date of birth is out of valid range")
    return value


def strip_required_name(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2 or len(cleaned) > 150:
        raise ValueError("Full name must be between 2 and 150 characters")
    return cleaned


def strip_optional_address(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > 500:
        raise ValueError("Address must be 500 characters or fewer")
    return cleaned


NormalizedEmail = Annotated[
    str,
    AfterValidator(validate_email),
    WithJsonSchema({"type": "string", "format": "email", "maxLength": 254}),
]
NormalizedPhone = Annotated[
    str,
    AfterValidator(validate_phone),
    WithJsonSchema({"type": "string", "maxLength": 20, "example": "+15551234567"}),
]
StrongPassword = Annotated[
    str,
    AfterValidator(validate_strong_password),
    WithJsonSchema({"type": "string", "format": "password", "minLength": 8, "maxLength": 128}),
]
ValidDOB = Annotated[date, AfterValidator(validate_date_of_birth)]
FullName = Annotated[str, AfterValidator(strip_required_name)]
OptionalAddress = Annotated[str | None, AfterValidator(strip_optional_address)]
