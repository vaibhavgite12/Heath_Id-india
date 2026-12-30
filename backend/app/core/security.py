"""Password hashing, token hashing, JWT handling, and Medical ID generation."""
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
import jwt

from app.core.config import get_settings

_hasher = PasswordHasher()  # Argon2id by default
_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # no I, L, O, U


class TokenError(Exception):
    """Base error for JWT validation failures."""


class TokenExpiredError(TokenError):
    """Raised when a JWT has expired."""


class InvalidTokenError(TokenError):
    """Raised when a JWT is malformed, tampered with, or missing required claims."""


def utcnow() -> datetime:
    """Return naive UTC datetime matching MySQL DATETIME(6) session time_zone='+00:00'."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def new_token() -> tuple[str, bytes]:
    """Return (raw token to send to the user, SHA-256 digest to store)."""
    raw = secrets.token_urlsafe(48)
    return raw, hash_token(raw)


def hash_token(raw: str) -> bytes:
    return hashlib.sha256(raw.encode()).digest()


def new_medical_id() -> str:
    """Random, non-sequential. The unique constraint catches collisions; retry on error."""
    return "MV-" + "".join(secrets.choice(_ALPHABET) for _ in range(10))


def _jwt_secret() -> str:
    secret = get_settings().jwt_secret_key.get_secret_value()
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY is not set in .env")
    return secret


def create_access_token(
    subject: str,
    role: str,
    *,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    delta = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    exp = now + delta
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": exp,
    }
    token = jwt.encode(payload, _jwt_secret(), algorithm=settings.jwt_algorithm)
    return token, max(1, int(delta.total_seconds()))


def decode_access_token(token: str) -> dict[str, Any]:
    """Verify and decode a JWT access token, raising TokenExpiredError or InvalidTokenError."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            _jwt_secret(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "iat", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenExpiredError("Access token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise InvalidTokenError("Invalid authentication token") from exc

    if payload.get("type") != "access" or not payload.get("sub") or not payload.get("role"):
        raise InvalidTokenError("Invalid authentication token")
    return payload
