"""AES-256-GCM field encryption. Stored layout: version(1) | nonce(12) | ciphertext+tag."""
import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy.dialects import mysql
from sqlalchemy.types import TypeDecorator

from app.core.config import get_settings

VERSION = b"\x01"


def _cipher() -> AESGCM:
    raw = get_settings().field_encryption_key.get_secret_value().strip()
    if not raw:
        raise RuntimeError("FIELD_ENCRYPTION_KEY is not set in .env")
    padded = raw + "=" * (-len(raw) % 4)
    key = base64.urlsafe_b64decode(padded) if ("-" in raw or "_" in raw) else base64.b64decode(padded)
    if len(key) != 32:
        raise RuntimeError("FIELD_ENCRYPTION_KEY must be 32 bytes, base64 encoded")
    return AESGCM(key)


class EncryptedText(TypeDecorator):
    """Python str in, encrypted MEDIUMBLOB in MySQL. Cannot be searched with SQL."""

    impl = mysql.MEDIUMBLOB
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        nonce = os.urandom(12)
        return VERSION + nonce + _cipher().encrypt(nonce, value.encode(), VERSION)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if value[:1] != VERSION:
            raise ValueError("Unknown encryption key version")
        return _cipher().decrypt(value[1:13], value[13:], VERSION).decode()
