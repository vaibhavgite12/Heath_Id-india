"""Private local file storage and upload validation helpers for medical reports.

Note: Uploaded report files are stored in a private local directory outside any
public/static route. At-rest file encryption is NOT implemented in this MVP step.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import uuid

from app.core.config import get_settings
from app.core.exceptions import BadRequestError, NotFoundError

ALLOWED_EXTENSIONS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}
ALLOWED_MIME_TYPES: frozenset[str] = frozenset(ALLOWED_EXTENSIONS.values())
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]+")


@dataclass(frozen=True)
class ValidatedUpload:
    data: bytes
    original_filename: str
    canonical_ext: str
    mime_type: str
    file_size_bytes: int
    sha256: bytes


def _detect_mime_by_signature(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


def sanitize_display_filename(raw_name: str | None, fallback_ext: str) -> str:
    """Strip path components and unsafe characters for display / Content-Disposition only."""
    if not raw_name:
        return f"report{fallback_ext}"
    base = Path(raw_name.replace("\\", "/")).name
    base = _CONTROL_CHARS_RE.sub("", base).replace('"', "").replace(";", "").strip()
    if not base or base in {".", ".."}:
        return f"report{fallback_ext}"
    if len(base) > 255:
        stem = Path(base).stem[: 255 - len(fallback_ext)]
        base = f"{stem}{fallback_ext}"
    return base


def validate_uploaded_file(
    *,
    filename: str | None,
    content_type: str | None,
    data: bytes,
    max_bytes: int | None = None,
) -> ValidatedUpload:
    """Validate extension, declared MIME type, magic-byte signature, and file size."""
    settings = get_settings()
    limit = settings.max_upload_size_bytes if max_bytes is None else max_bytes

    if not filename:
        raise BadRequestError("Uploaded file must include a filename")

    raw_base = Path(filename.replace("\\", "/")).name
    ext = Path(raw_base).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BadRequestError("Only PDF, JPG, JPEG, and PNG files are allowed")

    expected_mime = ALLOWED_EXTENSIONS[ext]
    declared_mime = (content_type or "").split(";", 1)[0].strip().lower()
    if declared_mime not in ALLOWED_MIME_TYPES or declared_mime != expected_mime:
        raise BadRequestError("File content type does not match the allowed file extension")

    size = len(data)
    if size == 0:
        raise BadRequestError("Uploaded file is empty")
    if size > limit:
        raise BadRequestError(f"File exceeds the maximum allowed size of {limit} bytes")

    detected_mime = _detect_mime_by_signature(data)
    if detected_mime != expected_mime:
        raise BadRequestError("File content signature does not match the declared file type")

    canonical_ext = ".jpg" if ext == ".jpeg" else ext
    safe_display = sanitize_display_filename(filename, canonical_ext)
    digest = hashlib.sha256(data).digest()
    return ValidatedUpload(
        data=data,
        original_filename=safe_display,
        canonical_ext=canonical_ext,
        mime_type=expected_mime,
        file_size_bytes=size,
        sha256=digest,
    )


def generate_storage_key(patient_id: str, canonical_ext: str) -> str:
    """Generate a collision-resistant relative storage key independent of user filenames."""
    if not patient_id or "/" in patient_id or "\\" in patient_id or ".." in patient_id:
        raise ValueError("Invalid patient_id for storage key")
    if canonical_ext not in {".pdf", ".jpg", ".png"}:
        raise ValueError("Invalid extension for storage key")
    return f"reports/{patient_id}/{uuid.uuid4().hex}{canonical_ext}"


def resolve_storage_path(storage_key: str) -> Path:
    """Resolve a storage key strictly inside the private upload root, blocking path traversal."""
    if (
        not storage_key
        or "\x00" in storage_key
        or "://" in storage_key
        or storage_key.startswith("/")
        or storage_key.startswith("\\")
        or "\\" in storage_key
    ):
        raise NotFoundError("Report file is unavailable")

    parts = Path(storage_key).parts
    if any(part in {"", ".", ".."} for part in parts):
        raise NotFoundError("Report file is unavailable")

    root = get_settings().upload_root()
    candidate = (root / storage_key).resolve()
    if not candidate.is_relative_to(root):
        raise NotFoundError("Report file is unavailable")
    return candidate


def save_private_file(data: bytes, storage_key: str) -> Path:
    target = resolve_storage_path(storage_key)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


def get_existing_private_file(storage_key: str) -> Path:
    target = resolve_storage_path(storage_key)
    if not target.exists() or not target.is_file():
        raise NotFoundError("Report file is missing from private storage")
    return target


def delete_private_file(storage_key: str) -> None:
    """Best-effort cleanup used only when rolling back a failed database insert."""
    try:
        target = resolve_storage_path(storage_key)
    except NotFoundError:
        return
    if target.exists() and target.is_file():
        try:
            target.unlink()
        except OSError:
            pass
